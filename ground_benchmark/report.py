from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


def dataframe_to_markdown(df: pd.DataFrame) -> str:
    columns = [str(col) for col in df.columns]
    lines = [
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join(["---"] * len(columns)) + " |",
    ]
    for _, row in df.iterrows():
        values = [str(row[col]).replace("\n", " ") for col in df.columns]
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


def collect_metrics(results_root: str | Path) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for metrics_file in Path(results_root).glob("*/*/*/metrics.json"):
        with metrics_file.open("r", encoding="utf-8") as handle:
            rows.append(json.load(handle))
    return pd.DataFrame(rows)


def write_summary(results_root: str | Path) -> tuple[Path, Path]:
    root = Path(results_root)
    df = collect_metrics(root)
    csv_path = root / "summary.csv"
    md_path = root / "summary.md"
    if df.empty:
        df = pd.DataFrame([{"status": "empty", "error_message": "No metrics.json found"}])
    df.to_csv(csv_path, index=False)
    with md_path.open("w", encoding="utf-8") as handle:
        handle.write("# Benchmark Summary\n\n")
        handle.write(dataframe_to_markdown(df))
        handle.write("\n")
    return csv_path, md_path
