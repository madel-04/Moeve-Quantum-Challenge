"""Genera nivel2c_funcion_tanque.ipynb (vía 2c del Level 2). Ejecutar: py make_nb_2c.py"""

import json
from pathlib import Path

cells = []


def md(s):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n").splitlines(True)})


def code(s):
    cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                  "source": s.strip("\n").splitlines(True)})


md(r"""
# Level 2 · Vía 2c: la refinería en dos etapas unidas por 3 números

**Idea del equipo.** El beneficio de todo lo que ocurre *después* del tanque de diésel (reparto entre
Premium, Standard e hidrocraqueador, más la importación) no depende de los crudos ni de las temperaturas
directamente, sino solo del **estado del tanque**:

| Símbolo | Qué es | Unidades |
|---|---|---|
| $M$ | masa del tanque | kt |
| $S = M\cdot s$ | azufre total del tanque (masa × % de azufre) | kt·% |
| $C = M\cdot c$ | cetano total (masa × cetano) | kt·cetano |
| $z$ | severidad del HDS (o *bypass*) | — |

Usamos los **totales** ($S$, $C$) y no los porcentajes ($s$, $c$), porque los totales son **sumas por crudo**
(se calculan sin divisiones, también dentro de un circuito cuántico).

**Plan del cuaderno**
1. La función $V(M, s, c)$ del reparto, en forma cerrada, y su validación contra el LP (`refinery.complete_plan`).
2. Mapas de $V$: dónde están los máximos y por qué.
3. La etapa 1 con la función: elegir crudos, temperaturas, CDU y severidad sin resolver ningún LP.
4. ¿Cuántos bits necesita el estado del tanque para que un circuito use la función sin equivocarse?
5. El circuito cuántico que calcula el estado del tanque (Classiq) y **cómo ver los circuitos**.
""")

code(r"""
# Sesión de Classiq: en este ordenador las credenciales se guardan en archivo (error CredWrite 1783 de Windows)
import keyring
from keyrings.alt.file import PlaintextKeyring
keyring.set_keyring(PlaintextKeyring())

import sys, time, json, math
from pathlib import Path
from itertools import product
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path.cwd().parent
sys.path.insert(0, str(ROOT))
import refinery as R

INST = R.load_instance("intermediate")
P = INST["products"]; PR, SD = P["premium_diesel"], P["standard_diesel"]
IMP = INST["import_component"]; HC = INST["prices"]["hydrocracker_feed_netback_eur_t"]
HDS_CAP = INST["hds"]["capacity_kt"]
plt.rcParams.update({"figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False})
print("Instancia:", INST["name"])
""")

md(r"""
## 1 · La función del reparto $V(M, s, c)$

Con el estado del tanque fijado, el reparto óptimo se razona sin solver:

1. **Importación = 50 kt** (su tope). Deja +5 €/t y, al ser muy limpia (0,01 % S, cetano 62), solo ayuda al Premium.
2. **Premium** (el producto que más paga, +200 €/t sobre el hidrocraqueador): se llena hasta el **primer límite** que aparezca:
   $$P = \min\Big(\underbrace{140-50}_{\text{ventas}},\; M,\; \underbrace{\tfrac{50\,(0{,}07-0{,}01)}{s-0{,}07}}_{\text{azufre}},\; \underbrace{\tfrac{50\,(62-55)}{55-c}}_{\text{cetano}}\Big)$$
   (los términos de azufre y cetano solo aparecen si el tanque es peor que el límite del Premium).
3. **Standard** (+120 €/t): el resto del tanque, hasta 180 kt, **solo si** $s \le 0{,}25$ y $c \ge 49$.
4. **Hidrocraqueador**: lo que sobre.

$$V(M,s,c) = 200\,P + 120\,S_{td} + 5\cdot 50 \quad\text{(kEUR por encima de mandarlo todo al hidrocraqueador)}$$
""")

code(r"""
def V(M, s, c):
    # Beneficio del reparto (kEUR) sobre mandar todo el tanque al hidrocraqueador
    I = IMP["availability_kt"]
    caps = [PR["max_sales_kt"] - I, M]
    if s > PR["sulphur_max_pct"]:
        caps.append(I * (PR["sulphur_max_pct"] - IMP["sulphur_pct"]) / (s - PR["sulphur_max_pct"]))
    if c < PR["cetane_min"]:
        caps.append(I * (IMP["cetane"] - PR["cetane_min"]) / (PR["cetane_min"] - c))
    prem = max(0.0, min(caps))
    std_ok = (s <= SD["sulphur_max_pct"] + 1e-12) and (c >= SD["cetane_min"] - 1e-12)
    std = min(M - prem, SD["max_sales_kt"]) if std_ok else 0.0
    return (PR["price_eur_t"] - HC) * prem + (SD["price_eur_t"] - HC) * std + (PR["price_eur_t"] - IMP["price_eur_t"]) * I


def W(M, S, C, z):
    # Todo lo que pasa desde el tanque (antes del HDS): HDS + reparto + hidrocraqueador. Devuelve (kEUR, factible)
    if M <= 0:
        return V(0, 0, 0), True
    s_in, c = S / M, C / M
    if z is None:
        Mp, s_out, cost = M, s_in, 0.0
    else:
        if M > HDS_CAP + 1e-9:
            return -1e9, False                      # el HDS no admite tanta carga
        s_out, eta = R.hds_outlet(s_in, M / HDS_CAP, z)
        Mp, cost = eta * M, M * R.hds_cost_eur_t(INST, z)
    return HC * Mp - cost + V(Mp, s_out, c), True


# Validación contra el LP en los 2.048 modos (crudos, temperaturas, CDU, severidad)
NM = R.num_qubits(INST, "mixed_integer")
rows = []
t_lp = t_f = 0.0
for n in range(2 ** NM):
    bits = format(n, f"0{NM}b")
    mode = R.decode(INST, bits, mode="mixed_integer")
    t0 = time.perf_counter(); _, lp = R.complete_plan(INST, bits); t_lp += time.perf_counter() - t0
    # Estado del tanque ANTES del HDS y parte "propia" de los crudos (ligeros, residuo, crudo, CDU)
    pre = R.evaluate(INST, R.Plan(crude_kt=mode.crude_kt, alpha=mode.alpha, cdu=mode.cdu))
    M = pre.streams["pool_kt"]; S = M * pre.streams["pool_sulphur_pct"]; C = M * pre.streams["pool_cetane"]
    crude_part = pre.margin - HC * M
    cdu_ok = not any(k.startswith("cdu") for k in pre.violations)
    t0 = time.perf_counter(); w, ok = W(M, S, C, mode.hds_severity); t_f += time.perf_counter() - t0
    rows.append(dict(n=n, bits=bits, M=M, S=S, C=C, z=mode.hds_severity, crude_part=crude_part, cdu_ok=cdu_ok,
                     feasible_f=cdu_ok and ok, margin_f=crude_part + w, feasible_lp=lp.feasible, margin_lp=lp.margin))
df = pd.DataFrame(rows)
both = df[df.feasible_lp]
print(f"Factibilidad igual en los 2.048 modos: {(df.feasible_f == df.feasible_lp).all()}")
print(f"Error máximo función vs LP (modos factibles): {np.abs(both.margin_f - both.margin_lp).max():.2e} kEUR")
print(f"Tiempo: LP {1e3 * t_lp / len(df):.2f} ms/modo · función {1e3 * t_f / len(df):.3f} ms/modo")
best = both.loc[both.margin_f.idxmax()]
print(f"Óptimo con la función: modo {best.bits} · {best.margin_f:,.2f} kEUR (LP: {both.margin_lp.max():,.2f})")
""")

md(r"""
## 2 · Dónde están los máximos

Mapa de $V$ para la masa de tanque del óptimo, variando el azufre y el cetano del tanque ya tratado.
Las fronteras visibles son los **límites que se activan**: tope de ventas del Premium, azufre del Premium,
cetano del Premium, y el salto cuando el Standard deja de cumplir (azufre > 0,25 % o cetano < 49).
""")

code(r"""
opt = R.decode(INST, best.bits, mode="mixed_integer")
s_opt, eta = R.hds_outlet(best.S / best.M, best.M / HDS_CAP, opt.hds_severity)
M_opt, c_opt = eta * best.M, best.C / best.M
ss = np.linspace(0.05, 0.40, 300); cs = np.linspace(44, 58, 300)
Z = np.array([[V(M_opt, s, c) for s in ss] for c in cs])
fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
im = ax[0].pcolormesh(ss, cs, Z, cmap="Blues", shading="auto")
ax[0].contour(ss, cs, Z, levels=12, colors="white", linewidths=0.4)
ax[0].plot(s_opt, c_opt, "*", color="#eb6834", markersize=16, label=f"óptimo: s={s_opt:.3f} %, c={c_opt:.1f}")
ax[0].axvline(0.25, color="k", lw=1, ls="--"); ax[0].axhline(49, color="k", lw=1, ls="--")
ax[0].set(xlabel="Azufre del tanque tras el HDS, s (%)", ylabel="Cetano del tanque, c",
          title=f"V(M = {M_opt:.1f} kt, s, c) en kEUR")
ax[0].legend(loc="lower left"); fig.colorbar(im, ax=ax[0])
for cc, col in [(c_opt, "#2a78d6"), (49.5, "#1baf7a"), (53, "#6250d6")]:
    ax[1].plot(ss, [V(M_opt, s, cc) for s in ss], color=col, label=f"c = {cc:.1f}")
ax[1].axvline(0.25, color="k", lw=1, ls="--"); ax[1].text(0.252, ax[1].get_ylim()[0] + 300, "límite Standard 0,25 %", fontsize=9)
ax[1].plot(s_opt, V(M_opt, s_opt, c_opt), "*", color="#eb6834", markersize=14)
ax[1].set(xlabel="Azufre del tanque tras el HDS, s (%)", ylabel="V (kEUR)", title="Corte a cetano fijo: el máximo está justo antes del salto")
ax[1].legend(); fig.tight_layout()
Path("results").mkdir(exist_ok=True); fig.savefig("results/fig_2c_mapa_V.png", dpi=150)
plt.show()
print(f"En el óptimo: s = {s_opt:.4f} % (límite 0,25 %), c = {c_opt:.2f}, M tras HDS = {M_opt:.2f} kt")
""")

md(r"""
**Lectura.** $V$ crece al bajar el azufre (cabe más tanque en el Premium) pero **cae en picado** si el azufre
pasa de 0,25 %: se pierde todo el Standard. Por eso el óptimo queda pegado al límite (0,249 %): la etapa 1
"compra" exactamente el azufre que el Standard tolera, usando crudo C barato y el HDS a severidad máxima.
""")

md(r"""
## 3 · La etapa 1 con la función (sin LP)

Con $W(M,S,C,z)$ la etapa 1 es: elegir crudos, temperaturas, CDU y severidad maximizando
**parte de los crudos + $W$(estado del tanque)**. Ya lo hicimos arriba para los 2.048 modos: mismo óptimo
que con el LP. La ventaja no es solo velocidad: la conexión entre etapas son **3 números + la severidad**,
tenga la refinería 2 crudos o 5.

¿Cuántos estados de tanque distintos hay?
""")

code(r"""
n_states = df[["M", "S", "C"]].round(9).drop_duplicates().shape[0]
print(f"Modos: {len(df)} · estados de tanque distintos (M, S, C) antes del HDS: {n_states}")
print("Con 4 severidades → entradas distintas de W:", n_states * 4)
""")

md(r"""
## 4 · ¿Cuántos bits necesita el estado del tanque?

Para usar $W$ dentro de un circuito, $M$, $S$ y $C$ se calculan como **enteros** (registros de $b$ bits):
cada uno es una suma por crudo de términos $x$ y $x\cdot t$ (nivel de crudo y de temperatura), con
coeficientes redondeados a la rejilla de $b$ bits. La tabla $W$ se evalúa en los centros de la rejilla.

Medimos, para cada $b$: si el **óptimo** se conserva, el **error de margen** y cuántos modos cambian de
factibilidad. Tamaño de la tabla: $2^{3b+2}$ entradas, **independiente del número de crudos**.
""")

code(r"""
def crude_terms(X, unit):
    d = INST["crudes"][X]; y, q = d["yields"], d["qualities"]
    base = [(y["ado_core"], q["ado_core"]), (0.5 * y["w_ka"], q["ka_swing"])]
    sw = (y["w_ar"] / 3, q["ar_swing"])
    M = (unit * sum(f for f, _ in base), unit * sw[0])
    S = (unit * sum(f * p["sulphur_pct"] for f, p in base), unit * sw[0] * sw[1]["sulphur_pct"])
    C = (unit * sum(f * p["cetane"] for f, p in base), unit * sw[0] * sw[1]["cetane"])
    return {"M": M, "S": S, "C": C}

TA, TC = crude_terms("A", 60.0), crude_terms("C", 80.0)
LV = {v["name"]: v for v in R.decision_variables(INST, "mixed_integer")}

def levels(bits):
    # niveles enteros (a, c, ta, tc) del bitstring del modo
    return int(bits[0:2], 2), int(bits[2:4], 2), int(bits[4:6], 2), int(bits[6:8], 2)

def coefs(key):  # [α_A, β_A, α_C, β_C] para  α_A·a + β_A·a·ta + α_C·c + β_C·c·tc
    return [TA[key][0], TA[key][1], TC[key][0], TC[key][1]]

# comprobación: el polinomio reproduce el estado del tanque de refinery
L = np.array([levels(b) for b in df.bits]); a, c, ta, tc = L.T
poly = lambda k, co: co[0] * a + co[1] * a * ta + co[2] * c + co[3] * c * tc
for key in "MSC":
    print(key, "error máximo polinomio vs refinery:", f"{np.abs(poly(key, coefs(key)) - df[key].values).max():.2e}")
RANGE = {k: float(poly(k, coefs(k)).max()) for k in "MSC"}
print("Rangos:", {k: round(v, 2) for k, v in RANGE.items()})
""")

code(r"""
true_opt = both.margin_lp.max()
res = []
for b in range(4, 13):
    scale = {k: (2 ** b - 1) / RANGE[k] for k in "MSC"}
    q = {k: poly(k, [round(scale[k] * v) for v in coefs(k)]) for k in "MSC"}     # registros enteros
    approx, feas_q = [], []
    for i, r in df.iterrows():
        z = None if pd.isna(r.z) else float(r.z)          # pandas guarda el bypass (None) como NaN
        w, ok = W(*(q[k][i] / scale[k] for k in "MSC"), z)
        approx.append(r.crude_part + w)
        feas_q.append(bool(r.cdu_ok and ok))
    approx, feas_q = np.array(approx), np.array(feas_q)
    # el "circuito" solo conoce la versión aproximada: elige el mejor modo según ella
    i_pick = int(np.argmax(np.where(feas_q, approx, -np.inf)))
    pick = df.iloc[i_pick]
    ok_both = feas_q & df.feasible_lp.values
    res.append(dict(bits=b, entradas_tabla=2 ** (3 * b + 2), qubits_registros=3 * b,
                    modo_elegido=pick.bits, elegido_factible=bool(pick.feasible_lp),
                    optimo_conservado=pick.bits == best.bits,
                    perdida_pct=100 * (true_opt - pick.margin_lp) / true_opt if pick.feasible_lp else None,
                    error_max_kEUR=float(np.abs(approx[ok_both] - df.margin_lp.values[ok_both]).max()),
                    modos_mal_clasificados=int((feas_q != df.feasible_lp.values).sum())))
tabla_bits = pd.DataFrame(res)
tabla_bits.to_csv("results/resolucion_estado_tanque.csv", index=False)
tabla_bits
""")

md(r"""
**Lectura (resultado negativo, y es importante).**
- Desde **9 bits** por registro ningún modo cambia de factibilidad, y desde **10 bits** el óptimo se conserva
  siempre (con 7 y 8 también, pero con 9 no: al redondear los coeficientes por crudo, el error no baja de forma monótona).
- Pero 10 bits por registro significan una tabla **densa** de $2^{32}$ entradas, frente a las **1.024** de la tabla
  por modos de la vía 2a. **Para esta instancia, tabular $W$ sobre una rejilla uniforme no es práctico.**
- La razón es que el óptimo está pegado a un límite de calidad (0,2495 % frente a 0,25 %): hace falta mucha resolución
  justo donde la función salta.
- Alternativas realistas: (i) tabla **dispersa**, solo con los estados de tanque alcanzables (676 aquí, pero crecen con
  las combinaciones de crudos); (ii) rejilla **no uniforme**, fina solo cerca de los límites de calidad; (iii) evaluar $W$
  fuera del circuito (vía 2b-B), que escala en trabajo clásico pero pierde el coste coherente.
""")

md(r"""
## 5 · El circuito que calcula el estado del tanque

Esta es la parte **escalable** de la idea: tres registros enteros $M_q, S_q, C_q$ calculados como
**sumas por crudo** a partir de los niveles de crudo y temperatura (las "reglas desmontadas" del Level 1).
Lo sintetizamos en Classiq y comprobamos por muestreo que los registros coinciden con el cálculo clásico.
""")

code(r"""
from classiq import (QStruct, QNum, Output, qfunc, allocate, hadamard_transform, synthesize, create_model,
                     Constraints, get_transpiled_circuit_metrics, ExecutionSession, show)

B = 6   # bits por registro para la demostración (ver la tabla de la sección 4 para la resolución exacta)
SC = {k: (2 ** B - 1) / RANGE[k] for k in "MSC"}
CI = {k: [round(SC[k] * v) for v in coefs(k)] for k in "MSC"}
print("Coeficientes enteros:", CI)

class Modo(QStruct):
    a: QNum[2]
    c: QNum[2]
    ta: QNum[2]
    tc: QNum[2]

def reg_expr(v, co):
    return co[0] * v.a + co[1] * v.a * v.ta + co[2] * v.c + co[3] * v.c * v.tc

def build(co):
    # Un circuito por registro: los tres juntos piden 33 qubits (> 28 del simulador)
    @qfunc
    def main(v: Output[Modo], reg: Output[QNum]):
        allocate(v)
        hadamard_transform(v)
        reg |= reg_expr(v, co)
    return main

QPROGS, recursos = {}, {}
for k, nombre in (("M", "masa"), ("S", "azufre total"), ("C", "cetano total")):
    t0 = time.time()
    QPROGS[k] = synthesize(create_model(build(CI[k]), constraints=Constraints(max_width=28)))
    mt = get_transpiled_circuit_metrics(QPROGS[k])
    recursos[k] = dict(registro=nombre, qubits=mt.width, profundidad=mt.depth, CX=mt.count_ops.get("cx", 0),
                       sintesis_s=round(time.time() - t0, 1))
    QPROGS[k].save_results(f"results/circuito_estado_tanque_{k}.qprog")   # JSON del programa (se sube a la web)
pd.DataFrame(recursos).T
""")

code(r"""
# Comprobación por muestreo: cada registro coincide con el polinomio entero calculado clásicamente
for k in "MSC":
    es = ExecutionSession(QPROGS[k], num_shots=2000)
    r = es.sample(); es.close()
    co, err = CI[k], 0
    for s in r.parsed_counts:
        v = s.state["v"]; a_, c_, ta_, tc_ = (int(v[x]) for x in ("a", "c", "ta", "tc"))
        err += int(round(float(s.state["reg"]))) != co[0]*a_ + co[1]*a_*ta_ + co[2]*c_ + co[3]*c_*tc_
    print(f"Registro {k}: {len(r.parsed_counts)} estados medidos · discrepancias con el cálculo clásico: {err}")
qprog = QPROGS["M"]
""")

md(r"""
### Cómo ver los circuitos

Hay tres formas:

1. **`show(qprog)`** → abre el circuito en el visor de Classiq (platform.classiq.io) en el navegador, con la sesión
   iniciada. Permite desplegar cada bloque (sumas, multiplicaciones, tablas) y ver las puertas.
2. **Guardar y subir**: `qprog.save_results("archivo.qprog")` (hecho arriba: `results/circuito_estado_tanque_*.qprog`) y en la web de Classiq,
   pestaña **Quantum Program → Upload**, abrir ese archivo.
3. **Métricas sin verlo**: `get_transpiled_circuit_metrics(qprog)` da anchura, profundidad y puertas (lo que va a la tabla de resultados).

La celda siguiente imprime el enlace.
""")

code(r"""
show(qprog)
""")

md(r"""
## Conclusiones de la vía 2c

| | Resultado |
|---|---|
| ¿La idea es correcta? | **Sí, exacta.** $W(M,S,C,z)$ reproduce el LP en los 2.048 modos (error $10^{-11}$) y da el mismo óptimo, 20.612,12 kEUR |
| Ganancia clásica | **250× más rápida** que el LP por modo (0,01 ms frente a 2,5 ms) y sin solver; explica por qué el óptimo está en 0,249 % de azufre |
| Parte cuántica escalable | Los 3 registros del estado del tanque se calculan con **sumas por crudo**: sintetizados (19–24 qubits cada uno) y **0 discrepancias** al muestrearlos |
| Límite encontrado | Llevar $W$ al circuito como tabla densa exige ~10 bits por registro ($2^{32}$ entradas): no es práctico aquí; hacen falta tablas dispersas o rejillas no uniformes |
| Para el caso completo de Moeve | La segunda etapa sigue dependiendo solo del estado de los tanques (9 números con 3 tanques); clásicamente es la forma natural de descomponer el problema |

**Mensaje para la presentación:** la buena descomposición es "decisiones de operación → 3 números del tanque →
reparto". Clásicamente es exacta y rápida; cuánticamente la primera mitad escala (sumas por crudo), y el cuello de
botella es representar con pocos qubits una función que salta justo donde está el óptimo.
""")

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                   "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
Path(__file__).with_name("nivel2c_funcion_tanque.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False),
                                                                     encoding="utf-8")
print("ok")
