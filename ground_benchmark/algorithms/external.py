from __future__ import annotations

from ground_benchmark.algorithms.base import GroundSegmenter, register_algorithm


class ExternalPlaceholderSegmenter(GroundSegmenter):
    name = "external"

    def segment(self, cloud):
        raise RuntimeError(
            f"{self.name} adapter is scaffolded but not connected yet. "
            "Please configure the external dependency or executable in its YAML."
        )


@register_algorithm("pmf")
class PmfSegmenter(ExternalPlaceholderSegmenter):
    name = "pmf"


@register_algorithm("csf")
class CsfSegmenter(ExternalPlaceholderSegmenter):
    name = "csf"


@register_algorithm("gseg3d")
class Gseg3dSegmenter(ExternalPlaceholderSegmenter):
    name = "gseg3d"

