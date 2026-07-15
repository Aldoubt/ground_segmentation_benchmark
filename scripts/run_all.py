#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ground_benchmark.config import deep_merge, load_yaml
from ground_benchmark.runner import run_single


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a batch benchmark experiment.")
    parser.add_argument("--dataset", required=True, help="Dataset name")
    parser.add_argument("--input", required=True, help="Input raw PCD path")
    parser.add_argument("--experiment", required=True, help="Experiment yaml path")
    parser.add_argument("--results-root", default="results", help="Results root directory")
    args = parser.parse_args()

    exp = load_yaml(args.experiment)
    common = load_yaml(exp["common_config"])
    for item in exp["runs"]:
        algorithm = item["algorithm"]
        merged = deep_merge(common, load_yaml(item["config"]))
        for key, value in item.get("overrides", {}).items():
            merged["algorithm"][key] = value
        merged["dataset"]["name"] = args.dataset
        output_dir = Path(args.results_root) / args.dataset / algorithm / item["run_id"]
        run_single(args.input, algorithm, merged, output_dir)
        print(f"finished {algorithm}/{item['run_id']}")


if __name__ == "__main__":
    main()
