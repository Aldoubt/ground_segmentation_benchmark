from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import numpy as np


def project_grid(points: np.ndarray, labels: np.ndarray, config: dict[str, Any]) -> dict[str, Any]:
    resolution = float(config["resolution"])
    min_xy = points[:, :2].min(axis=0)
    max_xy = points[:, :2].max(axis=0)
    width = int(np.ceil((max_xy[0] - min_xy[0]) / resolution)) + 1
    height = int(np.ceil((max_xy[1] - min_xy[1]) / resolution)) + 1
    grid = np.full((height, width), int(config.get("unknown_value", -1)), dtype=np.int16)
    xy = np.floor((points[:, :2] - min_xy) / resolution).astype(np.int64)
    cell_map: dict[tuple[int, int], list[int]] = {}
    for idx, (cx, cy) in enumerate(xy):
        cell_map.setdefault((cx, cy), []).append(idx)
    for (cx, cy), point_ids in cell_map.items():
        ground_count = int((labels[point_ids] == 1).sum())
        non_ground = labels[point_ids] == 0
        obstacle_count = int(non_ground.sum())
        grid_y = height - 1 - cy
        if obstacle_count >= int(config["min_obstacle_points"]):
            grid[grid_y, cx] = int(config["occupied_value"])
        elif ground_count >= int(config["min_ground_points"]):
            grid[grid_y, cx] = int(config["free_value"])
    return {
        "grid": grid,
        "origin": [float(min_xy[0]), float(min_xy[1]), 0.0],
        "resolution": resolution,
    }


def write_grid_csv(path: str | Path, grid: np.ndarray) -> None:
    with Path(path).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerows(grid.tolist())


def write_pgm(path: str | Path, grid: np.ndarray) -> None:
    path = Path(path)
    pgm = grid.copy()
    pgm[pgm < 0] = 205
    with path.open("w", encoding="ascii") as handle:
        handle.write("P2\n")
        handle.write(f"{pgm.shape[1]} {pgm.shape[0]}\n255\n")
        for row in pgm:
            values = [str(255 - int(v) if v <= 100 else int(v)) for v in row]
            handle.write(" ".join(values) + "\n")
