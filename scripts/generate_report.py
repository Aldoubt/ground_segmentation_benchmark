#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ground_benchmark.report import write_summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate CSV/Markdown summary from results.")
    parser.add_argument("--results-root", default="results", help="Results root")
    args = parser.parse_args()
    csv_path, md_path = write_summary(args.results_root)
    print(f"summary_csv={csv_path}")
    print(f"summary_md={md_path}")


if __name__ == "__main__":
    main()
