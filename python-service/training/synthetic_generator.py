"""Sinh test instances ngẫu nhiên cho tuning và benchmark.

Hỗn hợp 4 lớp kiện: small / medium / large / very_large, phân phối kích thước log-uniform
trong dải thực tế của hàng FMCG + công nghiệp nhẹ.
"""
from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, List

from app.solver.schemas import Fragility, Package


@dataclass
class SizeClass:
    name: str
    weight: float
    dim_range_cm: tuple
    weight_kg_per_cm3: float
    fragile_prob: float = 0.0


DEFAULT_CLASSES: List[SizeClass] = [
    SizeClass("small",      0.45, (10, 35),   0.0006, fragile_prob=0.10),
    SizeClass("medium",     0.35, (30, 70),   0.0004, fragile_prob=0.05),
    SizeClass("large",      0.15, (60, 120),  0.0003, fragile_prob=0.02),
    SizeClass("very_large", 0.05, (100, 180), 0.0002, fragile_prob=0.0),
]


def generate_packages(
    n: int,
    rng: random.Random | None = None,
    classes: Iterable[SizeClass] = tuple(DEFAULT_CLASSES),
    upright_prob: float = 0.15,
) -> List[Package]:
    rng = rng or random.Random()
    classes = list(classes)
    weights = [c.weight for c in classes]

    pkgs: List[Package] = []
    for i in range(n):
        cls = rng.choices(classes, weights=weights, k=1)[0]
        lo, hi = cls.dim_range_cm
        l = rng.uniform(lo, hi)
        w = rng.uniform(lo, hi)
        h = rng.uniform(lo, hi)
        weight_kg = round(l * w * h * cls.weight_kg_per_cm3, 2)

        if rng.random() < cls.fragile_prob:
            fragility = Fragility.VERY_FRAGILE if rng.random() < 0.3 else Fragility.FRAGILE
        else:
            fragility = Fragility.NORMAL

        pkgs.append(Package(
            id=f"pkg-{i:04d}",
            length_cm=round(l, 1),
            width_cm=round(w, 1),
            height_cm=round(h, 1),
            weight_kg=weight_kg,
            fragility=fragility,
            keep_upright=rng.random() < upright_prob,
        ))
    return pkgs


@dataclass
class Instance:
    name: str
    n_packages: int
    seed: int
    packages: List[Package]


def generate_instances(
    n_instances: int,
    n_packages_range: tuple = (40, 120),
    base_seed: int = 42,
) -> List[Instance]:
    instances: List[Instance] = []
    for k in range(n_instances):
        seed = base_seed + k
        rng = random.Random(seed)
        n_pkg = rng.randint(*n_packages_range)
        instances.append(Instance(
            name=f"synth-{k:03d}",
            n_packages=n_pkg,
            seed=seed,
            packages=generate_packages(n_pkg, rng=rng),
        ))
    return instances


def save_instances(instances: List[Instance], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    serialised = [
        {
            "name": inst.name,
            "n_packages": inst.n_packages,
            "seed": inst.seed,
            "packages": [
                {**asdict(p), "fragility": p.fragility.value}
                for p in inst.packages
            ],
        }
        for inst in instances
    ]
    path.write_text(json.dumps(serialised, indent=2))


def load_instances(path: Path) -> List[Instance]:
    raw = json.loads(path.read_text())
    out: List[Instance] = []
    for item in raw:
        pkgs = [
            Package(
                id=p["id"],
                length_cm=p["length_cm"],
                width_cm=p["width_cm"],
                height_cm=p["height_cm"],
                weight_kg=p.get("weight_kg", 0.0),
                fragility=Fragility(p.get("fragility", "normal")),
                keep_upright=p.get("keep_upright", False),
            )
            for p in item["packages"]
        ]
        out.append(Instance(
            name=item["name"],
            n_packages=item["n_packages"],
            seed=item["seed"],
            packages=pkgs,
        ))
    return out


if __name__ == "__main__":
    instances = generate_instances(n_instances=50, base_seed=42)
    out_path = Path(__file__).parent / "results" / "instances_v1.json"
    save_instances(instances, out_path)
    print(f"Đã sinh {len(instances)} instances → {out_path}")
