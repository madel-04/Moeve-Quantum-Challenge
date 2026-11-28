"""Genera etapa1_qaoa_sin_optimo.ipynb: la QAOA de la etapa 1 con un coste que NO usa el óptimo.

Ejecutar: py make_notebook_sin_optimo.py
"""

import json
from pathlib import Path

cells = []


def md(s):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n").splitlines(True)})


def code(s):
    cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                  "source": s.strip("\n").splitlines(True)})


md(r"""
# Etapa 1 · QAOA con un coste que no usa el óptimo

En `etapa1_modo_cuantico.ipynb` el coste de cada modo era *"pérdida frente al mejor modo, en unidades de 2.000 kEUR,
recortada a 3"*. Restar el valor del mejor modo no cambia nada en QAOA (es una fase global), pero **el recorte en 3
depende de conocer el óptimo**: una pequeña fuga de información.

Aquí el coste se define **solo con datos a priori**:

| | Versión anterior | **Esta versión** |
|---|---|---|
| Modo factible | $\min\big((\text{margen}^\* - \text{margen})/2000,\; 3\big)$ | $-\,\text{margen}/2000$ |
| Modo infactible | $3$ | $0$ (lo mismo que no producir nada) |
| ¿Usa el óptimo? | sí (en el recorte) | **no** |

El 2.000 es una escala fija en kEUR elegida de antemano: el ángulo $\gamma$ de QAOA la absorbe. **El óptimo solo se usa
para evaluar** (P(óptimo), comprobación final), nunca dentro del algoritmo.

Todo lo demás es igual que en la versión anterior: los mismos 512 modos y su severidad óptima (`results/etapa1_modos_512.csv`),
CVaR al 1 %, los mismos arranques del optimizador, la síntesis de p = 1 y 2, el entrenamiento COBYLA de p = 2 y la muestra final.
Al final, una tabla compara las dos versiones.
""")

code(r"""
import keyring
from keyrings.alt.file import PlaintextKeyring
keyring.set_keyring(PlaintextKeyring())

import json, math, time
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.optimize import minimize
from formula import Formula, R

F = Formula("intermediate"); INST = F.inst
OUT = Path("results")
VALS = {v["name"]: v["values"] for v in R.decision_variables(INST)}
MODES = pd.read_csv(OUT / "etapa1_modos_512.csv", dtype={"bits": str})
NQ, N = 9, 512
FEAS = MODES.feasible.values.astype(bool)
MARG = np.where(FEAS, MODES.margin.values, np.nan)

# --- COSTE NUEVO: solo datos a priori, sin el óptimo ---------------------------
SCALE = 2000.0                                   # kEUR, fijada de antemano
COST = np.where(FEAS, -np.nan_to_num(MARG) / SCALE, 0.0)
ALPHA = 0.01

def mode_plan(bits, z=None):
    lv = [int(bits[0:2], 2), int(bits[2:4], 2), int(bits[4:6], 2), int(bits[6:8], 2), int(bits[8])]
    return R.Plan(crude_kt={"A": VALS["crude_A"][lv[0]], "C": VALS["crude_C"][lv[1]]},
                  alpha={"A": R.alpha_from_temperature(INST, VALS["cut_temp_A"][lv[2]]),
                         "C": R.alpha_from_temperature(INST, VALS["cut_temp_C"][lv[3]])},
                  cdu={"C": VALS["cdu_C"][lv[4]]}, hds_severity=z)

# El óptimo SOLO para evaluar
OPT_N = int(np.nanargmax(MARG)); OPT = MODES.iloc[OPT_N]
print(f"Coste: rango [{COST.min():.3f}, {COST.max():.3f}] · valores distintos {len(np.unique(COST.round(9)))}")
print(f"(Solo para evaluar) óptimo: modo {OPT.bits} · {OPT.margin:,.2f} kEUR")
""")

md(r"""
## 1 · Simulación ideal (con recuento de iteraciones)
Misma convención que en Classiq: $e^{-i\gamma\,\text{coste}}$ y $RX(\beta)$ en cada qubit. Como la escala del coste ha cambiado
(ahora va de −11 a 0 en lugar de 0 a 3), la rejilla inicial de $\gamma$ se adapta a valores más pequeños.
""")

code(r"""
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
    o = np.argsort(cost); p, c = prob[o], cost[o]; cum = np.cumsum(p); k = int(np.searchsorted(cum, alpha))
    return float((p[:k] @ c[:k] + (alpha - (cum[k - 1] if k else 0)) * c[k]) / alpha)

ideal, ANG, ITER, prev = [], {}, {}, None
for p in (1, 2, 3, 4):
    f = lambda x: cvar_p(qaoa_probs(x[:p], x[p:]))
    grid_evals = 0
    if prev is None:
        grid = [np.array([g, b]) for g in np.linspace(0.02, 4.0, 60) for b in np.linspace(0.1, 3, 12)]
        grid_evals = len(grid); starts = sorted(grid, key=f)[:5]
    else:
        g0 = np.interp(np.linspace(0, 1, p), np.linspace(0, 1, p - 1), prev[:p - 1]) if p > 2 else np.full(p, prev[0])
        b0 = np.interp(np.linspace(0, 1, p), np.linspace(0, 1, p - 1), prev[p - 1:]) if p > 2 else np.full(p, prev[1])
        rs = np.random.default_rng(p)
        starts = [np.r_[g0, b0]] + [np.r_[g0, b0] + rs.normal(0, 0.1, 2 * p) for _ in range(5)]
    runs = [minimize(f, x0, method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-4, "fatol": 1e-7}) for x0 in starts]
    bi = int(np.argmin([r.fun for r in runs])); best = runs[bi]; prev = best.x; ANG[p] = best.x.tolist()
    ITER[p] = dict(rejilla=grid_evals, iteraciones=[int(r.nit) for r in runs], evaluaciones=grid_evals + sum(int(r.nfev) for r in runs),
                   arranque_elegido=bi)
    pr = qaoa_probs(best.x[:p], best.x[p:])
    ideal.append(dict(p=p, P_optimo=pr[OPT_N], P_factible=pr[FEAS].sum(), veces_azar=pr[OPT_N] * N,
                      iteraciones_NM=sum(ITER[p]["iteraciones"]), evaluaciones=ITER[p]["evaluaciones"]))
IDEAL = pd.DataFrame(ideal); IDEAL.to_csv(OUT / "sin_optimo_qaoa_ideal.csv", index=False)
json.dump(ITER, open(OUT / "sin_optimo_qaoa_ideal_iteraciones.json", "w"), indent=1)
IDEAL
""")

md(r"""
## 2 · QAOA en Classiq
Polinomio de coste exacto (transformada de Möbius). Sin el recorte, el coste tiene más valores distintos y el polinomio
tiene **más términos** que antes: el circuito será más grande. Es el precio de no usar información del óptimo.
""")

code(r"""
from classiq import (CArray, CReal, Constraints, ExecutionSession, Output, Preferences, QArray, QBit, RX, allocate,
                     apply_to_all, create_model, get_transpiled_circuit_metrics, hadamard_transform, phase, qfunc,
                     show, synthesize)

c = COST.astype(float).copy()
for i in range(NQ):
    for S in range(N):
        if S >> i & 1: c[S] -= c[S ^ (1 << i)]
TERMS = [(float(c[S]), [i for i in range(NQ) if S >> i & 1]) for S in range(N) if abs(c[S]) > 1e-12]
print("Términos del polinomio de coste:", len(TERMS), "(versión anterior: 81)")

def cost_poly(m, terms):
    tot = 0.0
    for coef, idx in terms:
        if not idx: tot = tot + coef; continue
        pr = m[idx[0]]
        for i in idx[1:]: pr = pr * m[i]
        tot = tot + coef * pr
    return tot

# Con 258 términos, una sola expresión anida demasiados paréntesis para el analizador de Classiq.
# Se parte en bloques de 40 términos, cada uno con su fase: e^{-iγ(A+B)} = e^{-iγA} e^{-iγB} (son diagonales).
CHUNKS = [TERMS[i:i + 40] for i in range(0, len(TERMS), 40)]
print("Bloques de fase por capa:", len(CHUNKS))

def build(p):
    @qfunc
    def main(params: CArray[CReal, 2 * p], m: Output[QArray[QBit, NQ]]):
        allocate(m); hadamard_transform(m)
        for layer in range(p):
            for ch in CHUNKS:
                phase(-cost_poly(m, ch), params[layer])
            apply_to_all(lambda q: RX(params[p + layer], q), m)
    return main

def counts_of(res):
    out = {}
    for s in res.parsed_counts:
        n = sum(int(b) << j for j, b in enumerate(s.state["m"]))
        out[n] = out.get(n, 0) + int(s.shots)
    return out

QP, SYN = {}, {}
for p in (1, 2):
    t0 = time.time()
    QP[p] = synthesize(create_model(build(p), constraints=Constraints(max_width=28),
                                    preferences=Preferences(timeout_seconds=1800)))
    mt = get_transpiled_circuit_metrics(QP[p])
    SYN[p] = dict(p=p, qubits=mt.width, profundidad=mt.depth, CX=mt.count_ops.get("cx", 0), sintesis_s=round(time.time() - t0, 1))
    QP[p].save_results(str(OUT / f"sin_optimo_qaoa_p{p}.qprog"))
pd.DataFrame(SYN).T
""")

code(r"""
VAL = []
for p in (1, 2):
    es = ExecutionSession(QP[p], num_shots=2000)
    cnt = counts_of(es.sample({"params": [float(t) for t in ANG[p]]})); es.close()
    tot = sum(cnt.values())
    VAL.append(dict(p=p, P_optimo_medido=cnt.get(OPT_N, 0) / tot, P_optimo_ideal=IDEAL.P_optimo[p - 1],
                    P_factible_medido=sum(k for n, k in cnt.items() if FEAS[n]) / tot, P_factible_ideal=IDEAL.P_factible[p - 1]))
pd.DataFrame(VAL)
""")

code(r"""
SHOTS, MAXIT, FINAL = 1000, 15, 2000
hist = []
es = ExecutionSession(QP[2], num_shots=SHOTS)

def cvar_counts(cnt, alpha=ALPHA):
    items = sorted((COST[n], k) for n, k in cnt.items()); tot = sum(k for _, k in items)
    keep, acc, s = alpha * tot, 0.0, 0.0
    for cc, k in items:
        take = min(k, keep - acc)
        if take <= 0: break
        s += cc * take; acc += take
    return s / acc

def objective(x):
    cnt = counts_of(es.sample({"params": [float(t) for t in x]}))
    v = cvar_counts(cnt); hist.append(dict(cvar=v, P_optimo=cnt.get(OPT_N, 0) / SHOTS)); return v

t0 = time.time()
try:
    r = minimize(objective, np.array(ANG[2]), method="COBYLA", options={"maxiter": MAXIT, "rhobeg": 0.05})
finally:
    es.close()
es = ExecutionSession(QP[2], num_shots=FINAL)
final = counts_of(es.sample({"params": [float(t) for t in r.x]})); es.close()
p_opt = final.get(OPT_N, 0) / FINAL
best_n = max((n for n in final if FEAS[n]), key=lambda n: MARG[n])

zb = MODES.z[best_n]
plan_f, chk = R.complete_plan(INST, mode_plan(MODES.bits[best_n], None if pd.isna(zb) else float(zb)))
TRAIN = dict(iteraciones_COBYLA=len(hist), shots_entrenamiento=len(hist) * SHOTS, P_optimo_final=p_opt,
             P_factible_final=sum(k for n, k in final.items() if FEAS[n]) / FINAL,
             shots_90_tras_entrenar=math.ceil(math.log(0.1) / math.log(1 - p_opt)) if p_opt > 0 else math.inf,
             mejor_modo_muestra=MODES.bits[best_n], es_el_optimo=bool(best_n == OPT_N),
             margen_verificado=chk.margin, factible=chk.feasible, minutos=round((time.time() - t0) / 60, 1))
TRAIN["consultas_90_total"] = TRAIN["shots_entrenamiento"] + TRAIN["shots_90_tras_entrenar"]
json.dump(dict(train=TRAIN, val=VAL, syn=SYN, hist=hist, iter_ideal=ITER), open(OUT / "sin_optimo_qaoa_classiq.json", "w"),
          indent=1, default=str)
print(json.dumps(TRAIN, indent=1, default=str)); print("refinery.evaluate:", chk)
""")

code(r"""
show(QP[2])
""")

md(r"""
## 3 · Comparación con la versión anterior (coste recortado con el óptimo)
""")

code(r"""
old_ideal = pd.read_csv(OUT / "etapa1_qaoa_ideal.csv")
old = json.load(open(OUT / "etapa1_qaoa_classiq.json", encoding="utf-8"))
def g(d, k): return d.get(k, d.get(str(k)))
rows = [
    ("¿Usa el óptimo en el coste?", "sí (recorte)", "no"),
    ("Términos del polinomio", 81, len(TERMS)),
    ("CX, p = 1", g(old["syn"], 1)["CX"], SYN[1]["CX"]),
    ("CX, p = 2", g(old["syn"], 2)["CX"], SYN[2]["CX"]),
    ("Profundidad, p = 2", g(old["syn"], 2)["profundidad"], SYN[2]["profundidad"]),
]
for p in (1, 2, 3, 4):
    rows.append((f"P(óptimo) ideal, p = {p}", f"{old_ideal.P_optimo[p-1]:.2%}", f"{IDEAL.P_optimo[p-1]:.2%}"))
for p in (1, 2):
    rows.append((f"P(óptimo) medido en Classiq, p = {p}", f"{old['val'][p-1]['P_optimo_medido']:.2%}", f"{VAL[p-1]['P_optimo_medido']:.2%}"))
rows += [
    ("Iteraciones COBYLA (entrenamiento real)", old["train"]["evaluaciones"], TRAIN["iteraciones_COBYLA"]),
    ("P(óptimo) tras entrenar", f"{old['train']['P_optimo_final']:.2%}", f"{TRAIN['P_optimo_final']:.2%}"),
    ("P(factible) tras entrenar", f"{old['train']['P_factible_final']:.1%}", f"{TRAIN['P_factible_final']:.1%}"),
    ("Consultas al óptimo (90 %)", old["train"]["consultas_90_total"], TRAIN["consultas_90_total"]),
    ("¿Encuentra el óptimo?", old["train"]["es_el_optimo"], TRAIN["es_el_optimo"]),
]
CMP = pd.DataFrame(rows, columns=["", "Coste anterior (usa el óptimo)", "Coste nuevo (a priori)"])
CMP.to_csv(OUT / "comparacion_costes.csv", index=False)
CMP
""")

md(r"""
## 4 · Cómo entra el azufre en la etapa 1

Los qubits no "ven" el azufre directamente: codifican crudos, temperaturas y CDU. El azufre entra **a través del estado del tanque**:

1. **Etapa 1 → azufre total del tanque.** $S = \sum_{\text{crudos}} F\,\big(\text{fracción del núcleo}\cdot s_{\text{núcleo}} + \tfrac12 W_{KA}\, s_{KA} + \alpha\, W_{AR}\, s_{AR}\big)$.
   Más crudo C (muy sulfuroso) y una temperatura de corte más alta ($\alpha$ mayor: sube la franja pesada, con mucho azufre)
   **aumentan $S$**.
2. **Severidad del HDS (clásica, por modo).** Con $s_{in} = S/M$, la carga $M/90$ y $z$, la ecuación del HDS da el azufre de salida.
   Para cada modo se busca la $z$ que da más margen: más severidad quita más azufre pero cuesta más, y la cinética tiene su
   mejor punto cerca de $z\approx 0{,}64$.
3. **Fórmula $W$ (las especificaciones).** Con el azufre ya tratado: el Premium admite tanque hasta que la mezcla con los
   50 kt importados (0,01 %) llega a 0,07 %; el Standard solo existe si el tanque está en ≤ 0,25 %. **El azufre no hace el plan
   infactible: hace que valga menos** (menos Premium, o se pierde todo el Standard y va al hidrocraqueador a 500 €/t).
   Lo único que vuelve infactible un modo son las capacidades (CDU-1, HDS).
4. **En el circuito.** El coste de cada modo ya lleva todo esto dentro. En la versión con registros (`nivel2c_funcion_tanque.ipynb`),
   $S$ se calcula dentro del circuito como suma por crudo.

Números del plan óptimo:
""")

code(r"""
bits = OPT.bits; plan = mode_plan(bits, float(OPT.z))
M, S, C, crude_part, cdu_ok = F.pool_state(plan)
s_in = S / M; s_out, eta = R.hds_outlet(s_in, M / F.HDS_CAP, plan.hds_severity)
rows = []
for X in ("A", "C"):
    d = INST["crudes"][X]; y, q = d["yields"], d["qualities"]; Fk = plan.crude_kt[X]; a = plan.alpha[X]
    parts = [("núcleo ADO", y["ado_core"], q["ado_core"]["sulphur_pct"]), ("½ franja K/A", 0.5 * y["w_ka"], q["ka_swing"]["sulphur_pct"]),
             ("α · franja A/R", a * y["w_ar"], q["ar_swing"]["sulphur_pct"])]
    for name, frac, sp in parts:
        rows.append(dict(crudo=X, parte=name, masa_kt=Fk * frac, azufre_pct=sp, azufre_total=Fk * frac * sp))
AZ = pd.DataFrame(rows)
print(f"Tanque antes del HDS: M = {M:.2f} kt · S = {S:.2f} kt·% → s_in = {s_in:.3f} %")
print(f"HDS a z = {plan.hds_severity:.3f}, carga {M / F.HDS_CAP:.0%}: s_out = {s_out:.4f} % · rendimiento {eta:.3f}")
print(f"Límites: Standard 0,25 % · Premium 0,07 % (con 50 kt importados al 0,01 %)")
AZ.round(3)
""")

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                   "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
Path(__file__).with_name("etapa1_qaoa_sin_optimo.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
print("ok")
