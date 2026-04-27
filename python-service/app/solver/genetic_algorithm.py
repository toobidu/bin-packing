from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Callable, List, Optional

import numpy as np

from app.solver.bin_packing_3d import BinPacking3D
from app.solver.chromosome import (
    Chromosome,
    insert_mutation,
    order_crossover,
    random_chromosome,
    swap_mutation,
)
from app.solver.container import Container
from app.solver.fitness import FitnessEvaluator, FitnessWeights
from app.solver.schemas import Package, PackingResult


@dataclass
class GAConfig:
    population_size: int = 100
    max_generations: int = 300
    mutation_rate: float = 0.1
    crossover_rate: float = 0.85
    elite_size: int = 8
    tournament_size: int = 5
    stagnation_limit: int = 50
    insert_mutation_prob: float = 0.5
    seed: Optional[int] = None


ProgressCallback = Callable[[int, float, int], None]


@dataclass
class GAResult:
    best_chromosome: Chromosome
    best_fitness: float
    best_packing: PackingResult
    generations_run: int
    fitness_history: List[float]


class GeneticAlgorithm:
    def __init__(self, config: GAConfig | None = None, weights: FitnessWeights | None = None):
        self.config = config or GAConfig()
        self.evaluator = FitnessEvaluator(weights=weights)
        self.rng = random.Random(self.config.seed)

    def solve(
        self,
        packages: List[Package],
        container: Container,
        progress_callback: Optional[ProgressCallback] = None,
    ) -> GAResult:
        if not packages:
            return GAResult(
                best_chromosome=Chromosome(),
                best_fitness=0.0,
                best_packing=PackingResult(container_volume_cm3=container.total_volume_cm3),
                generations_run=0,
                fitness_history=[],
            )

        pkg_ids = [p.id for p in packages]
        population = [random_chromosome(pkg_ids, self.rng) for _ in range(self.config.population_size)]

        best_chrom = population[0]
        best_fitness = float("-inf")
        history: List[float] = []
        stagnation = 0
        gen = 0

        for gen in range(self.config.max_generations):
            scores = [self.evaluator.evaluate(c, packages, container) for c in population]

            max_idx = int(np.argmax(scores))
            if scores[max_idx] > best_fitness:
                best_fitness = scores[max_idx]
                best_chrom = population[max_idx].copy()
                stagnation = 0
            else:
                stagnation += 1

            history.append(best_fitness)

            if progress_callback and gen % 5 == 0:
                pct = int((gen / self.config.max_generations) * 100)
                progress_callback(gen, best_fitness, pct)

            if stagnation >= self.config.stagnation_limit:
                break

            population = self._evolve(population, scores)

        best_packing = BinPacking3D(container).pack(best_chrom.package_order, packages)

        return GAResult(
            best_chromosome=best_chrom,
            best_fitness=best_fitness,
            best_packing=best_packing,
            generations_run=gen + 1,
            fitness_history=history,
        )

    def _evolve(self, population: List[Chromosome], scores: List[float]) -> List[Chromosome]:
        new_pop: List[Chromosome] = []

        elite_idx = np.argsort(scores)[-self.config.elite_size:]
        for i in elite_idx:
            new_pop.append(population[int(i)].copy())

        while len(new_pop) < self.config.population_size:
            p1 = self._tournament(population, scores)
            p2 = self._tournament(population, scores)

            child = (
                order_crossover(p1, p2, self.rng)
                if self.rng.random() < self.config.crossover_rate
                else p1.copy()
            )

            if self.rng.random() < self.config.mutation_rate:
                if self.rng.random() < self.config.insert_mutation_prob:
                    child = insert_mutation(child, self.rng)
                else:
                    child = swap_mutation(child, self.rng)

            new_pop.append(child)

        return new_pop

    def _tournament(self, population: List[Chromosome], scores: List[float]) -> Chromosome:
        k = min(self.config.tournament_size, len(population))
        contenders = self.rng.sample(range(len(population)), k)
        winner = max(contenders, key=lambda i: scores[i])
        return population[winner]
