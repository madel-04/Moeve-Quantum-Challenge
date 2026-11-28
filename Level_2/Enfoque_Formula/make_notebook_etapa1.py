"""Genera etapa1_modo_cuantico.ipynb (primera etapa del enfoque de la fórmula). Ejecutar: py make_notebook_etapa1.py"""

import json
from pathlib import Path

cells = []


def md(s):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n").splitlines(True)})


def code(s):
    cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                  "source": s.strip("\n").splitlines(True)})


md(r"""
# Enfoque de la fórmula · Etapa 1: elegir el modo de operación con un ordenador cuántico

La etapa 2 (HDS + reparto + importación) ya es una fórmula exacta, $W(M,S,C,z)$ (ver `nivel2c_funcion_tanque.ipynb`).
Queda la etapa 1: **qué crudos comprar, a qué temperaturas cortarlos, en qué CDU va el crudo C y con qué severidad
se opera el HDS**.

**Reparto de variables** (cada una donde corresponde a su naturaleza):

| Variable | Naturaleza | Dónde va |
|---|---|---|
| Reparto del tanque e importación | continua y lineal | fórmula $W$ (etapa 2) |
| **Severidad del HDS** $z$ | continua, óptimo suave en 1 dimensión | **optimización clásica por modo** (≈ 25 evaluaciones de la fórmula) |
| Crudo A, crudo C, temperaturas, CDU del crudo C | discretas y combinatorias | **9 qubits** (512 modos) |

Plan del cuaderno:
1. La tabla de los 512 modos (cada uno con su severidad óptima).
2. ¿Por qué así? Qubits frente a pérdida para distintas codificaciones, y el óptimo continuo.
3. Líneas base clásicas en el mismo espacio (enumeración, búsqueda aleatoria, simulated annealing).
4. QAOA de 9 qubits: simulación ideal (calidad frente a capas).
5. QAOA en Classiq: síntesis, validación frente a la simulación, entrenamiento y plan final comprobado con `refinery`.
6. Resultados, errores separados y conclusiones.
""")

code(r"""
import keyring
from keyrings.alt.file import PlaintextKeyring
keyring.set_keyring(PlaintextKeyring())          # credenciales de Classiq en archivo (CredWrite 1783 en Windows)

import json, math, random, time
from itertools import product
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.optimize import minimize, minimize_scalar, differential_evolution

from formula import Formula, R
F = Formula("intermediate"); INST = F.inst
OUT = Path("results"); OUT.mkdir(exist_ok=True)
plt.rcParams.update({"figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False})
VALS = {v["name"]: v["values"] for v in R.decision_variables(INST)}
print({k: VALS[k] for k in ("crude_A", "crude_C", "cut_temp_A", "cdu_C", "hds_severity")})
""")

md(r"""
## 1 · Los 512 modos y su severidad óptima

Modo = (crudo A, crudo C, temperatura A, temperatura C, CDU del crudo C): 2+2+2+2+1 = **9 bits**.
Para cada modo se elige clásicamente la mejor severidad: *bypass* o $z\in[0,1]$ continuo (búsqueda en 1 dimensión).

Convención de bits: el **qubit $j$** es el carácter $j$ del bitstring del modo (crudo A, crudo C, temp. A, temp. C, CDU;
cada variable con el bit más significativo primero).
""")

code(r"""
NQ = 9

def mode_bits(n):            # qubit j -> carácter j
    return "".join(str((n >> j) & 1) for j in range(NQ))

def mode_plan(bits, z=None):
    lv = [int(bits[0:2], 2), int(bits[2:4], 2), int(bits[4:6], 2), int(bits[6:8], 2), int(bits[8])]
    return R.Plan(crude_kt={"A": VALS["crude_A"][lv[0]], "C": VALS["crude_C"][lv[1]]},
                  alpha={"A": R.alpha_from_temperature(INST, VALS["cut_temp_A"][lv[2]]),
                         "C": R.alpha_from_temperature(INST, VALS["cut_temp_C"][lv[3]])},
                  cdu={"C": VALS["cdu_C"][lv[4]]}, hds_severity=z)

def best_severity(bits):
    # Severidad óptima del modo: bypass o z continuo. Devuelve (margen, factible, z, evaluaciones)
    cands, ev = [], 0
    m0, ok0 = F.margin(mode_plan(bits, None)); ev += 1
    if ok0: cands.append((m0, None))
    def neg(z):
        nonlocal ev; ev += 1
        m, ok = F.margin(mode_plan(bits, float(z)))
        return -m if ok else 1e9
    r = minimize_scalar(neg, bounds=(0, 1), method="bounded", options={"xatol": 1e-6})
    if r.fun < 1e8: cands.append((-r.fun, float(r.x)))
    if not cands: return -np.inf, False, None, ev
    m, z = max(cands, key=lambda t: t[0])
    return m, True, z, ev

t0 = time.time()
rows = []
for n in range(2 ** NQ):
    b = mode_bits(n)
    m, ok, z, ev = best_severity(b)
    rows.append(dict(n=n, bits=b, margin=m, feasible=ok, z=z, evals=ev))
MODES = pd.DataFrame(rows)
MODES.to_csv(OUT / "etapa1_modos_512.csv", index=False)
FEAS = MODES.feasible.values; MARG = np.where(FEAS, MODES.margin.values, np.nan)
OPT_N = int(np.nanargmax(MARG)); OPT = MODES.iloc[OPT_N]
print(f"512 modos en {time.time() - t0:.1f} s · {int(MODES.evals.sum()):,} evaluaciones de la fórmula · factibles {FEAS.sum()}")
print(f"Óptimo: modo {OPT.bits} · severidad z = {OPT.z:.4f} · {OPT.margin:,.2f} kEUR")

# Comprobación con el evaluador oficial: el plan completo (LP del reparto) con esa severidad
plan_opt, chk = R.complete_plan(INST, mode_plan(OPT.bits, OPT.z))
print("refinery.complete_plan + evaluate:", chk, "| diferencia con la fórmula:", f"{abs(chk.margin - OPT.margin):.1e} kEUR")
print(plan_opt)
""")

md(r"""
## 2 · ¿Por qué este reparto? Qubits frente a pérdida

Con la fórmula, cada evaluación cuesta microsegundos, así que comparamos codificaciones enteras. La pérdida se mide
frente al **óptimo continuo** (todo libre), que también calculamos con la fórmula + un optimizador global.
""")

code(r"""
# Óptimo continuo: crudos, alfas y severidad continuos; CDU y bypass por enumeración (optimizador global + refinado)
def neg_cont(x, cdu, hds):
    plan = R.Plan(crude_kt={"A": x[0], "C": x[1]}, alpha={"A": x[2], "C": x[3]}, cdu={"C": cdu},
                  hds_severity=(float(x[4]) if hds else None))
    m, ok = F.margin(plan)
    return -m if ok else 1e6
best_c = (-np.inf, None)
for cdu, hds in product(["CDU-1", "CDU-2"], [False, True]):
    bnds = [(0, 180), (0, 260), (0, 1), (0, 1)] + ([(0, 1)] if hds else [])
    r = differential_evolution(neg_cont, bnds, args=(cdu, hds), seed=0, popsize=25, maxiter=300, tol=1e-10, polish=True)
    if -r.fun > best_c[0]: best_c = (-r.fun, dict(x=np.round(r.x, 4).tolist(), cdu=cdu, hds=hds))
CONT = best_c[0]
print(f"Óptimo continuo con la fórmula: {CONT:,.2f} kEUR · {best_c[1]}")
""")

code(r"""
def encoding_best(nA, nC, nT, nz, z_classical=False):
    A = VALS["crude_A"] if nA == 2 else np.linspace(0, 180, 2 ** nA)
    C = VALS["crude_C"] if nC == 2 else np.linspace(0, 240, 2 ** nC)
    T = VALS["cut_temp_A"] if nT == 2 else np.linspace(345, 375, 2 ** nT)
    Z = VALS["hds_severity"] if nz == 2 else [None] + list(np.linspace(0, 1, 2 ** nz - 1))
    best = -np.inf
    for a, c, ta, tc, cdu in product(A, C, T, T, ["CDU-1", "CDU-2"]):
        base = R.Plan(crude_kt={"A": a, "C": c}, alpha={"A": (ta - 345) / 30, "C": (tc - 345) / 30}, cdu={"C": cdu})
        if z_classical:
            def neg(z):
                m, ok = F.margin(R.Plan(base.crude_kt, base.alpha, base.cdu, hds_severity=float(z)))
                return -m if ok else 1e9
            r = minimize_scalar(neg, bounds=(0, 1), method="bounded", options={"xatol": 1e-6})
            m0, ok0 = F.margin(base)
            cand = [-r.fun if r.fun < 1e8 else -np.inf, m0 if ok0 else -np.inf]
        else:
            cand = []
            for z in Z:
                m, ok = F.margin(R.Plan(base.crude_kt, base.alpha, base.cdu, hds_severity=z))
                cand.append(m if ok else -np.inf)
        best = max(best, max(cand))
    qubits = nA + nC + 2 * nT + 1 + (0 if z_classical else nz)
    return qubits, best

configs = [("Oficial: 2 bits en todo", (2, 2, 2, 2)), ("Crudo A y C con 3 bits", (3, 3, 2, 2)),
           ("Temperaturas con 3 bits", (2, 2, 3, 2)), ("Severidad con 3 bits", (2, 2, 2, 3)),
           ("Todo con 3 bits", (3, 3, 3, 3)), ("ELEGIDA: 9 qubits + severidad clásica", (2, 2, 2, 2, True))]
enc = []
for name, cfg in configs:
    q, b = encoding_best(*cfg[:4], z_classical=len(cfg) == 5)
    enc.append(dict(codificacion=name, qubits=q, mejor_kEUR=round(b, 2), perdida_pct=round(100 * (CONT - b) / CONT, 2)))
ENC = pd.DataFrame(enc); ENC.to_csv(OUT / "etapa1_codificaciones.csv", index=False)
ENC
""")

code(r"""
fig, ax = plt.subplots(figsize=(8.5, 4.4))
for _, r in ENC.iterrows():
    chosen = r.codificacion.startswith("ELEGIDA")
    ax.scatter(r.qubits, r.perdida_pct, s=140 if chosen else 90, color="#eb6834" if chosen else "#2a78d6",
               edgecolor="white", linewidth=1.5, zorder=3)
    off = {"Oficial: 2 bits en todo": (-10, 6, "right"), "Temperaturas con 3 bits": (10, 2, "left"),
           "Crudo A y C con 3 bits": (10, -10, "left"), "Severidad con 3 bits": (10, -12, "left"),
           "Todo con 3 bits": (10, 4, "left")}.get(r.codificacion, (10, 10, "left"))
    ax.annotate(r.codificacion.replace("ELEGIDA: ", "★ "), (r.qubits, r.perdida_pct), xytext=off[:2],
                textcoords="offset points", fontsize=9, ha=off[2])
ax.set(xlabel="Qubits de la etapa 1", ylabel="Pérdida frente al óptimo continuo (%)",
       title="Severidad del HDS: tratarla como continua ahorra qubits y dinero", xlim=(7, 19), ylim=(0, 11))
ax.grid(alpha=0.3); fig.tight_layout(); fig.savefig(OUT / "fig_etapa1_qubits_perdida.png", dpi=150); plt.show()
""")

md(r"""
**Lectura.** Casi toda la pérdida de la codificación oficial (8,7 %) viene de la **severidad**: la eficacia del HDS es
máxima cerca de $z\approx 0{,}64$–$0{,}7$ y los niveles $\{0;\,0{,}5;\,1\}$ se la saltan. Tratándola como continua
(clásica), la etapa 1 usa **9 qubits** y pierde ~1,6 %: menos qubits **y** mejor plan. Las temperaturas con 3 bits
empeoran porque la rejilla de 8 valores no contiene 355 °C (las rejillas no están anidadas).
""")

md(r"""
## 3 · Líneas base clásicas en el mismo espacio (512 modos)

Métrica común: **consultas hasta ver el óptimo con ≥ 90 % de probabilidad** (evaluaciones de modo; cada una cuesta
≈ 25 evaluaciones de la fórmula por la búsqueda de la severidad, igual para todos los métodos).
""")

code(r"""
N = 2 ** NQ
opt_set = {OPT_N}
rng = np.random.default_rng(2026)
q90 = lambda h: float(np.quantile(h, 0.9))

h_perm = np.array([int(np.flatnonzero(rng.permutation(N) == OPT_N)[0]) + 1 for _ in range(3000)])
h_rand = rng.geometric(1 / N, size=3000)

def sa_hits(L, T0, lam, runs, seed0, cap=20 * N):
    worst = np.nanmin(MARG)
    E = np.where(FEAS, -np.nan_to_num(MARG), -worst + lam).tolist()
    out = []
    for r in range(runs):
        rnd = random.Random(seed0 + r); total = 0; found = False
        while total < cap and not found:
            idx = rnd.randrange(N); e = E[idx]; total += 1; T = T0
            if idx in opt_set: found = True; break
            for _ in range(L - 1):
                nidx = idx ^ (1 << rnd.randrange(NQ)); total += 1
                if nidx in opt_set: found = True; break
                d = E[nidx] - e
                if d <= 0 or rnd.random() < math.exp(-d / T): idx, e = nidx, E[nidx]
                T *= 0.01 ** (1 / max(L - 1, 1))
        out.append(total if found else np.inf)
    return np.array(out, float)

grid = [(L, T0) for L in (10, 30, 100, 300) for T0 in (300, 1000, 3000, 10000)]
tune = {cfg: q90(sa_hits(*cfg, 3000, 60, 10_000)) for cfg in grid}
cfg = min(tune, key=tune.get)
h_sa = sa_hits(*cfg, 3000, 300, 900_000)
BASE = pd.DataFrame([
    dict(metodo="Enumeración (orden aleatorio)", q90=q90(h_perm), teoria=0.9 * N),
    dict(metodo="Búsqueda aleatoria", q90=q90(h_rand), teoria=math.log(10) * N),
    dict(metodo=f"Simulated annealing (L={cfg[0]}, T0={cfg[1]})", q90=q90(h_sa), teoria=None),
])
BASE.to_csv(OUT / "etapa1_lineas_base.csv", index=False)
BASE
""")

md(r"""
## 4 · QAOA de 9 qubits: simulación ideal

Coste de cada modo: pérdida frente al mejor modo en unidades de 2.000 kEUR, recortada a 3 (los infactibles valen 3).
Objetivo de entrenamiento: CVaR al 1 % (la media del 1 % de muestras más baratas). Capa de coste
$e^{-i\gamma\,\text{coste}}$ y mezclador $RX(\beta)$ en cada qubit, como en Classiq.
""")

code(r"""
COST = np.where(FEAS, np.minimum((OPT.margin - np.nan_to_num(MARG)) / 2000.0, 3.0), 3.0)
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
    o = np.argsort(cost); p, c = prob[o], cost[o]; cum = np.cumsum(p); k = int(np.searchsorted(cum, alpha))
    return float((p[:k] @ c[:k] + (alpha - (cum[k - 1] if k else 0)) * c[k]) / alpha)

ideal, ANG, prev = [], {}, None
for p in (1, 2, 3, 4):
    f = lambda x: cvar_p(qaoa_probs(x[:p], x[p:]))
    if prev is None:
        starts = sorted([np.array([g, b]) for g in np.linspace(0.1, 12, 40) for b in np.linspace(0.1, 3, 12)], key=f)[:5]
    else:
        g0 = np.interp(np.linspace(0, 1, p), np.linspace(0, 1, p - 1), prev[:p - 1]) if p > 2 else np.full(p, prev[0])
        b0 = np.interp(np.linspace(0, 1, p), np.linspace(0, 1, p - 1), prev[p - 1:]) if p > 2 else np.full(p, prev[1])
        rs = np.random.default_rng(p)
        starts = [np.r_[g0, b0]] + [np.r_[g0, b0] + rs.normal(0, 0.3, 2 * p) for _ in range(5)]
    r = min((minimize(f, x0, method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-4, "fatol": 1e-7})
             for x0 in starts), key=lambda r: r.fun)
    prev = r.x; ANG[p] = r.x.tolist(); pr = qaoa_probs(r.x[:p], r.x[p:])
    ideal.append(dict(p=p, P_optimo=pr[OPT_N], P_factible=pr[FEAS].sum(), azar=1 / N,
                      veces_azar=pr[OPT_N] * N, shots_90=math.ceil(math.log(0.1) / math.log(1 - pr[OPT_N]))))
IDEAL = pd.DataFrame(ideal); IDEAL.to_csv(OUT / "etapa1_qaoa_ideal.csv", index=False)
IDEAL
""")

md(r"""
## 5 · QAOA en Classiq

El coste se escribe como **polinomio en los 9 qubits** (transformada de Möbius, exacta). La tabla de 512 costes se
genera con la fórmula en menos de un segundo: sigue siendo un **atajo de simulador** (se evalúan todos los modos),
y lo declaramos. La severidad óptima de cada modo se decide fuera del circuito, como antes el LP del reparto.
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
print("Términos del polinomio de coste:", len(TERMS))

def cost_poly(m):
    tot = 0.0
    for coef, idx in TERMS:
        if not idx: tot = tot + coef; continue
        pr = m[idx[0]]
        for i in idx[1:]: pr = pr * m[i]
        tot = tot + coef * pr
    return tot

def build(p):
    @qfunc
    def main(params: CArray[CReal, 2 * p], m: Output[QArray[QBit, NQ]]):
        allocate(m); hadamard_transform(m)
        for layer in range(p):
            phase(-cost_poly(m), params[layer])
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
    QP[p].save_results(str(OUT / f"etapa1_qaoa_p{p}.qprog"))
pd.DataFrame(SYN).T
""")

code(r"""
# Validación: con los ángulos ideales, ¿el circuito sintetizado da lo mismo que la simulación?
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
# Entrenamiento real de p = 2 (arranque en caliente desde los ángulos ideales) y muestra final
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
    v = cvar_counts(cnt); hist.append(dict(cvar=v, P_optimo=cnt.get(OPT_N, 0) / SHOTS))
    return v

t0 = time.time()
try:
    r = minimize(objective, np.array(ANG[2]), method="COBYLA", options={"maxiter": MAXIT, "rhobeg": 0.15})
finally:
    es.close()
es = ExecutionSession(QP[2], num_shots=FINAL)
final = counts_of(es.sample({"params": [float(t) for t in r.x]})); es.close()
p_opt = final.get(OPT_N, 0) / FINAL
best_n = max((n for n in final if FEAS[n]), key=lambda n: MARG[n])
TRAIN = dict(evaluaciones=len(hist), shots_entrenamiento=len(hist) * SHOTS, minutos=round((time.time() - t0) / 60, 1),
             P_optimo_final=p_opt, P_factible_final=sum(k for n, k in final.items() if FEAS[n]) / FINAL,
             shots_90_tras_entrenar=math.ceil(math.log(0.1) / math.log(1 - p_opt)) if p_opt > 0 else math.inf,
             mejor_modo_muestra=mode_bits(best_n), es_el_optimo=best_n == OPT_N)
TRAIN["consultas_90_total"] = TRAIN["shots_entrenamiento"] + TRAIN["shots_90_tras_entrenar"]
print(json.dumps(TRAIN, indent=1, default=str))

# Plan final: severidad óptima del modo + reparto, comprobado con el evaluador oficial
zb = MODES.z[best_n]
plan_f, chk = R.complete_plan(INST, mode_plan(mode_bits(best_n), None if pd.isna(zb) else float(zb)))
print("Plan final:", plan_f); print("refinery.evaluate:", chk)
fig, ax = plt.subplots(figsize=(7, 3)); ax.plot([h["cvar"] for h in hist], "o-")
ax.set(xlabel="Evaluación", ylabel="CVaR 1 %", title="Entrenamiento de QAOA p=2 en Classiq"); plt.show()
json.dump(dict(train=TRAIN, val=VAL, syn=SYN, hist=hist, plan_final=dict(margin=chk.margin, feasible=chk.feasible,
          crude_kt=plan_f.crude_kt, alpha=plan_f.alpha, cdu=plan_f.cdu, z=plan_f.hds_severity,
          premium_share=plan_f.premium_share, standard_share=plan_f.standard_share, import_kt=plan_f.import_kt)),
          open(OUT / "etapa1_qaoa_classiq.json", "w", encoding="utf-8"), indent=1, default=str)
""")

md(r"""
### Ver el circuito
`show(QP[2])` imprime el enlace al visor de Classiq; también se puede subir `results/etapa1_qaoa_p2.qprog`
en la web (**Quantum Program → Upload**).
""")

code(r"""
show(QP[2])
""")

md(r"""
## 6 · Resultados: errores separados y comparación
""")

code(r"""
res = pd.DataFrame([
    dict(metodo="Enumeración", consultas_90=BASE.q90[0], plan_kEUR=OPT.margin),
    dict(metodo="Búsqueda aleatoria", consultas_90=BASE.q90[1], plan_kEUR=OPT.margin),
    dict(metodo="Simulated annealing", consultas_90=BASE.q90[2], plan_kEUR=OPT.margin),
    dict(metodo="QAOA p=2 en Classiq (entrenamiento + muestreo)", consultas_90=TRAIN["consultas_90_total"], plan_kEUR=chk.margin),
    dict(metodo="QAOA p=2, solo muestreo tras entrenar", consultas_90=TRAIN["shots_90_tras_entrenar"], plan_kEUR=chk.margin),
])
res["error_optimizacion_%"] = 100 * (OPT.margin - res.plan_kEUR) / OPT.margin
res["error_discretizacion_%"] = 100 * (CONT - OPT.margin) / CONT
res.to_csv(OUT / "etapa1_resultados.csv", index=False)
print(f"Referencia continua {CONT:,.2f} kEUR · techo de la codificación (9 q + z clásica) {OPT.margin:,.2f} kEUR")
res
""")

md(r"""
## Conclusiones

- **Reparto de variables:** fórmula para la etapa 2, severidad continua y clásica, y 9 qubits para lo combinatorio.
  Frente a la codificación oficial de 11 qubits: **2 qubits menos y el error de discretización baja de 8,7 % a ~1,6 %.**
- **Corrección:** el mejor modo, completado con su severidad y su reparto, se comprueba con `refinery.evaluate`.
- **QAOA:** el circuito sintetizado reproduce la simulación ideal (sección 5); la calidad sube con las capas (sección 4).
- **Honestidad:** la tabla de costes de los 512 modos es un atajo de simulador; con 512 modos los métodos clásicos son
  baratos, así que el interés está en el **reparto de variables** (cómo bajar a 9 qubits perdiendo menos), no en ganar
  en consultas a estos tamaños.
""")

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                   "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
Path(__file__).with_name("etapa1_modo_cuantico.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
print("ok")
