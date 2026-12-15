from pathlib import Path
import matplotlib.pyplot as plt

OUTPUT = Path(__file__).resolve().parents[2] / "docs" / "diagrams"
OUTPUT.mkdir(parents=True, exist_ok=True)

fig, ax = plt.subplots(figsize=(10, 4))

ax.barh(3, 80, left=0, color="steelblue")
ax.barh(2, 40, left=80, color="steelblue")

ax.barh(1, 80, left=0, color="seagreen")
ax.barh(0, 40, left=80, color="seagreen")

ax.barh(1, 80, left=80, color="steelblue")
ax.barh(0, 40, left=160, color="steelblue")

ax.set_yticks([3, 2, 1, 0])
ax.set_yticklabels([
    "Greedy — W1",
    "Greedy — D1",
    "Greedy + SA — W1",
    "Greedy + SA — D1"
])

ax.set_xticks(
    [0, 40, 80, 120, 160, 200],
    ["18:00", "18:40", "19:20",
     "20:00", "20:40", "21:20"]
)

ax.set_xlabel("Время")
ax.set_title("Сравнение загрузки оборудования")

ax.legend(
    handles=[
        plt.Rectangle((0, 0), 1, 1, color="steelblue"),
        plt.Rectangle((0, 0), 1, 1, color="seagreen")
    ],
    labels=["Заявка A", "Заявка B"]
)

ax.grid(axis="x", alpha=0.3)
ax.set_axisbelow(True)
plt.tight_layout()
plt.savefig(OUTPUT / "05-schedule-comparison.png", dpi=150)
plt.show()
iterations = ["0", "1", "10", "300"]
values = [1681, 80, 80, 80]

plt.figure(figsize=(7, 4))

plt.plot(iterations, values, marker="o")

for x, y in zip(iterations, values):
    plt.annotate(
        str(y),
        (x, y),
        xytext=(0, 8),
        textcoords="offset points",
        ha="center"
    )

plt.xlabel("Число итераций")
plt.ylabel("Целевая функция F")
plt.title("Влияние числа итераций на результат")
plt.ylim(0, 1900)
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(OUTPUT / "06-sensitivity.png", dpi=150)
plt.show()