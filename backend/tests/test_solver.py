"""Tests for the seating solver: run with `python3 -m unittest discover`."""
import unittest
from collections import Counter

from seating import seed, solver
from seating.solver import Weights


class SolverTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guests, cls.tables, cls.rules = seed.demo_wedding()
        cls.plan = solver.solve(cls.guests, cls.tables, cls.rules, seed=7)

    def test_everyone_seated_once(self):
        active = {g.id for g in self.guests if g.rsvp}
        self.assertEqual(set(self.plan.assignment), active)
        self.assertEqual(len(self.plan.assignment), len(active))

    def test_no_hard_violations(self):
        self.assertEqual(self.plan.hard_violations, 0)

    def test_capacity_respected(self):
        counts = Counter(self.plan.assignment.values())
        capacities = {t.id: t.capacity for t in self.tables}
        for table_id, count in counts.items():
            self.assertLessEqual(count, capacities[table_id])

    def test_feuding_uncles_kept_apart(self):
        for rule in self.rules:
            if rule.kind == "apart":
                self.assertNotEqual(
                    self.plan.assignment[rule.a], self.plan.assignment[rule.b]
                )

    def test_deterministic_for_same_seed(self):
        again = solver.solve(self.guests, self.tables, self.rules, seed=7)
        self.assertEqual(again.assignment, self.plan.assignment)

    def test_late_rsvp_moves_few_guests(self):
        late = seed.late_guest("Aunt Minakshi", 0)
        again = solver.solve(
            self.guests + [late],
            self.tables,
            self.rules,
            seed=7,
            prev=self.plan.assignment,
            weights=Weights(churn=25),
        )
        self.assertEqual(again.hard_violations, 0)
        self.assertIn(late.id, again.assignment)
        self.assertLessEqual(len(again.moved), 6)

    def test_pins_are_respected(self):
        boss = self.guests[5]
        table = self.tables[8]
        plan = solver.solve(
            self.guests, self.tables, self.rules, seed=7, pins={boss.id: table.id}
        )
        self.assertEqual(plan.assignment[boss.id], table.id)
        self.assertEqual(plan.hard_violations, 0)

    def test_warmth_weight_moves_elders_closer_to_the_heater(self):
        def warmth_comfort(plan):
            tables = {t.id: t for t in self.tables}
            return sum(
                tables[plan.assignment[g.id]].warmth
                for g in self.guests
                if g.needs_warm
            )

        warm = solver.solve(
            self.guests, self.tables, self.rules, seed=7, weights=Weights(warmth=10)
        )
        self.assertEqual(warm.hard_violations, 0)
        self.assertGreaterEqual(warmth_comfort(warm), warmth_comfort(self.plan))

    def test_not_enough_capacity_raises(self):
        with self.assertRaises(ValueError):
            solver.solve(self.guests, self.tables[:2], self.rules)


if __name__ == "__main__":
    unittest.main()
