from __future__ import annotations

import time
from typing import Any

import numpy as np
from scipy.spatial import cKDTree


def crop_cloud(points: np.ndarray, cfg: dict[str, Any]) -> tuple[np.ndarray, np.ndarray]:
    if not cfg.get("enabled", False):
        mask = np.ones(points.shape[0], dtype=bool)
        return points, mask
    mask = (
        (points[:, 0] >= cfg["min_x"])
        & (points[:, 0] <= cfg["max_x"])
        & (points[:, 1] >= cfg["min_y"])
        & (points[:, 1] <= cfg["max_y"])
        & (points[:, 2] >= cfg["min_z"])
        & (points[:, 2] <= cfg["max_z"])
    )
    return points[mask], mask


def voxel_downsample(points: np.ndarray, leaf_size: float) -> tuple[np.ndarray, np.ndarray]:
    if leaf_size <= 0:
        indices = np.arange(points.shape[0], dtype=np.int64)
        return points, indices
    voxel_keys = np.floor(points / leaf_size).astype(np.int64)
    _, unique_indices = np.unique(voxel_keys, axis=0, return_index=True)
    unique_indices.sort()
    return points[unique_indices], unique_indices


def sor_filter(points: np.ndarray, mean_k: int, stddev_mul: float) -> tuple[np.ndarray, np.ndarray]:
    if points.shape[0] <= max(3, mean_k):
        indices = np.arange(points.shape[0], dtype=np.int64)
        return points, indices
    tree = cKDTree(points)
    distances, _ = tree.query(points, k=min(mean_k + 1, points.shape[0]), workers=-1)
    neighbor_mean = distances[:, 1:].mean(axis=1)
    threshold = neighbor_mean.mean() + stddev_mul * neighbor_mean.std()
    mask = neighbor_mean <= threshold
    return points[mask], np.flatnonzero(mask)


def preprocess_cloud(points: np.ndarray, config: dict[str, Any]) -> tuple[np.ndarray, dict[str, Any]]:
    started = time.perf_counter()
    finite_mask = np.isfinite(points).all(axis=1)
    clean_points = points[finite_mask]
    cropped, crop_mask = crop_cloud(clean_points, config["crop"])
    downsampled, voxel_indices = voxel_downsample(cropped, config["voxel_leaf_size"])
    filtered, sor_indices = sor_filter(
        downsampled,
        int(config["sor_mean_k"]),
        float(config["sor_stddev_mul"]),
    )
    stats = {
        "original_points": int(points.shape[0]),
        "nan_or_inf_points": int((~finite_mask).sum()),
        "after_crop_points": int(cropped.shape[0]),
        "after_voxel_points": int(downsampled.shape[0]),
        "after_sor_points": int(filtered.shape[0]),
        "xyz_min": filtered.min(axis=0).tolist() if filtered.size else [0.0, 0.0, 0.0],
        "xyz_max": filtered.max(axis=0).tolist() if filtered.size else [0.0, 0.0, 0.0],
        "preprocessing_time_ms": (time.perf_counter() - started) * 1000.0,
        "index_maps": {
            "finite_indices": np.flatnonzero(finite_mask).tolist(),
            "crop_indices": np.flatnonzero(crop_mask).tolist(),
            "voxel_indices": voxel_indices.tolist(),
            "sor_indices": sor_indices.tolist(),
        },
    }
    return filtered, stats
