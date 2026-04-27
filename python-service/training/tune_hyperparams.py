"""Optuna tuning cho GAConfig.

Chạy:
    python -m training.tune_hyperparams --trials 60 --eval-instances 8 --workers 4

Output:
    training/results/best_config.json
    training/results/optuna_study.db (SQLite, có thể resume)
"""
from __future__ import annotations

import argparse
import json
import statistics
from dataclasses import asdict
from pathlib import Path
from typing import List

import optuna
from loguru import logger

from app.solver.container import RectangularContainer
from app.solver.genetic_algorithm import GAConfig, GeneticAlgorithm
from training.synthetic_generator import (
    Instance,
    generate_instances,
    load_instances,
    save_instances,
)


RESULTS_DIR = Path(__file__).parent / "results"
DEFAULT_INSTANCES_PATH = RESULTS_DIR / "tuning_instances.json"
DEFAULT_BEST_PATH = RESULTS_DIR / "best_config.json"
DEFAULT_STUDY_DB = RESULTS_DIR / "optuna_study.db"

# Container "ảo" để tune trên (kích thước trung bình thùng xe tải VN).
TUNING_CONTAINER = RectangularContainer(
    length_cm=600.0,
    width_cm=240.0,
    height_cm=240.0,
    max_weight_kg=10_000.0,
)


def get_or_create_instances(n: int, refresh: bool) -> List[Instance]:
    if DEFAULT_INSTANCES_PATH.exists() and not refresh:
        instances = load_instances(DEFAULT_INSTANCES_PATH)
        if len(instances) >= n:
            return instances[:n]

    logger.info(f"Sinh {n} instances mới cho tuning…")
    instances = generate_instances(n_instances=n, base_seed=2026)
    save_instances(instances, DEFAULT_INSTANCES_PATH)
    return instances


def objective_factory(instances: List[Instance], gens_cap: int):
    def objective(trial: optuna.Trial) -> float:
        config = GAConfig(
            population_size=trial.suggest_int("population_size", 40, 200, step=10),
            max_generations=gens_cap,
            mutation_rate=trial.suggest_float("mutation_rate", 0.02, 0.35),
            crossover_rate=trial.suggest_float("crossover_rate", 0.55, 0.98),
            elite_size=trial.suggest_int("elite_size", 1, 20),
            tournament_size=trial.suggest_int("tournament_size", 2, 10),
            stagnation_limit=trial.suggest_int("stagnation_limit", 20, 80),
            insert_mutation_prob=trial.suggest_float("insert_mutation_prob", 0.0, 1.0),
            seed=12345,
        )

        utilizations: List[float] = []
        for inst in instances:
            ga = GeneticAlgorithm(config=config)
            res = ga.solve(inst.packages, TUNING_CONTAINER)
            utilizations.append(res.best_packing.utilization_pct)

            trial.report(statistics.mean(utilizations), step=len(utilizations))
            if trial.should_prune():
                raise optuna.TrialPruned()

        return statistics.mean(utilizations)

    return objective


def run(trials: int, eval_instances: int, gens_cap: int, workers: int, refresh: bool) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    instances = get_or_create_instances(eval_instances, refresh)
    logger.info(f"Tuning với {len(instances)} instances, {trials} trials, gens_cap={gens_cap}")

    storage = f"sqlite:///{DEFAULT_STUDY_DB.as_posix()}"
    study = optuna.create_study(
        study_name="ga_logipack",
        storage=storage,
        direction="maximize",
        load_if_exists=True,
        sampler=optuna.samplers.TPESampler(seed=2026),
        pruner=optuna.pruners.MedianPruner(n_warmup_steps=2),
    )

    study.optimize(
        objective_factory(instances, gens_cap),
        n_trials=trials,
        n_jobs=workers,
        show_progress_bar=True,
    )

    best = study.best_trial
    logger.info(f"Best mean utilization: {best.value:.2f}% (trial #{best.number})")
    logger.info(f"Best params: {best.params}")

    best_config = GAConfig(
        max_generations=600,
        seed=None,
        **{k: v for k, v in best.params.items()},
    )
    DEFAULT_BEST_PATH.write_text(json.dumps(asdict(best_config), indent=2))
    logger.info(f"Đã ghi config tốt nhất → {DEFAULT_BEST_PATH}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=60)
    parser.add_argument("--eval-instances", type=int, default=8,
                        help="Số instance dùng để đánh giá mỗi trial.")
    parser.add_argument("--gens-cap", type=int, default=120,
                        help="Trần số generation cho mỗi GA run trong tuning (giữ thấp để nhanh).")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--refresh", action="store_true",
                        help="Sinh lại instances tuning thay vì tái sử dụng file cũ.")
    args = parser.parse_args()

    run(
        trials=args.trials,
        eval_instances=args.eval_instances,
        gens_cap=args.gens_cap,
        workers=args.workers,
        refresh=args.refresh,
    )


if __name__ == "__main__":
    main()
