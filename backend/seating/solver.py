"""Simulated-annealing seating solver.

Hard constraints (never violated in the returned plan):
  * table capacity
  * wheelchair slots per table
  * "apart" rules (the feuding uncles)
  * pinned guests (the couple insisted on a specific table)

Soft preferences (maximised, tunable through Weights):
  * warmth for grandparents and guests who feel the cold
  * shelter from draughts
  * families seated together
  * balanced table sizes
  * "together" rules
  * stability when re-solving after a late RSVP
"""
from __future__ import annotations

import math
import random
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from .models import Guest, Rule, Table

HARD_PENALTY = 1_000.0
ITERATIONS_PER_GUEST = 60


@dataclass(frozen=True)
class Weights:
    """Knobs the couple can turn between "cosy" and "keep the family together"."""

    warmth: float = 1.0
    family: float = 6.0
    balance: float = 0.4
    churn: float = 0.0


@dataclass
class Plan:
    """A seating assignment plus the numbers behind it."""

    assignment: dict[str, str]  # guest id -> table id
    score: float
    hard_violations: int
    moved: list[str] = field(default_factory=list)


def evaluate(
    assignment: dict[str, str],
    guests: dict[str, Guest],
    tables: dict[str, Table],
    rules: list[Rule],
    prev: dict[str, str] | None = None,
    weights: Weights = Weights(),
    pins: dict[str, str] | None = None,
) -> tuple[int, float]:
    """Return (hard_violations, soft_score) for an assignment."""
    pins = pins or {}
    hard = 0
    soft = 0.0

    occupancy = Counter(assignment.values())
    wheels = Counter(
        assignment[g.id] for g in guests.values() if g.wheelchair and g.id in assignment
    )

    for tid, table in tables.items():
        count = occupancy.get(tid, 0)
        if count > table.capacity:
            hard += count - table.capacity
        if wheels.get(tid, 0) > table.wheelchair_slots:
            hard += wheels[tid] - table.wheelchair_slots

    for guest in guests.values():
        tid = assignment.get(guest.id)
        if tid is None:
            hard += 1
            continue
        table = tables[tid]
        if guest.needs_warm:
            soft += weights.warmth * (3.0 * table.warmth - 2.0 * table.draught)
        elif guest.age >= 65:
            soft += weights.warmth * (1.5 * table.warmth - 1.5 * table.draught)

    family_tables: dict[str, set[str]] = defaultdict(set)
    for gid, tid in assignment.items():
        family_tables[guests[gid].family].add(tid)
    for tids in family_tables.values():
        soft -= weights.family * (len(tids) - 1)

    target = len(assignment) / max(len(tables), 1)
    for tid in tables:
        soft -= weights.balance * abs(occupancy.get(tid, 0) - target)

    for rule in rules:
        ta, tb = assignment.get(rule.a), assignment.get(rule.b)
        if ta is None or tb is None:
            continue
        if ta == tb:
            if rule.kind == "apart":
                hard += 1
            else:
                soft += rule.weight
        elif rule.kind == "together":
            soft -= rule.weight

    for gid, tid in pins.items():
        if gid in assignment and assignment[gid] != tid:
            hard += 1

    if prev is not None and weights.churn:
        for gid, tid in assignment.items():
            if gid in prev and prev[gid] != tid:
                soft -= weights.churn

    return hard, soft


def _initial(
    guests: dict[str, Guest],
    tables: dict[str, Table],
    prev: dict[str, str] | None,
    pins: dict[str, str],
    rng: random.Random,
) -> dict[str, str]:
    """Greedy warm start: pins first, keep the previous plan, seat families in blocks."""
    assignment: dict[str, str] = {}
    capacity = {t.id: t.capacity for t in tables.values()}
    load: Counter[str] = Counter()

    for gid in sorted(pins):
        assignment[gid] = pins[gid]
        load[pins[gid]] += 1

    if prev:
        for gid in sorted(guests):
            if gid in assignment:
                continue
            tid = prev.get(gid)
            if tid in capacity and load[tid] < capacity[tid]:
                assignment[gid] = tid
                load[tid] += 1

    families: dict[str, list[Guest]] = defaultdict(list)
    for guest in sorted(guests.values(), key=lambda g: g.id):
        if guest.id not in assignment:
            families[guest.family].append(guest)

    table_ids = sorted(capacity)
    cursor = 0
    for family in sorted(families, key=lambda f: (-len(families[f]), f)):
        for guest in families[family]:
            for _ in range(len(table_ids)):
                tid = table_ids[cursor % len(table_ids)]
                cursor += 1
                if load[tid] < capacity[tid]:
                    assignment[guest.id] = tid
                    load[tid] += 1
                    break
            else:
                raise ValueError("Not enough seats for every guest")

    return assignment


def solve(
    guests: list[Guest],
    tables: list[Table],
    rules: list[Rule] | tuple[Rule, ...] = (),
    *,
    seed: int = 7,
    prev: dict[str, str] | None = None,
    weights: Weights | None = None,
    pins: dict[str, str] | None = None,
    iterations: int | None = None,
) -> Plan:
    """Find a seating plan. Deterministic for a given seed and input."""
    weights = weights or Weights()
    guest_map = {g.id: g for g in guests if g.rsvp}
    table_map = {t.id: t for t in tables}
    rule_list = list(rules)
    pin_map = {
        gid: tid
        for gid, tid in (pins or {}).items()
        if gid in guest_map and tid in table_map
    }

    if not guest_map:
        return Plan({}, 0.0, 0)

    total_capacity = sum(t.capacity for t in table_map.values())
    if total_capacity < len(guest_map):
        raise ValueError(f"{len(guest_map)} guests but only {total_capacity} seats")

    rng = random.Random(seed)
    assignment = _initial(guest_map, table_map, prev, pin_map, rng)

    def cost(a: dict[str, str]) -> float:
        hard, soft = evaluate(a, guest_map, table_map, rule_list, prev, weights, pin_map)
        return hard * HARD_PENALTY - soft

    current = cost(assignment)
    best = dict(assignment)
    best_cost = current

    ids = sorted(guest_map)
    table_ids = sorted(table_map)
    iters = iterations or ITERATIONS_PER_GUEST * len(ids)
    t0 = max(30.0, abs(current) * 0.02)
    t1 = 0.1

    for i in range(iters):
        temp = t0 * (t1 / t0) ** (i / max(iters - 1, 1))
        if len(ids) > 1 and rng.random() < 0.5:
            a, b = rng.sample(ids, 2)
            if assignment[a] == assignment[b]:
                continue
            assignment[a], assignment[b] = assignment[b], assignment[a]
            new = cost(assignment)
            if new <= current or rng.random() < math.exp((current - new) / temp):
                current = new
            else:
                assignment[a], assignment[b] = assignment[b], assignment[a]
        else:
            a = rng.choice(ids)
            tid = rng.choice(table_ids)
            if assignment[a] == tid:
                continue
            old = assignment[a]
            assignment[a] = tid
            new = cost(assignment)
            if new <= current or rng.random() < math.exp((current - new) / temp):
                current = new
            else:
                assignment[a] = old

        if current < best_cost:
            best_cost = current
            best = dict(assignment)

    hard, _ = evaluate(best, guest_map, table_map, rule_list, None, weights, pin_map)
    _, score = evaluate(best, guest_map, table_map, rule_list)
    moved = sorted(
        gid for gid in best if prev is not None and gid in prev and prev[gid] != best[gid]
    )
    return Plan(assignment=best, score=round(score, 2), hard_violations=hard, moved=moved)
