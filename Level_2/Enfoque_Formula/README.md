# Enfoque de la fórmula: la refinería en dos etapas unidas por el estado del tanque

**Idea:** todo lo que ocurre *después* del tanque de diésel (HDS, reparto entre Premium, Standard e
hidrocraqueador, importación) depende solo de **tres números del tanque**: masa $M$, azufre total $S$ y
cetano total $C$, más la severidad del HDS $z$. Ese valor tiene **forma cerrada**, $W(M,S,C,z)$, y sustituye
al LP del reparto.

$$\text{margen(plan)} = \underbrace{\text{parte de los crudos}}_{\text{etapa 1: operación}} + \underbrace{W(M, S, C, z)}_{\text{etapa 2: fórmula}}$$

## Archivos

| Archivo | Qué es |
|---|---|
| [level2_cierre.ipynb](level2_cierre.ipynb) | **Cierre del Level 2:** las opciones (a)/(b)/(c) para el HDS, la comparación de las vías 2a y 2b, el gráfico de escalado de los Levels 1 y 2 (`results/fig_escalado_L1_L2.png`) y la tabla de resultados (`results/tabla_resultados_L2.csv`) |
| [level2_quantum_v2.ipynb](level2_quantum_v2.ipynb) | Vía 2a del equipo: Grover / Dürr-Høyer con 15 qubits, escalado en 11/13/15 qubits y validación en Classiq |
| [IDEA.md](IDEA.md) | **La idea explicada**: en qué consiste, por qué funciona, qué aporta de nuevo y para qué sirve fuera del hackathon |
| [formula.py](formula.py) | La fórmula como módulo reutilizable (`Formula.V`, `Formula.W`, `Formula.margin`). `py formula.py` la valida contra el LP |
| [nivel2c_funcion_tanque.ipynb](nivel2c_funcion_tanque.ipynb) | Cuaderno explicado: la función, su validación, mapas de dónde están los máximos, resolución necesaria y circuito cuántico |
| [make_notebook.py](make_notebook.py) | Genera el cuaderno (`py make_notebook.py`) |
| `results/fig_2c_mapa_V.png` | Mapa de $V$ sobre azufre y cetano: el óptimo está pegado al límite de 0,25 % |
| `results/resolucion_estado_tanque.csv` | Bits necesarios por registro para que una tabla de $W$ no se equivoque |
| `results/circuito_estado_tanque_{M,S,C}.qprog` | Circuitos de Classiq que calculan el estado del tanque con sumas por crudo (subir en la web: Quantum Program → Upload) |

## Resultados

| | |
|---|---|
| Validación | Misma factibilidad que el LP en los 2.048 modos; error máximo $10^{-11}$ kEUR |
| Velocidad | Solo la etapa 2: 0,01 ms frente a 2,5 ms del LP (≈ 250×). Cálculo completo por plan, incluida la parte de los crudos: 30–100× (ver "Tiempos") |
| Óptimo de la etapa 1 discreta | modo `11100100111` → **20.612,12 kEUR** (180 kt de A, 160 kt de C en la CDU-2, HDS a z = 1) |
| Circuito del estado del tanque | 3 registros por sumas por crudo, 19–24 qubits cada uno, 0 discrepancias al muestrear |
| Límite | Llevar $W$ al circuito como tabla densa exige ~10 bits por registro ($2^{32}$ entradas): no práctico |

## Qué resuelve y qué no
- **Resuelve** la etapa 2 (reparto, importación, HDS en la parte clásica) de forma exacta y rápida.
- La etapa 1 (elegir el modo de operación) se resuelve en [etapa1_modo_cuantico.ipynb](etapa1_modo_cuantico.ipynb) ↓

---

# Etapa 1: el modo de operación con QAOA

[etapa1_modo_cuantico.ipynb](etapa1_modo_cuantico.ipynb) (generado por [make_notebook_etapa1.py](make_notebook_etapa1.py)).

**Reparto de variables:**

| Variable | Dónde va |
|---|---|
| Reparto del tanque e importación | fórmula $W$ (etapa 2) |
| **Severidad del HDS** (continua, óptimo suave) | **optimización clásica por modo** (≈ 25 evaluaciones de la fórmula) |
| Crudo A, crudo C, temperaturas, CDU del crudo C | **9 qubits** (512 modos) |

## Hallazgo: casi toda la pérdida venía de la severidad del HDS

![qubits frente a pérdida](results/fig_etapa1_qubits_perdida.png)

| Codificación de la etapa 1 | Qubits | Mejor plan (kEUR) | Pérdida frente al continuo |
|---|---|---|---|
| Oficial: 2 bits en todo | 11 | 20.612,12 | 8,73 % |
| Crudos A y C con 3 bits | 13 | 20.688,10 | 8,40 % |
| Temperaturas con 3 bits | 13 | 20.513,84 | 9,17 % (la rejilla no contiene 355 °C) |
| Severidad con 3 bits | 12 | 22.224,64 | 1,59 % |
| Todo con 3 bits | 16 | 22.387,38 | 0,87 % |
| **Elegida: 9 qubits + severidad clásica** | **9** | **22.226,07** | **1,59 %** |

El HDS rinde mejor cerca de $z \approx 0{,}68$ (la cinética tiene su mínimo en 0,64) y los niveles oficiales
{0; 0,5; 1} se lo saltan. **Dos qubits menos y una pérdida 5 veces menor** que la codificación oficial.
Óptimo continuo de referencia (fórmula + optimizador global): 22.584,77 kEUR.

## Plan óptimo (comprobado con `refinery.evaluate`)
Modo `111010001`: 180 kt de crudo A cortado a 365 °C, 160 kt de crudo C a 345 °C en la CDU-2, HDS a $z = 0{,}680$,
21,3 % del tanque a Premium, 78,7 % a Standard, 50 kt importados → **22.226,07 kEUR, factible**.

## QAOA de 9 qubits

| | p = 1 | p = 2 | p = 3 | p = 4 |
|---|---|---|---|---|
| P(óptimo), simulación ideal | 1,08 % | 3,14 % | 6,03 % | **8,91 %** (46× el azar) |
| P(factible), simulación ideal | 72,7 % | 73,6 % | 76,4 % | 77,7 % |

**En Classiq** (coste como polinomio exacto de 81 términos):

| | p = 1 | p = 2 |
|---|---|---|
| Qubits / profundidad / CX | 9 / 1.008 / 510 | 9 / 2.015 / 1.020 |
| Síntesis | 94 s | 95 s |
| P(óptimo) medido con ángulos ideales (2.000 shots) | 0,70 % (ideal 1,08 %) | 2,50 % (ideal 3,14 %) |
| P(factible) medido | 72,8 % (ideal 72,7 %) | 72,6 % (ideal 73,6 %) |

**Entrenamiento real de p = 2:** 9 evaluaciones × 1.000 shots, y muestra final de 2.000 shots.
P(óptimo) = **3,6 %** (18 veces el azar) y P(factible) = 73,7 %. El mejor modo de la muestra **es el óptimo**, comprobado con `refinery`.

## Comparación en el mismo espacio (512 modos)

| Método | Consultas al óptimo (≥ 90 %) | Error de optimización | Error de discretización |
|---|---|---|---|
| Enumeración (orden aleatorio) | 460 | 0 % | 1,59 % |
| Simulated annealing | 854 | 0 % | 1,59 % |
| Búsqueda aleatoria | 1.206 | 0 % | 1,59 % |
| QAOA p = 2 en Classiq (entrenamiento + muestreo) | 9.063 | 0 % | 1,59 % |
| QAOA p = 2, solo muestreo tras entrenar | 63 | 0 % | 1,59 % |

**Lectura honesta:** con 512 modos, cualquier método clásico es barato. Una vez entrenado, QAOA necesita muy pocas muestras (63), pero el entrenamiento domina el coste.
La aportación de este enfoque es **el reparto de variables**: llegar a 9 qubits perdiendo un 1,6 % en lugar de un 8,7 %.

**Atajos declarados:** los 512 costes se generan con la fórmula (< 1 s), y eso es un atajo de simulador. La severidad
se decide fuera del circuito, como antes el LP del reparto.

## Tiempos (mismo ordenador, misma instancia, mismos resultados)

| Cálculo | Con LP (método estándar) | Con la fórmula | Mejora | Resultado (idéntico en ambos) |
|---|---|---|---|---|
| Evaluar los 2.048 modos de la codificación del reto | 4,63 s | 0,070 s | **66×** | 20.612,12 kEUR |
| Etapa 1 completa: 512 modos × búsqueda de la severidad | 29,4 s | 0,30 s | **98×** | 22.226,07 kEUR |
| Óptimo continuo (optimizador global, mismos ajustes) | 50,3 s | 1,7 s | **29×** | 22.581,12 kEUR |

En Classiq, QAOA tarda unos minutos (2 síntesis de ~95 s, más el entrenamiento y el muestreo en el simulador): es
**más lento** que cualquiera de los cálculos clásicos. No conocemos el tiempo del solver de Moeve; el reto dice que un
solver industrial resuelve estas plantas en segundos. Medido en `results/tiempos.json`.

## Coste sin usar el óptimo (comparación)

[etapa1_qaoa_sin_optimo.ipynb](etapa1_qaoa_sin_optimo.ipynb) repite la QAOA con un coste definido solo con datos a priori
(−margen / 2.000, infactibles = 0), sin el recorte que dependía del óptimo.

| | Coste anterior (usa el óptimo) | **Coste nuevo (a priori)** |
|---|---|---|
| Términos del polinomio | 81 | 258 |
| CX con p = 2 | 1.020 | 3.842 |
| Síntesis con p = 2 | 95 s | 4.289 s (71 min) |
| P(óptimo) ideal con p = 1 / 2 / 3 / 4 | 1,08 / 3,14 / 6,03 / 8,91 % | 0,88 / 1,23 / 1,18 / 1,37 % |
| P(óptimo) medido en Classiq con p = 2 | 2,50 % | 1,25 % |
| Iteraciones COBYLA | 9 | 11 |
| P(óptimo) tras entrenar | 3,60 % | 0,95 % (5× el azar) |
| Consultas al óptimo (90 %) | 9.063 | 11.242 |
| ¿Encuentra el óptimo? (verificado con `refinery`) | sí | **sí** |

**Lectura:** sin la información del óptimo, QAOA sigue encontrando el mejor plan, pero concentra menos probabilidad en
él y el circuito es casi 4 veces más grande. El recorte ayudaba porque aplanaba los planes malos y hacía el paisaje más
simple. La versión válida para la presentación es la nueva, porque no usa información que el algoritmo no tendría.

## Iteraciones exactas

| Parte | Algoritmo | Iteraciones |
|---|---|---|
| Severidad del HDS (512 modos) | Brent (1 dimensión) | 11.970 evaluaciones de la fórmula (10–32 por modo, media 23,4) |
| QAOA ideal, p = 1 | rejilla de 480 ángulos + Nelder-Mead × 5 arranques | 13 + 14 + 20 + 15 + 21 = **83 iteraciones** (751 evaluaciones del simulador) |
| QAOA ideal, p = 2 | Nelder-Mead × 6 arranques | 13 + 20 + 20 + 13 + 13 + 13 = **92 iteraciones** (488 evaluaciones) |
| QAOA ideal, p = 3 | Nelder-Mead × 6 arranques | 13 + 19 + 13 + 13 + 13 + 21 = **92 iteraciones** (642 evaluaciones) |
| QAOA ideal, p = 4 | Nelder-Mead × 6 arranques | 13 + 14 + 45 + 13 + 23 + 13 = **121 iteraciones** (842 evaluaciones) |
| **QAOA en Classiq, p = 2** | COBYLA con arranque en caliente | **9 iteraciones** × 1.000 shots |
| Classiq, validación y muestra final | — | 3 ejecuciones × 2.000 shots |

Fuente: `results/etapa1_qaoa_ideal_iteraciones.json` (generado por [iteraciones_qaoa_ideal.py](iteraciones_qaoa_ideal.py),
que reproduce exactamente los P(óptimo) del cuaderno) y `results/etapa1_qaoa_classiq.json`.

## Archivos de la etapa 1 en `results/`
`etapa1_modos_512.csv` (modos con su severidad óptima) · `etapa1_codificaciones.csv` · `etapa1_lineas_base.csv` ·
`etapa1_qaoa_ideal.csv` · `etapa1_qaoa_classiq.json` · `etapa1_resultados.csv` · `etapa1_qaoa_p1.qprog`, `etapa1_qaoa_p2.qprog`
(se pueden subir a la web de Classiq) · `fig_etapa1_qubits_perdida.png`.

Para ejecutar Classiq en este ordenador hace falta el almacén de credenciales en archivo (ver la primera celda del cuaderno).
