from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Callable, Tuple

import numpy as np


class Container(ABC):
    """Bao đóng cho mọi loại khoang chứa: hộp chữ nhật hoặc shape bất kỳ."""

    max_weight_kg: float

    @property
    @abstractmethod
    def bounds(self) -> Tuple[float, float, float]:
        """Bounding box (L, W, H) của container theo cm."""

    @property
    @abstractmethod
    def total_volume_cm3(self) -> float:
        """Thể tích thực tế (loại trừ vùng trống của shape bất kỳ)."""

    @abstractmethod
    def fits_box(self, x: float, y: float, z: float, length: float, width: float, height: float) -> bool:
        """Box đặt tại (x,y,z) với kích thước (l,w,h) có nằm hoàn toàn trong container không."""


class RectangularContainer(Container):
    def __init__(self, length_cm: float, width_cm: float, height_cm: float, max_weight_kg: float = 1e9):
        self.length_cm = length_cm
        self.width_cm = width_cm
        self.height_cm = height_cm
        self.max_weight_kg = max_weight_kg

    @property
    def bounds(self) -> Tuple[float, float, float]:
        return self.length_cm, self.width_cm, self.height_cm

    @property
    def total_volume_cm3(self) -> float:
        return self.length_cm * self.width_cm * self.height_cm

    def fits_box(self, x: float, y: float, z: float, length: float, width: float, height: float) -> bool:
        return (
            x >= 0 and y >= 0 and z >= 0
            and x + length <= self.length_cm
            and z + width <= self.width_cm
            and y + height <= self.height_cm
        )


class VoxelContainer(Container):
    """Container bất kỳ rời rạc hoá thành lưới voxel.

    Trục: x = chiều dài (xếp từ đầu container về cuối),
          y = chiều cao (sàn → trần),
          z = chiều rộng (thành trái → thành phải).
    """

    def __init__(self, occupancy: np.ndarray, voxel_size_cm: float, max_weight_kg: float = 1e9):
        if occupancy.ndim != 3 or occupancy.dtype != np.bool_:
            raise ValueError("occupancy phải là numpy bool array shape (nx, ny, nz)")
        self.occupancy = occupancy
        self.voxel_size_cm = voxel_size_cm
        self.max_weight_kg = max_weight_kg
        self.nx, self.ny, self.nz = occupancy.shape

    @property
    def bounds(self) -> Tuple[float, float, float]:
        return (
            self.nx * self.voxel_size_cm,
            self.nz * self.voxel_size_cm,
            self.ny * self.voxel_size_cm,
        )

    @property
    def total_volume_cm3(self) -> float:
        return float(self.occupancy.sum()) * (self.voxel_size_cm ** 3)

    def fits_box(self, x: float, y: float, z: float, length: float, width: float, height: float) -> bool:
        v = self.voxel_size_cm
        ix0 = int(np.floor(x / v + 1e-9))
        iy0 = int(np.floor(y / v + 1e-9))
        iz0 = int(np.floor(z / v + 1e-9))
        ix1 = int(np.ceil((x + length) / v - 1e-9))
        iy1 = int(np.ceil((y + height) / v - 1e-9))
        iz1 = int(np.ceil((z + width) / v - 1e-9))

        if ix0 < 0 or iy0 < 0 or iz0 < 0:
            return False
        if ix1 > self.nx or iy1 > self.ny or iz1 > self.nz:
            return False

        return bool(self.occupancy[ix0:ix1, iy0:iy1, iz0:iz1].all())

    @classmethod
    def from_implicit(
        cls,
        bounds_cm: Tuple[float, float, float],
        inside_fn: Callable[[float, float, float], bool],
        voxel_size_cm: float = 5.0,
        max_weight_kg: float = 1e9,
    ) -> "VoxelContainer":
        """Build voxel container từ hàm `inside_fn(x_cm, y_cm, z_cm) -> bool`.

        Mỗi voxel coi là "có thể chứa" nếu tâm voxel thoả `inside_fn`.
        """
        length_cm, width_cm, height_cm = bounds_cm
        nx = int(np.ceil(length_cm / voxel_size_cm))
        ny = int(np.ceil(height_cm / voxel_size_cm))
        nz = int(np.ceil(width_cm / voxel_size_cm))

        xs = (np.arange(nx) + 0.5) * voxel_size_cm
        ys = (np.arange(ny) + 0.5) * voxel_size_cm
        zs = (np.arange(nz) + 0.5) * voxel_size_cm

        occ = np.zeros((nx, ny, nz), dtype=bool)
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                for k, z in enumerate(zs):
                    occ[i, j, k] = inside_fn(float(x), float(y), float(z))

        return cls(occupancy=occ, voxel_size_cm=voxel_size_cm, max_weight_kg=max_weight_kg)
