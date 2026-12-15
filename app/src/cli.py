import argparse
import json
from dataclasses import asdict
from .model import parse, to_time, WASH, DRY
from .solver import Optimizer

def print_result(result):
    print("\n--- Результаты оптимизации ---")
    print(f"Обслужено заявок: {result.N}")
    print(f"Суммарное отклонение: {result.D} мин.")
    print(f"Целевая функция: {result.F}")
    print(f"Число итераций: {result.iterations}")
    print(f"Время расчёта: {result.elapsed:.4f} сек.")

    print("\n--- Расписание ---")

    for a in sorted(result.assignments, key=lambda a: a.start):
        wash_start = to_time(a.start)
        wash_end = to_time(a.start + WASH)
        dry_end = to_time(a.start + WASH + DRY)

        print(
            f"{a.request}: "
            f"{a.washer} {wash_start}-{wash_end}, "
            f"{a.dryer} {wash_end}-{dry_end}"
        )

    print("\n--- Список ожидания ---")

    reasons = {
        "no_static_slot": "Нет доступного времени",
        "not_in_plan": "Не удалось включить в расписание"
    }

    if not result.waiting:
        print("Все заявки обслужены")

    for rid, reason in result.waiting.items():
        print(f"{rid}: {reasons.get(reason, reason)}")

    print("\n--- Журнал расчёта ---")

    for row in result.log:
        print(
            f"Итерация {row['iteration']}: "
            f"N = {row['N']}, "
            f"D = {row['D']}, "
            f"F = {row['F']}"
        )

def main():
    parser = argparse.ArgumentParser(
        description="Оптимизация расписания прачечной"
    )

    parser.add_argument("input", help="Входной JSON-файл")

    parser.add_argument(
        "--method",
        choices=["greedy", "greedy_sa"],
        default="greedy"
    )

    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--iterations", type=int, default=300)
    parser.add_argument("--T0", type=float, default=100.0)
    parser.add_argument("--alpha", type=float, default=0.98)

    parser.add_argument(
        "--output",
        help="Файл для сохранения результата"
    )

    args = parser.parse_args()

    try:
        with open(args.input, encoding="utf-8") as f:
            problem = parse(json.load(f))

        params = {
            "method": args.method,
            "seed": args.seed,
            "iterations": args.iterations,
            "T0": args.T0,
            "alpha": args.alpha
        }

        optimizer = Optimizer()
        result = optimizer.solve(problem, params)

        print(f"Метод: {args.method}")
        print_result(result)

        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                json.dump(
                    asdict(result),
                    f,
                    ensure_ascii=False,
                    indent=2
                )

            print(f"\nРезультат сохранён: {args.output}")

    except (OSError, ValueError) as e:
        print(f"Ошибка: {e}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())