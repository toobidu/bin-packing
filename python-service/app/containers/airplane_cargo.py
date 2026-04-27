"""Khoang chứa hàng máy bay — mặt cắt ngang gần dạng D (sàn phẳng + nóc cong).

Tham số mặc định mô phỏng main-deck của một narrowbody freighter (~A321F):
    - chiều dài khoang  : 3400 cm
    - sàn rộng         : 280 cm (đáy phẳng)
    - chiều cao max    : 220 cm (giữa khoang)
"""
from __future__ import annotations

import math

from app.solver.container import VoxelContainer


def build_narrowbody_cargo(
    length_cm: float = 3400.0,
    floor_width_cm: float = 280.0,
    max_height_cm: float = 220.0,
    fillet_radius_cm: float = 40.0,
    voxel_size_cm: float = 10.0,
    max_weight_kg: float = 23_000.0,
) -> VoxelContainer:
    """Khoang sàn phẳng, hai mép trên bo tròn (fillet) bán kính `fillet_radius_cm`.

    Voxel coi là "có thể chứa" nếu tâm voxel nằm trong mặt cắt.
    """
    cz_center = floor_width_cm / 2.0
    fillet_cy = max_height_cm - fillet_radius_cm
    fillet_left_cz = fillet_radius_cm
    fillet_right_cz = floor_width_cm - fillet_radius_cm

    def inside(x_cm: float, y_cm: float, z_cm: float) -> bool:
        if not (0 <= x_cm <= length_cm):
            return False
        if not (0 <= y_cm <= max_height_cm):
            return False
        if not (0 <= z_cm <= floor_width_cm):
            return False

        if y_cm <= fillet_cy:
            return True

        # Vùng phía trên fillet line: phải nằm trong fillet bo tròn 2 mép trên.
        if z_cm < fillet_left_cz:
            dz = z_cm - fillet_left_cz
            dy = y_cm - fillet_cy
            return dz * dz + dy * dy <= fillet_radius_cm * fillet_radius_cm
        if z_cm > fillet_right_cz:
            dz = z_cm - fillet_right_cz
            dy = y_cm - fillet_cy
            return dz * dz + dy * dy <= fillet_radius_cm * fillet_radius_cm
        return True

    return VoxelContainer.from_implicit(
        bounds_cm=(length_cm, floor_width_cm, max_height_cm),
        inside_fn=inside,
        voxel_size_cm=voxel_size_cm,
        max_weight_kg=max_weight_kg,
    )


def build_widebody_lower_deck(
    length_cm: float = 4400.0,
    inner_radius_cm: float = 220.0,
    voxel_size_cm: float = 10.0,
    max_weight_kg: float = 35_000.0,
) -> VoxelContainer:
    """Lower deck (cargo hold) widebody — mặt cắt là cung tròn cụt (chord = 2*chord_half)."""
    chord_half = inner_radius_cm * math.sin(math.radians(70))
    floor_offset = inner_radius_cm * math.cos(math.radians(70))
    height_total = inner_radius_cm - floor_offset
    width_total = 2 * chord_half

    def inside(x_cm: float, y_cm: float, z_cm: float) -> bool:
        if not (0 <= x_cm <= length_cm):
            return False
        cz = z_cm - chord_half
        cy = y_cm + floor_offset
        return cz * cz + cy * cy <= inner_radius_cm * inner_radius_cm and y_cm >= 0

    return VoxelContainer.from_implicit(
        bounds_cm=(length_cm, width_total, height_total),
        inside_fn=inside,
        voxel_size_cm=voxel_size_cm,
        max_weight_kg=max_weight_kg,
    )
