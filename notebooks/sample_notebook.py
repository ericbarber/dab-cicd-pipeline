#!/usr/bin/env python3
"""Local notebook-task stand-in.

This script emulates a Databricks notebook_task by accepting key/value
parameters and writing a small output artifact.
"""

from __future__ import annotations

import argparse
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Sample local notebook task")
    parser.add_argument("--output", default="/workspace/output/notebook_task.txt")
    parser.add_argument("--message", default="notebook_task_completed")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(args.message + "\n")
    print(f"Wrote notebook artifact to {output_path}")


if __name__ == "__main__":
    main()
