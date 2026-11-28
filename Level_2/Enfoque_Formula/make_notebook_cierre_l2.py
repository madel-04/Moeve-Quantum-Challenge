"""Genera level2_cierre.ipynb: cierre del Level 2 (comparación de vías, unidad no lineal, escalado, tabla).

Ejecutar: py make_notebook_cierre_l2.py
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
# Level 2 · Cierre: comparación de las vías, la unidad no lineal y el escalado

El Level 2 (`intermediate`: crudos A y C, dos CDU y el HDS no lineal) propone dos vías:

- **2a · todo discreto (17 qubits):** todas las decisiones en qubits, incluido el reparto y el HDS.
- **2b · mixed-integer (11 qubits):** el modo de operación en qubits; el reparto continuo, resuelto en clásico.

Lo que el reto pide para cerrarlo, y dónde está cada cosa:

| Pide el reto | Sección |
|---|---|
| Cómo meter la unidad no lineal: (a) aritmética coherente, (b) compilar en tablas, (c) evaluar en clásico | 1 |
| Comparar las vías: qubits, trabajo clásico, distancia al óptimo continuo, ¿mismo modo de operación? | 2 |
| Añadir los puntos del Level 2 al gráfico de escalado del Level 1 | 3 |
| Tabla de resultados (formato del reto) | 4 |

**Fuentes:** `level2_quantum_v2.ipynb` (2a, Grover/Dürr-Høyer, del equipo; sus números se toman de las salidas guardadas en
el cuaderno porque su carpeta `results_level2_2a/` no está en este ordenador), `Level_2/results/` (2b oficial, VQE y
nuestro oráculo compilado de 2a), y este directorio (enfoque de la fórmula).
""")

code(r"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path.cwd().parent
L0, L2, EF = ROOT / "Level_0" / "results", ROOT / "Level_2" / "results", Path("results")
plt.rcParams.update({"figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False})

CONT = 22584.77                                   # óptimo continuo de intermediate (fórmula + optimizador global)
REF = json.load(open(L2 / "referencias.json", encoding="utf-8"))
qa = json.load(open(L2 / "qaoa_2b_classiq.json", encoding="utf-8"))
vq = json.load(open(L2 / "vqe_2b_classiq.json", encoding="utf-8"))
or2a = json.load(open(L2 / "grover_2a_classiq.json", encoding="utf-8"))["oraculo"]
ef = json.load(open(EF / "sin_optimo_qaoa_classiq.json", encoding="utf-8"))
ef_old = json.load(open(EF / "etapa1_qaoa_classiq.json", encoding="utf-8"))
modes512 = pd.read_csv(EF / "etapa1_modos_512.csv", dtype={"bits": str})

# Vía 2a del equipo (level2_quantum_v2.ipynb, salidas guardadas)
T2A = {
    "n": [11, 13, 15], "N": [2048, 8192, 32768], "Ns_soporte": [1349, 5396, 21584],
    "orac90": [116.0, 255.6, 611.2], "ver90": [69.0, 96.1, 137.0], "tot90": [177.0, 346.2, 731.5],
    "width": [11, 13, 15], "depth": [13762, 25110, 51246], "cx": [8546, 14858, 39634],
    "mejor": [19249.70, 20375.43, 20375.43],
    "validacion_classiq": "15 q, k = 2 iteraciones de Grover: P(marcado) medida 0,960 frente a teoría 0,948",
    "demo_aritmetica": dict(width=28, depth=1727, cx=1590),
}
L1_GROVER = {"N": [1024, 4096, 16384], "orac90": [83.6, 199.0, 397.8]}   # Level 1 del equipo (mismo cuaderno)
print("Datos cargados. Óptimo continuo de referencia:", f"{CONT:,.2f} kEUR")
""")

md(r"""
## 1 · La unidad no lineal (HDS): qué opción hemos usado y qué costaría a escala

La salida del HDS lleva exponenciales y potencias fraccionarias del azufre de entrada, de la carga y de la severidad.
El reto plantea tres maneras de llevarla a un algoritmo cuántico. Las hemos probado todas:
""")

code(r"""
opciones = pd.DataFrame([
    dict(opcion="(a) Aritmética coherente", donde="level2_quantum_v2 (equipo)",
         que_se_hizo="Oráculo aritmético de las reglas lineales de capacidad (CDU-1, HDS): sin tabla",
         recursos=f"{T2A['demo_aritmetica']['width']} qubits · {T2A['demo_aritmetica']['cx']:,} CX",
         a_escala="Las exponenciales y potencias del HDS necesitan aproximaciones polinómicas en coma fija: no caben en 28 qubits. Sería la única opción sin tabla, pero para máquinas tolerantes a fallos"),
    dict(opcion="(b) Compilar en tablas", donde="Level_2/grover_2a_classiq.py (nuestro)",
         que_se_hizo="HDS compilado en 2 tablas de 1.024 modos (t = nº de repartos Premium admitidos, w = Standard y CDU). 0 errores frente a refinery en los 32.768 planes; 0 discrepancias en 1.941 planes medidos",
         recursos=f"{or2a['width']} qubits · {or2a['cx']:,} CX por oráculo",
         a_escala="La tabla crece con las combinaciones de crudos y temperaturas (×2^4 por crudo): exponencial en el número de crudos"),
    dict(opcion="(b') Tabla de fases de todos los planes", donde="level2_quantum_v2 (equipo)",
         que_se_hizo="Fase de Grover desde la tabla de los 32.768 planes (assign_phase_table): atajo de simulador",
         recursos=f"15 qubits · {T2A['cx'][2]:,} CX por oráculo",
         a_escala="Exige evaluar todos los planes antes: no escala"),
    dict(opcion="(c) Evaluar en clásico", donde="Enfoque_Formula (nuestro) y Level_2 2b",
         que_se_hizo="HDS dentro de la fórmula W(M, S, C, z), con la severidad óptima buscada en clásico por modo",
         recursos="9 qubits · 3.842 CX (QAOA p=2); 11.970 evaluaciones de la fórmula",
         a_escala="Coste clásico por muestra constante (≈ 25 evaluaciones de la fórmula); pierde el oráculo coherente, así que no hay Grover"),
])
opciones
""")

md(r"""
**Conclusión.** La opción **(c)** es la que da mejor plan con menos qubits, porque deja la severidad continua.
La **(b)** es la única coherente que hemos verificado de extremo a extremo, pero crece con las combinaciones de crudos.
La **(a)** es la que escalaría sin tablas, pero solo en hardware tolerante a fallos.
""")

md(r"""
## 2 · Comparación de las vías
""")

code(r"""
m_ef = modes512.iloc[int(modes512.margin.idxmax())]
vias = pd.DataFrame([
    dict(via="2a · Grover/Dürr-Høyer, 15 q (equipo)", qubits=15, trabajo_clasico="tabla de 32.768 planes (atajo) + 137 verificaciones (P90)",
         mejor_kEUR=20375.43, modo="11100100111 · A 180 kt a 355 °C, C 160 kt a 345 °C, CDU-2, z = 1",
         consultas_90="611 oráculos (732 en total)", CX="39.634 por oráculo"),
    dict(via="2b oficial · QAOA p=2, 11 q + LP", qubits=11, trabajo_clasico=f"{qa['entrenamiento']['lp_calls_tabla']:,} LPs (tabla, atajo)",
         mejor_kEUR=qa["entrenamiento"]["plan_final"]["margin"], modo="11100100111 · el mismo que 2a",
         consultas_90=f"{qa['entrenamiento']['consultas_90']:,} shots", CX=f"{qa['sintesis']['2']['cx']:,}"),
    dict(via="2b · CVaR-VQE + LP por muestra, 11 q", qubits=11, trabajo_clasico=f"{vq['entrenamiento']['lp_calls']['unicos']:,} LPs (los modos vistos)",
         mejor_kEUR=vq["entrenamiento"]["plan_final"]["margin"], modo="11100100111 · el mismo",
         consultas_90=f"{vq['entrenamiento']['consultas_90']:,} shots (no concentra: P(óptimo) = 0,05 %)", CX=f"{vq['sintesis']['cx']}"),
    dict(via="2b fórmula · QAOA p=2, 9 q + severidad clásica (coste a priori)", qubits=9,
         trabajo_clasico="0 LPs · 11.970 evaluaciones de la fórmula", mejor_kEUR=ef["train"]["margen_verificado"],
         modo=f"{m_ef.bits} · A 180 kt a 365 °C, C 160 kt a 345 °C, CDU-2, z = {m_ef.z:.2f}",
         consultas_90=f"{ef['train']['consultas_90_total']:,} shots", CX=f"{ef['syn']['2']['CX']:,}"),
])
vias["perdida_vs_continuo_%"] = (100 * (CONT - vias.mejor_kEUR) / CONT).round(2)
vias
""")

md(r"""
**Lectura**
- **2a y 2b oficial encuentran el mismo modo de operación** (180 kt de A a 355 °C, 160 kt de C a 345 °C en la CDU-2,
  HDS al máximo). La diferencia de margen (20.375 frente a 20.612 kEUR) es solo el reparto: discreto en 2a, continuo en 2b.
- **El enfoque de la fórmula elige otro modo:** corta el crudo A a 365 °C y opera el HDS a $z = 0{,}68$ en lugar de 1.
  Es la severidad que la codificación oficial no puede representar, y de ahí sale casi toda la mejora (+1.614 kEUR).
- **En qubits y trabajo clásico:** 2a usa 15 qubits y ningún LP, pero su oráculo sale de una tabla de todos los planes.
  2b oficial usa 11 qubits y una tabla de 2.048 LPs. La fórmula usa 9 qubits y ningún LP.
- **En consultas:** Grover (2a) es el más eficiente (611 oráculos), pero cada oráculo cuesta ~40.000 CX. QAOA necesita
  miles de shots, con circuitos de ~4.000 CX.
""")

md(r"""
## 3 · Escalado: Level 1 + Level 2
Consultas hasta ver el óptimo con ≥ 90 % de probabilidad, frente al tamaño del espacio de búsqueda.
Los métodos clásicos se miden en evaluaciones; Grover, en llamadas al oráculo; QAOA, en shots (entrenamiento + muestreo).
""")

code(r"""
h0 = pd.read_csv(L0 / "heuristicas.csv"); h2 = pd.read_csv(L2 / "heuristicas_l2.csv"); hb = pd.read_csv(EF / "etapa1_lineas_base.csv")
def series(metodo0, metodo2, idx_b):
    a = h0[h0.method == metodo0][["N", "q90_evals"]].rename(columns={"q90_evals": "q90"}).assign(nivel="L1")
    b = h2[h2.metodo == metodo2][["N", "q90"]].assign(nivel="L2")
    c = pd.DataFrame([dict(N=512, q90=hb.q90[idx_b], nivel="L2")])
    return pd.concat([a, b, c]).sort_values("N")
RND = series("Búsqueda aleatoria", "Búsqueda aleatoria", 1)
SA = series("Simulated annealing", "Simulated annealing", 2)
GR = pd.concat([pd.DataFrame(dict(N=L1_GROVER["N"], q90=L1_GROVER["orac90"], nivel="L1")),
                pd.DataFrame(dict(N=T2A["N"], q90=T2A["orac90"], nivel="L2"))]).sort_values("N")
QA = pd.DataFrame([dict(N=16384, q90=28000, nivel="L1", etiqueta="L1 dos fases (equipo)"),
                   dict(N=2048, q90=qa["entrenamiento"]["consultas_90"], nivel="L2", etiqueta="L2 2b oficial 11 q"),
                   dict(N=512, q90=ef["train"]["consultas_90_total"], nivel="L2", etiqueta="L2 fórmula 9 q")])
slope = lambda d: np.polyfit(np.log(d.N), np.log(d.q90), 1)[0]

fig, ax = plt.subplots(figsize=(12.5, 5.8))
for d, col, name in [(RND, "#eb6834", "Búsqueda aleatoria"), (SA, "#1baf7a", "Simulated annealing"), (GR, "#2a78d6", "Grover / Dürr-Høyer (oráculos)")]:
    for niv, mk, ls in (("L1", "o", "-"), ("L2", "s", "--")):
        dd = d[d.nivel == niv]
        ax.plot(dd.N, dd.q90, ls, color=col, alpha=0.55, lw=1.5)      # líneas solo dentro de cada nivel
        ax.plot(dd.N, dd.q90, mk, color=col, markersize=8, markeredgecolor="white",
                label=f"{name} · {niv}" + (f" (pendiente {slope(dd):.2f})" if len(dd) > 1 else ""))
for _, r in QA.iterrows():
    ax.plot(r.N, r.q90, "D", color="#6250d6", markersize=9, markeredgecolor="white")
    ax.annotate(r.etiqueta, (r.N, r.q90), xytext=(6, 6), textcoords="offset points", fontsize=8)
ax.plot([], [], "D", color="#6250d6", label="QAOA en Classiq (entrenamiento + muestreo)")
Ns = np.array([512, 32768]); ax.plot(Ns, np.pi / 4 * np.sqrt(Ns), "k:", label="(π/4)·√N  teoría de Grover")
ax.set(xscale="log", yscale="log", xlabel="Tamaño del espacio de búsqueda N", ylabel="Consultas al óptimo (≥ 90 %)",
       title="Escalado: Level 1 (círculos) y Level 2 (cuadrados)")
ax.set_xticks([512, 1024, 2048, 4096, 8192, 16384, 32768], ["2⁹", "2¹⁰", "2¹¹", "2¹²", "2¹³", "2¹⁴", "2¹⁵"])
ax.legend(fontsize=8, loc="center left", bbox_to_anchor=(1.01, 0.5)); ax.grid(alpha=0.3, which="both")
fig.tight_layout(); fig.savefig(EF / "fig_escalado_L1_L2.png", dpi=150); plt.show()
print({f"{k} {niv}": round(slope(d[d.nivel == niv]), 2) for k, d in [("aleatoria", RND), ("SA", SA), ("Grover", GR)]
       for niv in ("L1", "L2") if (d.nivel == niv).sum() > 1})
""")

md(r"""
**Lectura**
- **Búsqueda aleatoria:** pendiente ≈ 1, como dice la teoría. Los puntos del Level 2 caen en la misma recta: el tamaño
  manda, no la dificultad.
- **Simulated annealing:** los puntos del Level 2 quedan **muy por encima** de la recta del Level 1. El HDS hace el
  paisaje mucho más rugoso a igual tamaño (21.770 evaluaciones en 2¹⁵ frente a 491 en 2¹⁴). Por eso las líneas se
  trazan solo dentro de cada nivel: mezclar los dos niveles en una pendiente no tendría sentido.
- **Grover/Dürr-Høyer:** pendiente ≈ 0,55–0,60, cerca del √N teórico, y los puntos del Level 2 siguen la recta del
  Level 1. Es el único método cuyo escalado no empeora con la dificultad del paisaje, porque no depende de su forma.
- **QAOA:** su coste lo domina el entrenamiento (miles de shots) y no sigue una ley clara. La versión de 9 qubits es la
  más barata en qubits y en circuito, pero no en consultas.
""")

md(r"""
## 4 · Tabla de resultados del Level 2 (formato del reto)
Óptimo discreto oficial: 20.375,43 kEUR · óptimo mixed-integer: 20.612,12 kEUR · óptimo continuo: 22.584,77 kEUR.
""")

code(r"""
tabla = pd.DataFrame([
    {"Nivel, método": "2a, Grover DH 15 q (equipo)", "Mejor plan, factible": "11100100111010011 · 20.375,43 ✔",
     "Gap (frente a)": "0 % (discreto) · 9,78 % (continuo)", "P(factible), P(óptimo)": "1,000, 1,000 (fracción de ejecuciones)",
     "Consultas": "611 oráculos (732 en total), P90", "LP": 0, "Anchura / profundidad / 2q": "15 / 51.246 / 39.634"},
    {"Nivel, método": "2a, oráculo HDS compilado (nuestro)", "Mejor plan, factible": "— (solo oráculo verificado)",
     "Gap (frente a)": "techo 20.400,43 (import. 50) · 9,67 % (continuo)", "P(factible), P(óptimo)": "0 discrepancias en 1.941 planes",
     "Consultas": "—", "LP": 0, "Anchura / profundidad / 2q": f"{or2a['width']} / {or2a['depth']:,} / {or2a['cx']:,}"},
    {"Nivel, método": "2b, QAOA p=2 oficial 11 q + LP", "Mejor plan, factible": "11100100111 + LP · 20.612,12 ✔",
     "Gap (frente a)": "0 % (mixed-integer) · 8,73 % (continuo)",
     "P(factible), P(óptimo)": f"{qa['entrenamiento']['final']['P_feasible']:.3f}, {qa['entrenamiento']['final']['P_optimal']:.4f}",
     "Consultas": f"{qa['entrenamiento']['consultas_90']:,} shots", "LP": "2.048 (tabla)",
     "Anchura / profundidad / 2q": f"11 / {qa['sintesis']['2']['depth']:,} / {qa['sintesis']['2']['cx']:,}"},
    {"Nivel, método": "2b, CVaR-VQE + LP por muestra 11 q", "Mejor plan, factible": "11100100111 + LP · 20.612,12 ✔",
     "Gap (frente a)": "0 % (mixed-integer) · 8,73 % (continuo)",
     "P(factible), P(óptimo)": f"{vq['entrenamiento']['final']['P_feasible']:.3f}, {vq['entrenamiento']['final']['P_optimal']:.4f}",
     "Consultas": f"{vq['entrenamiento']['consultas_90']:,} shots", "LP": f"{vq['entrenamiento']['lp_calls']['unicos']:,}",
     "Anchura / profundidad / 2q": f"11 / {vq['sintesis']['depth']} / {vq['sintesis']['cx']}"},
    {"Nivel, método": "2b fórmula, QAOA p=2 9 q + severidad clásica (coste a priori)",
     "Mejor plan, factible": f"{m_ef.bits} + z = {m_ef.z:.3f} · 22.226,07 ✔",
     "Gap (frente a)": "0 % (su codificación) · 1,59 % (continuo)",
     "P(factible), P(óptimo)": f"{ef['train']['P_factible_final']:.3f}, {ef['train']['P_optimo_final']:.4f}",
     "Consultas": f"{ef['train']['consultas_90_total']:,} shots", "LP": "0 (11.970 evaluaciones de la fórmula)",
     "Anchura / profundidad / 2q": f"9 / {ef['syn']['2']['profundidad']:,} / {ef['syn']['2']['CX']:,}"},
])
tabla.to_csv(EF / "tabla_resultados_L2.csv", index=False)
tabla
""")

md(r"""
## Conclusiones del Level 2

1. **Las dos vías funcionan y encuentran el mismo modo de operación** con la codificación oficial; la vía 2b es mejor
   porque deja el reparto continuo.
2. **Nuestro reparto de variables mejora a ambas:** 9 qubits, ningún LP y un 1,6 % por debajo del óptimo continuo,
   frente al 8,7–9,8 % de las vías oficiales.
3. **La unidad no lineal:** (c) evaluarla en clásico es lo más eficaz hoy; (b) compilarla en tablas es coherente y está
   verificada, pero crece con los crudos; (a) aritmética coherente solo sería viable en hardware tolerante a fallos.
4. **Escalado:** Grover mantiene su pendiente ~√N también con el HDS. El simulated annealing empeora mucho porque el
   paisaje es más rugoso. QAOA está dominado por el entrenamiento.
5. **Atajos declarados:** las tablas de planes y de LPs, y la tabla de 512 costes de la fórmula, se calculan
   clásicamente antes de construir el circuito.
""")

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                   "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
Path(__file__).with_name("level2_cierre.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
print("ok")
