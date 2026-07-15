from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np


@dataclass
class SegmentationResult:
    labels: np.ndarray
    runtime_ms: float
    statistics: dict[str, Any] = field(default_factory=dict)
    resolved_params: dict[str, Any] = field(default_factory=dict)


@dataclass
class RunArtifacts:
    output_dir: Path
    config: dict[str, Any]
    dataset: str
    algorithm: str
    run_id: str

