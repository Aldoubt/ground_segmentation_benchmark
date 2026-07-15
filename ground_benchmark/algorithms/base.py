from __future__ import annotations

import time
from abc import ABC, abstractmethod
from typing import Any

import numpy as np

from ground_benchmark.types import SegmentationResult

ALGORITHMS: dict[str, type["GroundSegmenter"]] = {}


def register_algorithm(name: str):
    def decorator(cls: type["GroundSegmenter"]) -> type["GroundSegmenter"]:
        ALGORITHMS[name] = cls
        return cls

    return decorator


class GroundSegmenter(ABC):
    def __init__(self, config: dict[str, Any]):
        self.config = config

    @abstractmethod
    def segment(self, cloud: np.ndarray) -> SegmentationResult:
        raise NotImplementedError

    def fail_result(self, message: str) -> SegmentationResult:
        raise RuntimeError(message)

    @staticmethod
    def timer() -> float:
        return time.perf_counter()


def create_segmenter(name: str, config: dict[str, Any]) -> GroundSegmenter:
    if name not in ALGORITHMS:
        raise KeyError(f"Unsupported algorithm '{name}', available: {sorted(ALGORITHMS)}")
    return ALGORITHMS[name](config)

