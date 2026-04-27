from __future__ import annotations

from dataclasses import dataclass
from typing import List

from app.solver.bin_packing_3d import BinPacking3D
from app.solver.chromosome import Chromosome
from app.solver.container import Container
from app.solver.schemas import Package, PackingResult


@dataclass
class FitnessWeights:
    utilization: float = 1.0
    placed_ratio: float = 0.3
    compactness: float = 0.1


class FitnessEvaluator:
    """Multi-objective scalar fitness. Càng cao càng tốt."""

    def __init__(self, weights: FitnessWeights | None = None):
        self.weights = weights or FitnessWeights()

    def evaluate(self, chrom: Chromosome, packages: List[Package], container: Container) -> float:
        result = BinPacking3D(container).pack(chrom.package_order, packages)
        return self.score(result, packages)

    def score(self, result: PackingResult, packages: List[Package]) -> float:
        n = len(packages)
        utilization = result.utilization_pct / 100.0
        placed_ratio = result.placed_count / n if n else 0.0
        compactness = self._compactness(result)

        w = self.weights
        return (
            w.utilization * utilization
            + w.placed_ratio * placed_ratio
            + w.compactness * compactness
        )

    @staticmethod
    def _compactness(result: PackingResult) -> float:
        """Tỉ lệ thể tích thực dùng / thể tích bounding box các kiện đã xếp.

        Càng gần 1 → các kiện càng dồn sát nhau → ít kẽ hở.
        """
        if not result.placed:
            return 0.0
        x_max = max(p.x + p.effective_length for p in result.placed)
        y_max = max(p.y + p.effective_height for p in result.placed)
        z_max = max(p.z + p.effective_width for p in result.placed)
        bbox_volume = x_max * y_max * z_max
        if bbox_volume <= 0:
            return 0.0
        return result.used_volume_cm3 / bbox_volume
