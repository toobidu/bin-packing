"""Đánh giá GA đã tune trên 3 loại container: hộp xe tải, máy bay narrowbody, lower deck.

Chạy:
    python -m training.benchmark_runner
    python -m training.benchmark_runner --config training/results/best_config.json --instances 30

Output:
    training/results/benchmark_<timestamp>.json   — số liệu chi tiết
    in stdout bảng tổng kết theo container.
"""
from __future__ import annotations

import argparse
import json
import statistics
import time
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from loguru import logger
from tqdm import tqdm

from app.containers.airplane_cargo import build_narrowbody_cargo, build_widebody_lower_deck
from app.solver.container import Container, RectangularContainer
from app.solver.genetic_algorithm import GAConfig, GeneticAlgorithm
from training.synthetic_generator import (
    Instance,
    generate_instances,
    load_instances,
    save_instances,
)


RESULTS_DIR = Path(__file__).parent / "results"
DEFAULT_CONFIG_PATH = RESULTS_DIR / "best_config.json"
BENCHMARK_INSTANCES_PATH = RESULTS_DIR / "benchmark_instances.json"


def load_config(path: Path | None) -> GAConfig:
    if path is None or not path.exists():
        logger.warning(f"Không thấy {path}, dùng GAConfig mặc định.")
        return GAConfig()
    raw = json.loads(path.read_text())
    raw.pop("seed", None)
    return GAConfig(**raw)


def get_instances(n: int, refresh: bool) -> List[Instance]:
    if BENCHMARK_INSTANCES_PATH.exists() and not refresh:
        existing = load_instances(BENCHMARK_INSTANCES_PATH)
        if len(existing) >= n:
            return existing[:n]

    logger.info(f"Sinh {n} benchmark instances mới…")
    instances = generate_instances(n_instances=n, n_packages_range=(60, 150), base_seed=9999)
    save_instances(instances, BENCHMARK_INSTANCES_PATH)
    return instances


def build_container_suite() -> Dict[str, Container]:
    return {
        "truck_6m":         RectangularContainer(600, 240, 240, max_weight_kg=10_000),
        "truck_12m":        RectangularContainer(1200, 245, 270, max_weight_kg=24_000),
        "airplane_narrow":  build_narrowbody_cargo(voxel_size_cm=10.0),
        "airplane_wide":    build_widebody_lower_deck(voxel_size_cm=10.0),
    }


def run_one(ga: GeneticAlgorithm, instance: Instance, container: Container) -> dict:
    t0 = time.perf_counter()
    res = ga.solve(instance.packages, container)
    elapsed = time.perf_counter() - t0
    pack = res.best_packing
    return {
        "instance": instance.name,
        "n_packages": instance.n_packages,
        "placed": pack.placed_count,
        "unplaced": pack.unplaced_count,
        "utilization_pct": pack.utilization_pct,
        "total_weight_kg": round(pack.total_weight_kg, 1),
        "generations": res.generations_run,
        "elapsed_sec": round(elapsed, 2),
    }


def summarise(rows: List[dict]) -> dict:
    util = [r["utilization_pct"] for r in rows]
    placed_ratio = [r["placed"] / r["n_packages"] for r in rows]
    elapsed = [r["elapsed_sec"] for r in rows]
    return {
        "n": len(rows),
        "utilization_mean": round(statistics.mean(util), 2),
        "utilization_p10": round(statistics.quantiles(util, n=10)[0], 2) if len(util) >= 10 else None,
        "utilization_max": round(max(util), 2),
        "placed_ratio_mean": round(statistics.mean(placed_ratio), 3),
        "elapsed_sec_mean": round(statistics.mean(elapsed), 2),
        "elapsed_sec_max": round(max(elapsed), 2),
    }


def run(config: GAConfig, n_instances: int, refresh: bool) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    instances = get_instances(n_instances, refresh)
    containers = build_container_suite()

    logger.info(f"Benchmark: {len(instances)} instances × {len(containers)} containers")
    logger.info(f"GAConfig: {asdict(config)}")

    report: Dict[str, dict] = {
        "config": asdict(config),
        "containers": {},
    }

    for cname, container in containers.items():
        logger.info(f"--- Container: {cname} (vol={container.total_volume_cm3/1e6:.2f} m³) ---")
        ga = GeneticAlgorithm(config=config)
        rows = [run_one(ga, inst, container) for inst in tqdm(instances, desc=cname)]
        summary = summarise(rows)
        report["containers"][cname] = {
            "summary": summary,
            "rows": rows,
        }
        logger.info(
            f"  util mean={summary['utilization_mean']:.2f}% "
            f"placed={summary['placed_ratio_mean']*100:.1f}% "
            f"time={summary['elapsed_sec_mean']:.2f}s"
        )

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = RESULTS_DIR / f"benchmark_{stamp}.json"
    out.write_text(json.dumps(report, indent=2))
    logger.info(f"Báo cáo chi tiết: {out}")

    print("\n" + "=" * 78)
    print(f"{'Container':<22}{'util mean':>12}{'util max':>12}{'placed%':>12}{'time s':>12}")
    print("-" * 78)
    for cname, data in report["containers"].items():
        s = data["summary"]
        print(
            f"{cname:<22}{s['utilization_mean']:>11.2f}%{s['utilization_max']:>11.2f}%"
            f"{s['placed_ratio_mean']*100:>11.1f}%{s['elapsed_sec_mean']:>12.2f}"
        )
    print("=" * 78)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH)
    parser.add_argument("--instances", type=int, default=20)
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()

    run(load_config(args.config), args.instances, args.refresh)


if __name__ == "__main__":
    main()
