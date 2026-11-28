"""Repite la simulación ideal de QAOA de la etapa 1 (sección 4 del cuaderno) guardando las iteraciones exactas.

Mismo coste, mismos arranques y mismas opciones que etapa1_modo_cuantico.ipynb. Para cada número de capas p
registra: evaluaciones de la rejilla inicial, iteraciones y evaluaciones de Nelder-Mead en cada arranque,
y cuál se eligió. Resultado: results/etapa1_qaoa_ideal_iteraciones.json (+ comprobación de que los
P(óptimo) coinciden con los del cuaderno).

Ejecutar desde Enfoque_Formula:  py iteraciones_qaoa_ideal.py   (sin Classiq, unos segundos)
"""

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

OUT = Path(__file__).resolve().parent / "results"
MODES = pd.read_csv(OUT / "etapa1_modos_512.csv", dtype={"bits": str})
NQ, N = 9, 2 ** 9
FEAS = MODES.feasible.values.astype(bool)
MARG = np.where(FEAS, MODES.margin.values, np.nan)
OPT_N = int(np.nanargmax(MARG))
COST = np.where(FEAS, np.minimum((MARG[OPT_N] - np.nan_to_num(MARG)) / 2000.0, 3.0), 3.0)
ALPHA = 0.01


def qaoa_probs(g, b, cost=COST, n=NQ):
    psi = np.full(2 ** n, 2 ** (-n / 2), complex)
    for gg, bb in zip(g, b):
        psi = psi * np.exp(-1j * gg * cost)
        c, s = math.cos(bb / 2), -1j * math.sin(bb / 2)
        for j in range(n):
            v = psi.reshape(2 ** (n - j - 1), 2, 2 ** j)
            a0, a1 = v[:, 0, :].copy(), v[:, 1, :].copy()
            v[:, 0, :], v[:, 1, :] = c * a0 + s * a1, s * a0 + c * a1
    return np.abs(psi) ** 2


def cvar_p(prob, alpha=ALPHA, cost=COST):
    o = np.argsort(cost)
    p, c = prob[o], cost[o]
    cum = np.cumsum(p)
    k = int(np.searchsorted(cum, alpha))
    return float((p[:k] @ c[:k] + (alpha - (cum[k - 1] if k else 0)) * c[k]) / alpha)


report, prev = {}, None
for p in (1, 2, 3, 4):
    f = lambda x: cvar_p(qaoa_probs(x[:p], x[p:]))
    grid_evals = 0
    if prev is None:
        grid = [np.array([g, b]) for g in np.linspace(0.1, 12, 40) for b in np.linspace(0.1, 3, 12)]
        grid_evals = len(grid)
        starts = sorted(grid, key=f)[:5]
    else:
        g0 = np.interp(np.linspace(0, 1, p), np.linspace(0, 1, p - 1), prev[:p - 1]) if p > 2 else np.full(p, prev[0])
        b0 = np.interp(np.linspace(0, 1, p), np.linspace(0, 1, p - 1), prev[p - 1:]) if p > 2 else np.full(p, prev[1])
        rs = np.random.default_rng(p)
        starts = [np.r_[g0, b0]] + [np.r_[g0, b0] + rs.normal(0, 0.3, 2 * p) for _ in range(5)]
    runs = [minimize(f, x0, method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-4, "fatol": 1e-7})
            for x0 in starts]
    best_i = int(np.argmin([r.fun for r in runs]))
    best = runs[best_i]
    prev = best.x
    pr = qaoa_probs(best.x[:p], best.x[p:])
    report[p] = {
        "evaluaciones_rejilla": grid_evals,
        "arranques": len(starts),
        "nelder_mead": [{"arranque": i, "iteraciones": int(r.nit), "evaluaciones": int(r.nfev),
                         "convergio": bool(r.success), "cvar": float(r.fun)} for i, r in enumerate(runs)],
        "arranque_elegido": best_i,
        "iteraciones_total": int(sum(r.nit for r in runs)),
        "evaluaciones_total": grid_evals + int(sum(r.nfev for r in runs)),
        "P_optimo": float(pr[OPT_N]), "P_factible": float(pr[FEAS].sum()),
        "angulos": [float(t) for t in best.x],
    }
    print(f"p={p}: rejilla {grid_evals} · Nelder-Mead iteraciones por arranque "
          f"{[int(r.nit) for r in runs]} (total {report[p]['iteraciones_total']}) · evaluaciones totales "
          f"{report[p]['evaluaciones_total']} · elegido arranque {best_i} · P(óptimo) {pr[OPT_N]:.6f}")

ref = pd.read_csv(OUT / "etapa1_qaoa_ideal.csv")
same = all(abs(report[p]["P_optimo"] - ref.P_optimo[p - 1]) < 1e-9 for p in (1, 2, 3, 4))
report["coincide_con_el_cuaderno"] = same
(OUT / "etapa1_qaoa_ideal_iteraciones.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
print("P(óptimo) idénticos a los del cuaderno:", same)
