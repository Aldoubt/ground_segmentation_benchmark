from __future__ import annotations

import json
import os
import platform
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import psutil
import yaml

from ground_benchmark.algorithms import create_segmenter
from ground_benchmark.config import deep_merge, load_yaml
from ground_benchmark.grid import project_grid, write_grid_csv, write_pgm
from ground_benchmark.io import read_pcd_xyz, write_pcd_xyz
from ground_benchmark.preprocess import preprocess_cloud


def detect_git_hash() -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        return result.stdout.strip()
    except Exception:
        return "unavailable"


def save_yaml(path: str | Path, data: dict[str, Any]) -> None:
    with Path(path).open("w", encoding="utf-8") as handle:
        yaml.safe_dump(data, handle, allow_unicode=True, sort_keys=False)


def save_json(path: str | Path, data: dict[str, Any]) -> None:
    with Path(path).open("w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)


def render_preview(path: str | Path, points: np.ndarray, labels: np.ndarray) -> None:
    colors = np.where(labels == 1, "green", np.where(labels == 0, "red", "gray"))
    plt.figure(figsize=(8, 8))
    plt.scatter(points[:, 0], points[:, 1], c=colors, s=0.5)
    plt.axis("equal")
    plt.xlabel("x")
    plt.ylabel("y")
    plt.tight_layout()
    plt.savefig(path, dpi=200)
    plt.close()


def run_single(input_path: str | Path, algorithm: str, config: dict[str, Any], output_dir: str | Path) -> dict[str, Any]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    raw_points = read_pcd_xyz(input_path)
    processed_points, prep_stats = preprocess_cloud(raw_points, config["preprocessing"])
    benchmark_input = output_dir / "benchmark_input.pcd"
    write_pcd_xyz(benchmark_input, processed_points)
    save_json(output_dir / "preprocessing_stats.json", prep_stats)
    save_yaml(output_dir / "config_resolved.yaml", config)

    segmenter = create_segmenter(algorithm, config["algorithm"])
    status = "success"
    error_message = ""
    labels = np.full(processed_points.shape[0], 255, dtype=np.uint8)
    segmentation_runtime_ms = 0.0
    statistics: dict[str, Any] = {}
    try:
        result = segmenter.segment(processed_points)
        labels = result.labels
        segmentation_runtime_ms = result.runtime_ms
        statistics = result.statistics
    except Exception as exc:
        status = "failed"
        error_message = str(exc)

    ground = processed_points[labels == 1]
    nonground = processed_points[labels == 0]
    write_pcd_xyz(output_dir / "ground.pcd", ground)
    write_pcd_xyz(output_dir / "nonground.pcd", nonground)
    render_preview(output_dir / "preview_topdown.png", processed_points, labels)

    grid_output = project_grid(processed_points, labels, config["grid_projection"])
    grid = grid_output["grid"]
    write_grid_csv(output_dir / "occupancy_raw.csv", grid)
    write_grid_csv(output_dir / "occupancy_clean.csv", grid)
    write_pgm(output_dir / "occupancy_raw.pgm", grid)
    write_pgm(output_dir / "occupancy_clean.pgm", grid)
    map_meta = {
        "image": "occupancy_raw.pgm",
        "resolution": grid_output["resolution"],
        "origin": grid_output["origin"],
        "negate": 0,
        "occupied_thresh": 0.65,
        "free_thresh": 0.196,
    }
    save_yaml(output_dir / "occupancy_raw.yaml", map_meta)
    save_yaml(output_dir / "occupancy_clean.yaml", {**map_meta, "image": "occupancy_clean.pgm"})

    runtime = {
        "preprocessing_time_ms": prep_stats["preprocessing_time_ms"],
        "segmentation_time_ms": segmentation_runtime_ms,
        "grid_projection_time_ms": 0.0,
        "total_time_ms": prep_stats["preprocessing_time_ms"] + segmentation_runtime_ms,
    }
    save_json(output_dir / "runtime.json", runtime)

    metrics = {
        "dataset": config["dataset"]["name"],
        "algorithm": algorithm,
        "run_id": output_dir.name,
        "status": status,
        "error_message": error_message,
        "input_point_count": int(processed_points.shape[0]),
        "ground_point_count": int((labels == 1).sum()),
        "nonground_point_count": int((labels == 0).sum()),
        "unknown_point_count": int((labels == 255).sum()),
        "ground_ratio": float((labels == 1).mean()) if labels.size else 0.0,
        "nonground_ratio": float((labels == 0).mean()) if labels.size else 0.0,
        "preprocessing_time_ms": runtime["preprocessing_time_ms"],
        "segmentation_time_ms": runtime["segmentation_time_ms"],
        "total_time_ms": runtime["total_time_ms"],
        "peak_memory_mb": psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024),
        "git_commit_hash": detect_git_hash(),
        "host": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "cpu_count": psutil.cpu_count(),
            "timestamp": datetime.now().isoformat(),
        },
        "algorithm_statistics": statistics,
    }
    save_json(output_dir / "metrics.json", metrics)
    return metrics


def load_run_config(common_path: str | Path, algorithm_path: str | Path) -> dict[str, Any]:
    return deep_merge(load_yaml(common_path), load_yaml(algorithm_path))

