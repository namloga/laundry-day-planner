from dataclasses import dataclass
from datetime import date
import re


WASH = 80
DRY = 40
STEP = 10


@dataclass(frozen=True)
class Request:
    id: str
    earliest: int
    preferred: int
    latest: int


@dataclass(frozen=True)
class Assignment:
    request: str
    start: int
    washer: str
    dryer: str


@dataclass
class Problem:
    date: str
    opens: int
    closes: int
    washers: tuple[str, ...]
    dryers: tuple[str, ...]
    requests: list[Request]
    busy: dict[str, list[tuple[int, int]]]


def to_minutes(value):
    if value == "24:00":
        return 1440

    if not isinstance(value, str) or not re.fullmatch(
        r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value
    ):
        raise ValueError(f"Некорректное время: {value}")

    h, m = map(int, value.split(":"))
    return h * 60 + m


def to_time(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


# Проверка пересечения интервалов
def overlap(a, b):
    return a[0] < b[1] and b[0] < a[1]


# Проверка доступности машины
def is_free(busy, machine, start, end):
    return all(
        not overlap((start, end), interval)
        for interval in busy[machine]
    )


# Возможные моменты начала стирки
def candidates(problem, request):
    times = range(
        problem.opens,
        problem.closes - WASH - DRY + 1,
        STEP,
    )

    return sorted(
        (
            t for t in times
            if request.earliest <= t <= request.latest
        ),
        key=lambda t: (abs(t - request.preferred), t),
    )


# Чтение и проверка исходных данных
def parse(data):
    if not isinstance(data, dict):
        raise ValueError("Ожидается объект JSON")

    fields = (
        "date", "washers", "dryers",
        "closures", "fixed", "requests",
    )

    for key in fields:
        if key not in data:
            raise ValueError(f"Отсутствует поле {key}")

    # Определение рабочего времени по дате
    try:
        day = date.fromisoformat(data["date"])

        if day.isoformat() != data["date"]:
            raise ValueError

    except (ValueError, TypeError):
        raise ValueError(
            "Дата должна иметь формат YYYY-MM-DD"
        ) from None

    opens, closes = (
        (540, 1020) if day.weekday() >= 5
        else (450, 1290)
    )

    for key in fields[1:]:
        if not isinstance(data[key], list):
            raise ValueError(f"{key}: ожидается список")

    # Проверка оборудования
    washers = data["washers"]
    dryers = data["dryers"]

    for machines in (washers, dryers):
        if not 1 <= len(machines) <= 20 or not all(
            isinstance(m, str) and m.strip()
            for m in machines
        ):
            raise ValueError(
                "Требуется от 1 до 20 машин каждого типа"
            )

    machines = washers + dryers

    if len(set(machines)) != len(machines):
        raise ValueError("Идентификаторы машин повторяются")

    if len(data["requests"]) > 100:
        raise ValueError("Допускается не более 100 заявок")

    busy = {m: [] for m in machines}
    ids = set()
    requests = []

    for key in ("closures", "fixed", "requests"):
        for index, row in enumerate(data[key]):
            try:
                if not isinstance(row, dict):
                    raise ValueError("Ожидается объект")

                # Периоды недоступности
                if key == "closures":
                    machine = row["machine"]
                    start = to_minutes(row["start"])
                    end = to_minutes(row["end"])

                    if machine not in busy or start >= end:
                        raise ValueError(
                            "Неизвестная машина или неверный интервал"
                        )

                    busy[machine].append((start, end))
                    continue

                # Проверка идентификатора заявки
                rid = row["id"]

                if (
                    not isinstance(rid, str)
                    or not rid.strip()
                    or rid in ids
                ):
                    raise ValueError(
                        "Пустой или повторяющийся идентификатор заявки"
                    )

                ids.add(rid)

                # Подтверждённые бронирования
                if key == "fixed":
                    t = to_minutes(row["start"])
                    w = row["washer"]
                    d = row["dryer"]

                    if w not in washers or d not in dryers:
                        raise ValueError(
                            "Неизвестная машина нужного типа"
                        )

                    if t < opens or t + WASH + DRY > closes:
                        raise ValueError(
                            "Бронирование вне рабочего дня"
                        )

                    if (
                        not is_free(busy, w, t, t + WASH)
                        or not is_free(
                            busy, d, t + WASH, t + WASH + DRY
                        )
                    ):
                        raise ValueError("Конфликт бронирования")

                    busy[w].append((t, t + WASH))
                    busy[d].append(
                        (t + WASH, t + WASH + DRY)
                    )

                # Новые заявки
                else:
                    a = to_minutes(row["earliest"])
                    p = to_minutes(row["preferred"])
                    b = to_minutes(row["latest"])

                    if not opens <= a <= p <= b <= closes:
                        raise ValueError(
                            "Нарушен порядок или границы времени заявки"
                        )

                    requests.append(Request(rid, a, p, b))

            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(
                    f"{key}[{index}]: {exc}"
                ) from None

    return Problem(
        data["date"],
        opens,
        closes,
        tuple(washers),
        tuple(dryers),
        requests,
        busy,
    )