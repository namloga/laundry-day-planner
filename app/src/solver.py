import math
import random
import time
from dataclasses import dataclass, field
from .model import (
    Problem,
    Assignment,
    WASH,
    DRY,
    candidates,
    is_free,
)

@dataclass
class Result:
    assignments: list[Assignment]
    waiting: dict[str, str]
    N: int
    D: int
    F: int
    iterations: int = 0
    elapsed: float = 0.0
    log: list[dict] = field(default_factory=list)
    
def objective(problem, N, D):
    n = len(problem.requests)
    K = n * (problem.closes - problem.opens) + 1

    return K * (n - N) + D

def find_machines(problem, busy, t):
    w = next(
        (
            m for m in problem.washers
            if is_free(busy, m, t, t + WASH)
        ),
        None
    )

    d = next(
        (
            m for m in problem.dryers
            if is_free(
                busy, m, t + WASH, t + WASH + DRY
            )
        ),
        None
    )

    return w, d

def decoder(problem, order):
    busy = {
        m: intervals.copy()
        for m, intervals in problem.busy.items()
    }

    assignments = []
    waiting = {}
    D = 0

    for request in order:
        times = candidates(problem, request)

        for t in times:
            w, d = find_machines(problem, busy, t)

            if w is not None and d is not None:
                assignments.append(
                    Assignment(request.id, t, w, d)
                )

                busy[w].append((t, t + WASH))
                busy[d].append(
                    (t + WASH, t + WASH + DRY)
                )

                D += abs(t - request.preferred)
                break

        else:
            has_static_slot = any(
                all(
                    m is not None
                    for m in find_machines(
                        problem, problem.busy, t
                    )
                )
                for t in times
            )

            waiting[request.id] = (
                "not_in_plan" if has_static_slot
                else "no_static_slot"
            )

    N = len(assignments)

    return Result(
        assignments,
        waiting,
        N,
        D,
        objective(problem, N, D)
    )
    
def greedy(problem):
    result = decoder(problem, problem.requests)

    result.log = [{
        "iteration": 0,
        "N": result.N,
        "D": result.D,
        "F": result.F
    }]

    return result

def annealing(
    problem,
    seed=42,
    iterations=300,
    T0=100.0,
    alpha=0.98
):
    rng = random.Random(seed)

    order = list(problem.requests)
    current = greedy(problem)
    best = current

    log = current.log.copy()
    T = T0
    k = 0

    while len(order) >= 2 and k < iterations:

        # Получение нового порядка заявок
        new_order = order.copy()

        i, j = rng.sample(range(len(order)), 2)

        new_order[i], new_order[j] = (
            new_order[j], new_order[i]
        )

        # Построение нового расписания
        new = decoder(problem, new_order)

        delta = new.F - current.F

        # Принятие нового решения
        if delta <= 0 or (
            T > 0
            and rng.random() < math.exp(-delta / T)
        ):
            current = new
            order = new_order

            # Сохранение лучшего решения
            if current.F < best.F:
                best = current

                log.append({
                    "iteration": k + 1,
                    "N": best.N,
                    "D": best.D,
                    "F": best.F
                })

        # Снижение температуры
        k += 1
        T *= alpha

    best.iterations = k
    best.log = log

    return best

def validate_plan(problem, result):
    busy = {
        m: intervals.copy()
        for m, intervals in problem.busy.items()
    }

    requests = {
        r.id: r for r in problem.requests
    }

    seen = set()
    D = 0

    for a in result.assignments:

        if a.request not in requests or a.request in seen:
            raise ValueError(
                "Неизвестная или повторная заявка"
            )

        r = requests[a.request]

        if (
            a.washer not in problem.washers
            or a.dryer not in problem.dryers
        ):
            raise ValueError("Некорректный выбор машин")

        if (
            type(a.start) is not int
            or a.start not in candidates(problem, r)
        ):
            raise ValueError("Недопустимое время начала")

        t = a.start

        if (
            not is_free(busy, a.washer, t, t + WASH)
            or not is_free(
                busy, a.dryer,
                t + WASH, t + WASH + DRY
            )
        ):
            raise ValueError(
                "Пересечение интервалов занятости"
            )

        busy[a.washer].append((t, t + WASH))
        busy[a.dryer].append(
            (t + WASH, t + WASH + DRY)
        )

        seen.add(a.request)
        D += abs(t - r.preferred)

    if set(result.waiting) != set(requests) - seen:
        raise ValueError("Некорректный список ожидания")

    N = len(seen)

    if (N, D, objective(problem, N, D)) != (
        result.N, result.D, result.F
    ):
        raise ValueError("Некорректные показатели")
    
class Optimizer:

    def solve(self, problem: Problem, params: dict):
        method = params.get("method", "greedy")

        start = time.perf_counter()

        if method == "greedy":
            result = greedy(problem)

        elif method == "greedy_sa":
            seed = params.get("seed", 42)
            iterations = params.get("iterations", 300)
            T0 = params.get("T0", 100.0)
            alpha = params.get("alpha", 0.98)

            if type(seed) is not int:
                raise ValueError("Некорректный seed")

            if type(iterations) is not int or iterations < 0:
                raise ValueError("Некорректное число итераций")

            if (
                type(T0) not in (int, float)
                or not math.isfinite(T0)
                or T0 <= 0
            ):
                raise ValueError("Некорректная температура")

            if (
                type(alpha) not in (int, float)
                or not 0 < alpha < 1
            ):
                raise ValueError("Некорректный коэффициент охлаждения")

            result = annealing(
                problem, seed, iterations, T0, alpha
            )

        else:
            raise ValueError("Неизвестный метод оптимизации")

        validate_plan(problem, result)

        result.elapsed = time.perf_counter() - start

        return result