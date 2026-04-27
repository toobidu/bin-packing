from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import List


@dataclass
class Chromosome:
    package_order: List[str] = field(default_factory=list)

    def copy(self) -> "Chromosome":
        return Chromosome(package_order=list(self.package_order))


def random_chromosome(package_ids: List[str], rng: random.Random) -> Chromosome:
    order = list(package_ids)
    rng.shuffle(order)
    return Chromosome(package_order=order)


def order_crossover(p1: Chromosome, p2: Chromosome, rng: random.Random) -> Chromosome:
    n = len(p1.package_order)
    if n < 2:
        return p1.copy()

    start, end = sorted(rng.sample(range(n), 2))
    child: List[str | None] = [None] * n
    child[start:end] = p1.package_order[start:end]

    fill = [g for g in p2.package_order if g not in set(p1.package_order[start:end])]
    j = 0
    for i in range(n):
        if child[i] is None:
            child[i] = fill[j]
            j += 1

    return Chromosome(package_order=[g for g in child if g is not None])


def swap_mutation(chrom: Chromosome, rng: random.Random) -> Chromosome:
    if len(chrom.package_order) < 2:
        return chrom
    new_order = list(chrom.package_order)
    i, j = rng.sample(range(len(new_order)), 2)
    new_order[i], new_order[j] = new_order[j], new_order[i]
    return Chromosome(package_order=new_order)


def insert_mutation(chrom: Chromosome, rng: random.Random) -> Chromosome:
    n = len(chrom.package_order)
    if n < 2:
        return chrom
    new_order = list(chrom.package_order)
    i = rng.randrange(n)
    j = rng.randrange(n)
    gene = new_order.pop(i)
    new_order.insert(j, gene)
    return Chromosome(package_order=new_order)
