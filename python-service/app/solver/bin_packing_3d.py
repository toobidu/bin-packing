from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from app.solver.container import Container
from app.solver.schemas import Fragility, Package, PackingResult, PlacedPackage

Orientation = Tuple[float, float, float, int]


class BinPacking3D:
    """Đặt kiện hàng theo Extreme Point heuristic, tương thích cả container hộp và voxel."""

    def __init__(self, container: Container):
        self.container = container

    def pack(self, package_order: List[str], packages: List[Package]) -> PackingResult:
        pkg_map: Dict[str, Package] = {p.id: p for p in packages}
        placed: List[PlacedPackage] = []
        unplaced: List[Package] = []
        extreme_points: List[Tuple[float, float, float]] = [(0.0, 0.0, 0.0)]
        total_weight = 0.0

        for pkg_id in package_order:
            pkg = pkg_map[pkg_id]

            if total_weight + pkg.weight_kg > self.container.max_weight_kg:
                unplaced.append(pkg)
                continue

            placement = self._find_best_placement(pkg, placed, extreme_points)
            if placement is None:
                unplaced.append(pkg)
                continue

            placed.append(placement)
            total_weight += pkg.weight_kg
            self._update_extreme_points(extreme_points, placement)

        used_volume = sum(p.volume for p in placed)

        return PackingResult(
            placed=placed,
            unplaced=unplaced,
            container_volume_cm3=self.container.total_volume_cm3,
            used_volume_cm3=used_volume,
            total_weight_kg=total_weight,
        )

    def _orientations(self, pkg: Package) -> List[Orientation]:
        l, w, h = pkg.length_cm, pkg.width_cm, pkg.height_cm

        if pkg.keep_upright:
            candidates = [(l, w, h, 0), (w, l, h, 90)]
        else:
            candidates = [
                (l, w, h, 0),
                (w, l, h, 90),
                (l, h, w, 0),
                (h, l, w, 0),
                (w, h, l, 0),
                (h, w, l, 0),
            ]

        bx, bz, by = self.container.bounds
        return [o for o in candidates if o[0] <= bx and o[1] <= bz and o[2] <= by]

    def _find_best_placement(
        self,
        pkg: Package,
        placed: List[PlacedPackage],
        extreme_points: List[Tuple[float, float, float]],
    ) -> Optional[PlacedPackage]:
        best: Optional[PlacedPackage] = None
        best_score = float("inf")

        for x, y, z in extreme_points:
            for eff_l, eff_w, eff_h, rotation in self._orientations(pkg):
                if not self.container.fits_box(x, y, z, eff_l, eff_w, eff_h):
                    continue

                candidate = PlacedPackage(
                    package_id=pkg.id,
                    x=x, y=y, z=z,
                    rotation=rotation,
                    effective_length=eff_l,
                    effective_width=eff_w,
                    effective_height=eff_h,
                    weight_kg=pkg.weight_kg,
                )

                if self._has_overlap(candidate, placed):
                    continue

                if pkg.fragility in (Fragility.FRAGILE, Fragility.VERY_FRAGILE):
                    if self._has_anything_above(candidate, placed):
                        continue

                if not self._has_support(candidate, placed):
                    continue

                # Ưu tiên xếp thấp (y nhỏ) → trước (x nhỏ) → trái (z nhỏ).
                score = y * 1_000_000 + x * 1_000 + z
                if score < best_score:
                    best_score = score
                    best = candidate

        return best

    @staticmethod
    def _has_overlap(c: PlacedPackage, placed: List[PlacedPackage]) -> bool:
        for p in placed:
            if (
                c.x < p.x + p.effective_length and c.x + c.effective_length > p.x
                and c.y < p.y + p.effective_height and c.y + c.effective_height > p.y
                and c.z < p.z + p.effective_width and c.z + c.effective_width > p.z
            ):
                return True
        return False

    @staticmethod
    def _has_anything_above(c: PlacedPackage, placed: List[PlacedPackage]) -> bool:
        cx0, cx1 = c.x, c.x + c.effective_length
        cz0, cz1 = c.z, c.z + c.effective_width
        for p in placed:
            if p.y < c.y + c.effective_height:
                continue
            if p.x + p.effective_length <= cx0 or p.x >= cx1:
                continue
            if p.z + p.effective_width <= cz0 or p.z >= cz1:
                continue
            return True
        return False

    @staticmethod
    def _has_support(c: PlacedPackage, placed: List[PlacedPackage], min_overlap_ratio: float = 0.7) -> bool:
        if c.y <= 1e-6:
            return True
        base_area = c.effective_length * c.effective_width
        if base_area <= 0:
            return False

        supported = 0.0
        for p in placed:
            top_y = p.y + p.effective_height
            if abs(top_y - c.y) > 1e-6:
                continue
            ox = max(0.0, min(c.x + c.effective_length, p.x + p.effective_length) - max(c.x, p.x))
            oz = max(0.0, min(c.z + c.effective_width, p.z + p.effective_width) - max(c.z, p.z))
            supported += ox * oz
        return supported / base_area >= min_overlap_ratio

    @staticmethod
    def _update_extreme_points(eps: list, placed: PlacedPackage) -> None:
        eps.append((placed.x + placed.effective_length, placed.y, placed.z))
        eps.append((placed.x, placed.y + placed.effective_height, placed.z))
        eps.append((placed.x, placed.y, placed.z + placed.effective_width))
