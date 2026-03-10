#!/usr/bin/env python3
"""Local Databricks Asset Bundle adapter for validation and execution.

This adapter keeps DAB YAML as the source of truth when Databricks workspaces
are unavailable. It supports:
1) Loading root bundle config + include files
2) Resolving core substitutions (${bundle.name}, ${bundle.target}, ${var.*})
3) Validating job/task structure
4) Executing supported task types via docker compose
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
import sys
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

SUPPORTED_TASK_TYPES = ("spark_python_task", "notebook_task", "python_wheel_task")


@dataclass
class BundleSpec:
    name: str
    target: str
    variables: dict[str, Any]
    jobs: dict[str, dict[str, Any]]
    root_path: Path


def load_yaml(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text())
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"YAML at {path} must be a mapping at the top level")
    return data


def render_value(value: Any, bundle_name: str, target: str, variables: dict[str, Any]) -> Any:
    if isinstance(value, str):
        pattern = re.compile(r"\$\{([^}]+)\}")

        def replace(match: re.Match[str]) -> str:
            key = match.group(1).strip()
            if key == "bundle.name":
                return bundle_name
            if key == "bundle.target":
                return target
            if key.startswith("var."):
                var_name = key[4:]
                if var_name not in variables:
                    raise ValueError(f"Missing variable value for '{var_name}'")
                return str(variables[var_name])
            # Preserve unsupported placeholders so they are visible in output.
            return match.group(0)

        return pattern.sub(replace, value)
    if isinstance(value, list):
        return [render_value(v, bundle_name, target, variables) for v in value]
    if isinstance(value, dict):
        return {k: render_value(v, bundle_name, target, variables) for k, v in value.items()}
    return value


def collect_target_variables(root: dict[str, Any], target: str) -> dict[str, Any]:
    root_vars = root.get("variables", {})
    defaults: dict[str, Any] = {}
    for var_name, var_meta in root_vars.items():
        if isinstance(var_meta, dict) and "default" in var_meta:
            defaults[var_name] = var_meta["default"]

    target_data = root.get("targets", {}).get(target)
    if not isinstance(target_data, dict):
        raise ValueError(f"Target '{target}' not found in databricks.yml")
    target_vars = target_data.get("variables", {})
    if target_vars is None:
        target_vars = {}
    if not isinstance(target_vars, dict):
        raise ValueError(f"Target '{target}' variables must be a mapping")

    merged = dict(defaults)
    merged.update(target_vars)
    return merged


def load_bundle(bundle_path: Path, target: str) -> BundleSpec:
    root_path = bundle_path.parent.resolve()
    root = load_yaml(bundle_path)

    bundle_name = root.get("bundle", {}).get("name")
    if not bundle_name:
        raise ValueError("Missing bundle.name in databricks.yml")

    variables = collect_target_variables(root, target)
    include_paths = root.get("include", [])
    if include_paths is None:
        include_paths = []
    if not isinstance(include_paths, list):
        raise ValueError("include must be a list in databricks.yml")

    jobs: dict[str, dict[str, Any]] = {}
    for include in include_paths:
        include_file = (root_path / include).resolve()
        if not include_file.exists():
            raise ValueError(f"Included file not found: {include_file}")
        include_data = load_yaml(include_file)
        rendered = render_value(include_data, bundle_name, target, variables)
        include_jobs = rendered.get("resources", {}).get("jobs", {})
        if include_jobs is None:
            continue
        if not isinstance(include_jobs, dict):
            raise ValueError(f"resources.jobs must be a mapping in {include_file}")
        for job_key, job_spec in include_jobs.items():
            if job_key in jobs:
                raise ValueError(f"Duplicate job key '{job_key}' across include files")
            jobs[job_key] = job_spec

    return BundleSpec(
        name=bundle_name,
        target=target,
        variables=variables,
        jobs=jobs,
        root_path=root_path,
    )


def extract_task_type(task: dict[str, Any]) -> str:
    matches = [task_type for task_type in SUPPORTED_TASK_TYPES if task_type in task]
    if len(matches) != 1:
        raise ValueError(
            f"Task '{task.get('task_key', '<unknown>')}' must declare exactly one supported task type: "
            + ", ".join(SUPPORTED_TASK_TYPES)
        )
    return matches[0]


def normalize_dep(dep: Any) -> str:
    if isinstance(dep, str):
        return dep
    if isinstance(dep, dict) and "task_key" in dep and isinstance(dep["task_key"], str):
        return dep["task_key"]
    raise ValueError(f"Unsupported depends_on entry: {dep!r}")


def validate_bundle(bundle: BundleSpec, strict_files: bool = True) -> None:
    if not bundle.jobs:
        raise ValueError("No jobs found in bundle include files")

    for job_key, job in bundle.jobs.items():
        tasks = job.get("tasks")
        if not isinstance(tasks, list) or not tasks:
            raise ValueError(f"Job '{job_key}' must define a non-empty tasks list")

        task_keys: set[str] = set()
        for task in tasks:
            if not isinstance(task, dict):
                raise ValueError(f"Job '{job_key}' has a task that is not a mapping")
            task_key = task.get("task_key")
            if not isinstance(task_key, str) or not task_key:
                raise ValueError(f"Job '{job_key}' has a task without a valid task_key")
            if task_key in task_keys:
                raise ValueError(f"Job '{job_key}' has duplicate task_key '{task_key}'")
            task_keys.add(task_key)

            task_type = extract_task_type(task)
            if task_type == "spark_python_task":
                py_file = task["spark_python_task"].get("python_file")
                if not isinstance(py_file, str) or not py_file:
                    raise ValueError(f"Task '{task_key}' missing spark_python_task.python_file")
                if strict_files:
                    resolved = (bundle.root_path / py_file).resolve()
                    if not resolved.exists():
                        raise ValueError(
                            f"Task '{task_key}' python_file not found at '{py_file}' "
                            f"(resolved to {resolved})"
                        )
            elif task_type == "notebook_task":
                notebook_path = task["notebook_task"].get("notebook_path")
                if not isinstance(notebook_path, str) or not notebook_path:
                    raise ValueError(f"Task '{task_key}' missing notebook_task.notebook_path")
                if strict_files:
                    resolved = (bundle.root_path / notebook_path).resolve()
                    if not resolved.exists():
                        raise ValueError(
                            f"Task '{task_key}' notebook_path not found at '{notebook_path}' "
                            f"(resolved to {resolved})"
                        )
                base_parameters = task["notebook_task"].get("base_parameters")
                if base_parameters is not None and not isinstance(base_parameters, dict):
                    raise ValueError(f"Task '{task_key}' notebook_task.base_parameters must be a mapping")
            elif task_type == "python_wheel_task":
                wheel_task = task["python_wheel_task"]
                package_name = wheel_task.get("package_name")
                entry_point = wheel_task.get("entry_point")
                parameters = wheel_task.get("parameters", [])
                if not isinstance(package_name, str) or not package_name:
                    raise ValueError(f"Task '{task_key}' missing python_wheel_task.package_name")
                if not isinstance(entry_point, str) or not entry_point:
                    raise ValueError(f"Task '{task_key}' missing python_wheel_task.entry_point")
                if ":" in entry_point:
                    raise ValueError(
                        f"Task '{task_key}' entry_point '{entry_point}' is not supported locally. "
                        "Use a Python module path (for example package.module)."
                    )
                if not isinstance(parameters, list) or not all(isinstance(p, str) for p in parameters):
                    raise ValueError(f"Task '{task_key}' python_wheel_task.parameters must be a list of strings")

            for dep in task.get("depends_on", []) or []:
                dep_key = normalize_dep(dep)
                if dep_key not in task_keys and dep_key not in [t.get("task_key") for t in tasks]:
                    raise ValueError(f"Task '{task_key}' depends_on unknown task '{dep_key}' in job '{job_key}'")


def order_tasks(tasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_key = {task["task_key"]: task for task in tasks}
    in_degree: dict[str, int] = {key: 0 for key in by_key}
    graph: dict[str, list[str]] = defaultdict(list)

    for task in tasks:
        task_key = task["task_key"]
        deps = [normalize_dep(dep) for dep in (task.get("depends_on", []) or [])]
        for dep_key in deps:
            graph[dep_key].append(task_key)
            in_degree[task_key] += 1

    queue = deque([key for key, degree in in_degree.items() if degree == 0])
    ordered_keys: list[str] = []
    while queue:
        current = queue.popleft()
        ordered_keys.append(current)
        for downstream in graph[current]:
            in_degree[downstream] -= 1
            if in_degree[downstream] == 0:
                queue.append(downstream)

    if len(ordered_keys) != len(tasks):
        raise ValueError("Cycle detected in task dependencies")
    return [by_key[key] for key in ordered_keys]


def repo_to_container_path(repo_root: Path, file_path: str) -> str:
    source = (repo_root / file_path).resolve()
    src_root = (repo_root / "src").resolve()
    workspace_root = (repo_root / "workspace").resolve()
    notebook_root = (repo_root / "notebooks").resolve()

    if source.is_relative_to(src_root):
        rel = source.relative_to(src_root)
        return f"/workspace/src/{rel.as_posix()}"
    if source.is_relative_to(workspace_root):
        rel = source.relative_to(workspace_root)
        return f"/workspace/{rel.as_posix()}"
    if source.is_relative_to(notebook_root):
        rel = source.relative_to(notebook_root)
        return f"/workspace/notebooks/{rel.as_posix()}"
    # Fallback for unusual paths.
    return source.as_posix()


def notebook_parameters_to_argv(base_parameters: Any) -> list[str]:
    if base_parameters is None:
        return []
    if not isinstance(base_parameters, dict):
        raise ValueError("notebook_task.base_parameters must be a mapping of strings")
    argv: list[str] = []
    for key, value in sorted(base_parameters.items()):
        argv.append(f"--{key}")
        argv.append(str(value))
    return argv


def run_job_locally(
    bundle: BundleSpec,
    job_key: str,
    docker_service: str,
    spark_master: str,
    spark_packages: str,
    dry_run: bool,
) -> None:
    if job_key not in bundle.jobs:
        raise ValueError(f"Unknown job '{job_key}'. Available jobs: {', '.join(bundle.jobs)}")

    job = bundle.jobs[job_key]
    tasks = order_tasks(job["tasks"])
    repo_root = bundle.root_path

    for task in tasks:
        task_key = task["task_key"]
        task_type = extract_task_type(task)
        if task_type == "spark_python_task":
            spark_task = task["spark_python_task"]
            script_path = spark_task["python_file"]
            parameters = spark_task.get("parameters", []) or []
            if not isinstance(parameters, list) or not all(isinstance(x, str) for x in parameters):
                raise ValueError(f"spark_python_task.parameters for task '{task_key}' must be a list of strings")

            mapped_script = repo_to_container_path(repo_root, script_path)
            cmd = [
                "docker",
                "compose",
                "exec",
                "-T",
                docker_service,
                "spark-submit",
                "--master",
                spark_master,
                "--packages",
                spark_packages,
                mapped_script,
                *parameters,
            ]
        elif task_type == "notebook_task":
            notebook_task = task["notebook_task"]
            notebook_path = notebook_task["notebook_path"]
            mapped_notebook = repo_to_container_path(repo_root, notebook_path)
            argv = notebook_parameters_to_argv(notebook_task.get("base_parameters"))
            cmd = [
                "docker",
                "compose",
                "exec",
                "-T",
                docker_service,
                "python",
                mapped_notebook,
                *argv,
            ]
        elif task_type == "python_wheel_task":
            wheel_task = task["python_wheel_task"]
            # Emulate wheel task by executing entry_point as a Python module.
            module_name = wheel_task.get("entry_point") or wheel_task["package_name"]
            parameters = wheel_task.get("parameters", []) or []
            cmd = [
                "docker",
                "compose",
                "exec",
                "-T",
                docker_service,
                "env",
                "PYTHONPATH=/workspace/src:/workspace",
                "python",
                "-m",
                module_name,
                *parameters,
            ]
        else:
            raise ValueError(f"Unsupported task type in task '{task_key}': {task_type}")

        print(f"[run] job={job_key} task={task_key}")
        print(f"[cmd] {' '.join(shlex.quote(x) for x in cmd)}")
        if not dry_run:
            subprocess.run(cmd, check=True)


def cmd_validate(args: argparse.Namespace) -> int:
    bundle = load_bundle(Path(args.bundle_file).resolve(), args.target)
    validate_bundle(bundle, strict_files=not args.no_file_check)
    print(
        json.dumps(
            {
                "bundle": bundle.name,
                "target": bundle.target,
                "jobs": sorted(bundle.jobs.keys()),
                "variables": bundle.variables,
            },
            indent=2,
        )
    )
    print("Bundle validation successful.")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    bundle = load_bundle(Path(args.bundle_file).resolve(), args.target)
    validate_bundle(bundle, strict_files=True)

    selected_jobs = [args.job] if args.job else sorted(bundle.jobs.keys())
    for job_key in selected_jobs:
        run_job_locally(
            bundle=bundle,
            job_key=job_key,
            docker_service=args.docker_service,
            spark_master=args.spark_master,
            spark_packages=args.spark_packages,
            dry_run=args.dry_run,
        )
    print("Bundle local execution completed.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Local Databricks Asset Bundle adapter.")
    parser.add_argument("--bundle-file", default="databricks.yml", help="Path to root bundle YAML.")
    parser.add_argument("--target", default="dev-local", help="Bundle target to resolve.")

    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="Validate bundle structure for local execution.")
    validate.add_argument(
        "--no-file-check",
        action="store_true",
        help="Skip existence checks for task file path entries.",
    )
    validate.set_defaults(func=cmd_validate)

    run = subparsers.add_parser("run", help="Run bundle jobs locally through docker compose.")
    run.add_argument("--job", help="Optional single job key to run. Default: all jobs.")
    run.add_argument("--docker-service", default="spark", help="Docker compose service used to execute tasks.")
    run.add_argument("--spark-master", default="spark://spark:7077", help="Spark master URL.")
    run.add_argument(
        "--spark-packages",
        default="org.apache.hadoop:hadoop-aws:3.3.4,com.amazonaws:aws-java-sdk-bundle:1.12.262",
        help="Comma-separated packages passed to spark-submit.",
    )
    run.add_argument("--dry-run", action="store_true", help="Print commands only; do not execute.")
    run.set_defaults(func=cmd_run)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except (ValueError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
