#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ground_benchmark.config import load_yaml, parse_override, set_by_dotted_path
from ground_benchmark.runner import run_single


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a single ground segmentation benchmark job.")
    parser.add_argument("--input", required=True, help="Input raw PCD path")
    parser.add_argument("--algorithm", required=True, help="Algorithm name")
    parser.add_argument("--config", required=True, help="Merged algorithm config yaml")
    parser.add_argument("--output", required=True, help="Output directory")
    parser.add_argument("--set", action="append", default=[], help="Override config with key=value")
    args = parser.parse_args()

    config = load_yaml(args.config)
    for raw in args.set:
        key, value = parse_override(raw)
        set_by_dotted_path(config, key, value)
    metrics = run_single(args.input, args.algorithm, config, Path(args.output))
    print(f"status={metrics['status']} algorithm={metrics['algorithm']} run_id={metrics['run_id']}")


if __name__ == "__main__":
    main()
