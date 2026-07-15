from __future__ import annotations

import time
from typing import Any

import numpy as np

from ground_benchmark.algorithms.base import GroundSegmenter, register_algorithm
from ground_benchmark.types import SegmentationResult


def percentile_stat(values: np.ndarray, mode: str) -> float:
    if mode == "min":
        return float(np.min(values))
    if mode == "percentile_10":
        return float(np.percentile(values, 10))
    if mode == "percentile_20":
        return float(np.percentile(values, 20))
    if mode == "lowest_20_percent_median":
        cutoff = max(1, int(np.ceil(values.size * 0.2)))
        return float(np.median(np.sort(values)[:cutoff]))
    raise ValueError(f"Unsupported elevation init mode: {mode}")


@register_algorithm("elevation_grid")
class ElevationGridSegmenter(GroundSegmenter):
    def segment(self, cloud: np.ndarray) -> SegmentationResult:
        started = time.perf_counter()
        resolution = float(self.config["resolution"])
        init_mode = self.config["initial_ground_mode"]
        threshold = float(self.config["ground_height_threshold"])
        xy = np.floor(cloud[:, :2] / resolution).astype(np.int64)
        unique_cells, inverse = np.unique(xy, axis=0, return_inverse=True)
        cell_heights = np.full(unique_cells.shape[0], np.nan, dtype=np.float64)
        cell_counts = np.zeros(unique_cells.shape[0], dtype=np.int64)
        for idx in range(unique_cells.shape[0]):
            z_values = cloud[inverse == idx, 2]
            cell_counts[idx] = z_values.size
            if z_values.size:
                cell_heights[idx] = percentile_stat(z_values, init_mode)
        labels = np.zeros(cloud.shape[0], dtype=np.uint8)
        unknown = np.zeros(cloud.shape[0], dtype=bool)
        for idx, ground_z in enumerate(cell_heights):
            point_ids = np.flatnonzero(inverse == idx)
            if cell_counts[idx] < int(self.config.get("min_points_per_cell", 3)) or np.isnan(ground_z):
                unknown[point_ids] = True
                continue
            rel = cloud[point_ids, 2] - ground_z
            labels[point_ids[rel <= threshold]] = 1
        labels[unknown] = 255
        return SegmentationResult(
            labels=labels,
            runtime_ms=(time.perf_counter() - started) * 1000.0,
            statistics={
                "ground_points": int((labels == 1).sum()),
                "unknown_points": int((labels == 255).sum()),
                "grid_cells": int(unique_cells.shape[0]),
            },
            resolved_params=dict(self.config),
        )
