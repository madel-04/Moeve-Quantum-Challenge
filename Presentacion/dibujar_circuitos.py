"""Dibuja los esquemas de los circuitos para la presentación (figuras/*.png).

Son esquemas fieles a la estructura de los circuitos sintetizados en Classiq (Level_2/results/circuitos/):
cables = qubits, cajas = bloques del circuito. Los circuitos reales se abren en la web de Classiq.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = Path(__file__).resolve().parent / "figuras"
OUT.mkdir(exist_ok=True)
NAVY, AMBER, TEAL, CORAL, GRAY, INK = "#12263A", "#E8A317", "#1A9E8F", "#D9643A", "#8A949C", "#1E2A33"


def box(ax, x, y, w, h, color, text, fs=13, tc="white"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=color, ec="none", zorder=3))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", color=tc, fontsize=fs, zorder=4, fontweight="bold")


def wires(ax, n, x0, x1, labels):
    for i in range(n):
        y = n - 1 - i
        ax.plot([x0, x1], [y, y], color=GRAY, lw=1.4, zorder=1)
        ax.text(x0 - 0.15, y, labels[i], ha="right", va="center", fontsize=11, color=INK)


def measure(ax, x, n):
    for i in range(n):
        y = n - 1 - i
        ax.add_patch(FancyBboxPatch((x, y - 0.28), 0.5, 0.56, boxstyle="round,pad=0.01,rounding_size=0.06", fc="white", ec=INK, lw=1.2, zorder=3))
        ax.plot([x + 0.1, x + 0.4], [y - 0.1, y + 0.15], color=INK, lw=1.2, zorder=4)


def bracket(ax, x0, x1, ytop, text):
    ax.plot([x0, x0, x1, x1], [ytop - 0.15, ytop, ytop, ytop - 0.15], color=INK, lw=1.2)
    ax.text((x0 + x1) / 2, ytop + 0.25, text, ha="center", va="bottom", fontsize=13, color=INK, fontweight="bold")


def finish(fig, ax, name, xmax, n):
    ax.set_xlim(-1.4, xmax)
    ax.set_ylim(-0.9, n + 0.6)
    ax.axis("off")
    fig.savefig(OUT / name, dpi=220, bbox_inches="tight", transparent=True)
    plt.close(fig)


# ---- Grover (parte A): 15 qubits del plan, oráculo + difusor repetidos k veces
n = 6
labels = ["q0", "q1", "q2", "⋮", "q13", "q14"]
fig, ax = plt.subplots(figsize=(9, 4))
wires(ax, n, 0, 10.2, labels)
for i in range(n):
    if labels[i] != "⋮":
        box(ax, 0.4, n - 1 - i - 0.3, 0.6, 0.6, GRAY, "H", 12)
box(ax, 1.7, -0.45, 3.1, n - 0.1, CORAL, "Oráculo\n\nmarca los planes\nfactibles y mejores\nque el umbral", 11)
box(ax, 5.25, -0.45, 2.6, n - 0.1, NAVY, "Difusor\n\namplifica\nlos marcados", 11)
bracket(ax, 1.65, 7.95, n - 0.1, "× k iteraciones (≈ √N)")
measure(ax, 8.6, n)
finish(fig, ax, "circuito_grover.png", 9.5, n)

# ---- QAOA (parte B): 9 qubits del modo, fase de coste + mezclador RX, p capas
n = 6
labels = ["crudo A", "crudo C", "temp. A", "temp. C", "⋮", "CDU de C"]
fig, ax = plt.subplots(figsize=(9, 4))
wires(ax, n, 0, 10.2, labels)
for i in range(n):
    if labels[i] != "⋮":
        box(ax, 0.4, n - 1 - i - 0.3, 0.6, 0.6, GRAY, "H", 12)
box(ax, 1.8, -0.45, 2.8, n - 0.1, AMBER, "Fase de coste\n\ne^(−iγ·coste)\nmargen calculado\ncon la fórmula", 12, INK)
for i in range(n):
    if labels[i] != "⋮":
        box(ax, 5.3, n - 1 - i - 0.3, 1.5, 0.6, TEAL, "RX(β)", 11)
bracket(ax, 1.65, 7.0, n - 0.1, "× p capas")
measure(ax, 8.6, n)
finish(fig, ax, "circuito_qaoa.png", 9.5, n)

# ---- Registros del tanque (parte B y Level 3): sumas por crudo dentro del circuito
n = 5
labels = ["crudo A", "temp. A", "crudo C", "temp. C", "registro M"]
fig, ax = plt.subplots(figsize=(9, 3.4))
wires(ax, n, 0, 8.6, labels)
for i in range(4):
    box(ax, 0.4, n - 1 - i - 0.3, 0.6, 0.6, GRAY, "H", 12)
box(ax, 1.8, 2.55, 2.4, 1.9, TEAL, "aporta el\ncrudo A", 12)
box(ax, 4.6, 0.55, 2.4, 1.9, TEAL, "aporta el\ncrudo C", 12)
ax.plot([3.0, 3.0], [0, 2.55], color=TEAL, lw=2.5, zorder=2)
ax.plot([5.8, 5.8], [0, 0.55], color=TEAL, lw=2.5, zorder=2)
ax.scatter([3.0, 5.8], [0, 0], s=90, color=TEAL, zorder=3)
ax.text(8.75, 0, "M = Σ crudos", fontsize=12, color=INK, fontweight="bold", va="center")
finish(fig, ax, "circuito_registros.png", 10.6, n)
print("figuras guardadas en", OUT)
