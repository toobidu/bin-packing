from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class Fragility(str, Enum):
    NORMAL = "normal"
    FRAGILE = "fragile"
    VERY_FRAGILE = "very_fragile"


@dataclass
class Package:
    id: str
    length_cm: float
    width_cm: float
    height_cm: float
    weight_kg: float = 0.0
    fragility: Fragility = Fragility.NORMAL
    keep_upright: bool = False

    @property
    def volume(self) -> float:
        return self.length_cm * self.width_cm * self.height_cm


@dataclass
class PlacedPackage:
    package_id: str
    x: float
    y: float
    z: float
    rotation: int
    effective_length: float
    effective_width: float
    effective_height: float
    weight_kg: float = 0.0

    @property
    def volume(self) -> float:
        return self.effective_length * self.effective_width * self.effective_height


@dataclass
class PackingResult:
    placed: List[PlacedPackage] = field(default_factory=list)
    unplaced: List[Package] = field(default_factory=list)
    container_volume_cm3: float = 0.0
    used_volume_cm3: float = 0.0
    total_weight_kg: float = 0.0

    @property
    def utilization_pct(self) -> float:
        if self.container_volume_cm3 <= 0:
            return 0.0
        return round((self.used_volume_cm3 / self.container_volume_cm3) * 100.0, 2)

    @property
    def placed_count(self) -> int:
        return len(self.placed)

    @property
    def unplaced_count(self) -> int:
        return len(self.unplaced)
