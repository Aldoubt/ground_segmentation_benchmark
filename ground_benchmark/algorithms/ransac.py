from __future__ import annotations

import math
import time
from typing import Any

import numpy as np

from ground_benchmark.algorithms.base import GroundSegmenter, register_algorithm
from ground_benchmark.types import SegmentationResult


def fit_plane(points: np.ndarray) -> np.ndarray:
    centroid = points.mean(axis=0)
    centered = points - centroid
    _, _, vh = np.linalg.svd(centered, full_matrices=False)
    normal = vh[-1]
    normal = normal / np.linalg.norm(normal)
    d = -np.dot(normal, centroid)
    return np.array([normal[0], normal[1], normal[2], d], dtype=np.float64)


def angle_to_z_axis(normal: np.ndarray) -> float:
    cos_theta = abs(float(normal[2])) / max(np.linalg.norm(normal), 1e-9)
    cos_theta = max(-1.0, min(1.0, cos_theta))
    return math.degrees(math.acos(cos_theta))


def run_ransac(points: np.ndarray, distance_threshold: float, max_angle_deg: float, seed: int, iterations: int) -> np.ndarray:
    if points.shape[0] < 3:
        return np.zeros(points.shape[0], dtype=bool)
    rng = np.random.default_rng(seed)
    best_inliers = np.zeros(points.shape[0], dtype=bool)
    for _ in range(iterations):
        sample_ids = rng.choice(points.shape[0], size=3, replace=False)
        plane = fit_plane(points[sample_ids])
        if angle_to_z_axis(plane[:3]) > max_angle_deg:
            continue
        distances = np.abs(points @ plane[:3] + plane[3]) / max(np.linalg.norm(plane[:3]), 1e-9)
        inliers = distances <= distance_threshold
        if inliers.sum() > best_inliers.sum():
            best_inliers = inliers
    return best_inliers


@register_algorithm("ransac_global")
class RansacGlobalSegmenter(GroundSegmenter):
    def segment(self, cloud: np.ndarray) -> SegmentationResult:
        started = time.perf_counter()
        inliers = run_ransac(
            cloud,
            float(self.config["distance_threshold"]),
            float(self.config["max_ground_angle_deg"]),
            int(self.config.get("random_seed", 42)),
            int(self.config.get("iterations", 200)),
        )
        labels = np.where(inliers, 1, 0).astype(np.uint8)
        return SegmentationResult(
            labels=labels,
            runtime_ms=(time.perf_counter() - started) * 1000.0,
            statistics={"ground_points": int(inliers.sum())},
            resolved_params=dict(self.config),
        )


@register_algorithm("ransac_tiled")
class RansacTiledSegmenter(GroundSegmenter):
    def segment(self, cloud: np.ndarray) -> SegmentationResult:
        started = time.perf_counter()
        tile_size = float(self.config["tile_size"])
        overlap = float(self.config.get("tile_overlap", 0.0))
        min_xy = cloud[:, :2].min(axis=0)
        max_xy = cloud[:, :2].max(axis=0)
        step = max(tile_size - overlap, 1e-3)
        labels = np.zeros(cloud.shape[0], dtype=np.uint8)
        tile_count = 0
        x = min_xy[0]
        while x <= max_xy[0]:
            y = min_xy[1]
            while y <= max_xy[1]:
                mask = (
                    (cloud[:, 0] >= x)
                    & (cloud[:, 0] < x + tile_size)
                    & (cloud[:, 1] >= y)
                    & (cloud[:, 1] < y + tile_size)
                )
                tile_idx = np.flatnonzero(mask)
                if tile_idx.size >= 20:
                    tile_inliers = run_ransac(
                        cloud[tile_idx],
                        float(self.config["distance_threshold"]),
                        float(self.config["max_ground_angle_deg"]),
                        int(self.config.get("random_seed", 42)) + tile_count,
                        int(self.config.get("iterations", 120)),
                    )
                    labels[tile_idx[tile_inliers]] = 1
                tile_count += 1
                y += step
            x += step
        return SegmentationResult(
            labels=labels,
            runtime_ms=(time.perf_counter() - started) * 1000.0,
            statistics={"ground_points": int((labels == 1).sum()), "tiles": tile_count},
            resolved_params=dict(self.config),
        )
