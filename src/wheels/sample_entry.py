#!/usr/bin/env python3
"""Local python_wheel_task module entry-point stand-in."""

from __future__ import annotations

import argparse
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Sample wheel task")
    parser.add_argument("--output", default="/workspace/output/wheel_task.txt")
    parser.add_argument("--message", default="python_wheel_task_completed")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(args.message + "\n")
    print(f"Wrote wheel artifact to {output_path}")


if __name__ == "__main__":
    main()
