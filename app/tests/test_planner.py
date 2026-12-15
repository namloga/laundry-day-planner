import json
import unittest
from pathlib import Path
from src.model import parse, Assignment
from src.solver import Optimizer, validate_plan

class TestPlanner(unittest.TestCase):

    def setUp(self):
        path = (
            Path(__file__).resolve().parents[1]
            / "data" / "evening.json"
        )

        with open(path, encoding="utf-8") as f:
            self.data = json.load(f)

        self.problem = parse(self.data)
        self.optimizer = Optimizer()

    # Проверка жадного алгоритма
    def test_greedy(self):
        result = self.optimizer.solve(
            self.problem,
            {"method": "greedy"}
        )

        self.assertEqual(result.N, 1)
        self.assertEqual(result.D, 0)
        self.assertEqual(result.F, 1681)
        self.assertEqual(
            result.waiting["B"], "not_in_plan"
        )

        validate_plan(self.problem, result)

    # Проверка метода имитации отжига
    def test_annealing(self):
        result = self.optimizer.solve(
            self.problem,
            {"method": "greedy_sa", "seed": 42}
        )

        self.assertEqual(result.N, 2)
        self.assertEqual(result.D, 80)
        self.assertEqual(result.F, 80)
        self.assertFalse(result.waiting)

        validate_plan(self.problem, result)

    # Проверка пересечения назначений
    def test_overlap(self):
        result = self.optimizer.solve(
            self.problem,
            {"method": "greedy"}
        )

        result.assignments.append(
            Assignment("B", 1080, "W1", "D1")
        )

        with self.assertRaisesRegex(
            ValueError, "Пересечение интервалов"
        ):
            validate_plan(self.problem, result)

    # Проверка недоступности оборудования
    def test_closure(self):
        self.data["closures"] = [
            {
                "machine": "D1",
                "start": "07:30",
                "end": "21:30"
            }
        ]

        problem = parse(self.data)

        result = self.optimizer.solve(
            problem,
            {"method": "greedy"}
        )

        self.assertEqual(result.N, 0)

        self.assertEqual(
            result.waiting["A"], "no_static_slot"
        )

        self.assertEqual(
            result.waiting["B"], "no_static_slot"
        )

    # Учёт фиксированных бронирований
    def test_fixed_booking(self):
        self.data["fixed"] = [
            {
                "id": "F1",
                "start": "18:00",
                "washer": "W1",
                "dryer": "D1"
            }
        ]

        problem = parse(self.data)

        result = self.optimizer.solve(
            problem,
            {"method": "greedy"}
        )

        self.assertEqual(result.N, 1)
        self.assertEqual(result.D, 80)
        self.assertEqual(
            result.assignments[0].start, 1160
        )

        validate_plan(problem, result)

    # Проверка некорректных входных данных
    def test_invalid_input(self):
        self.data["requests"][0]["earliest"] = "20:00"

        with self.assertRaises(ValueError):
            parse(self.data)

    # Проверка воспроизводимости
    def test_seed(self):
        params = {
            "method": "greedy_sa",
            "seed": 42,
            "iterations": 300
        }

        first = self.optimizer.solve(
            self.problem, params
        )

        second = self.optimizer.solve(
            self.problem, params
        )

        self.assertEqual(
            first.assignments, second.assignments
        )

        self.assertEqual(first.F, second.F)
        self.assertEqual(first.log, second.log)

if __name__ == "__main__":
    unittest.main()