# Guion · 5 minutos

Presentación: [presentacion_moeve_classiq.pptx](presentacion_moeve_classiq.pptx) · 9 diapositivas · unos 4:50 hablando a ritmo tranquilo.
El texto de cada diapositiva también está en las notas del orador del PowerPoint.

**Consejos:** la primera frase, sin preámbulo ni presentaciones; el nombre del equipo, al final. Pausa de un segundo después de
cada cifra grande. Si vais justos de tiempo, en la diapositiva 8 basta con la frase marcada con ★.

---

## Diapositiva 1 · El gancho (0:00 – 0:28)
Un millón seiscientos mil euros más al mes.
*(pausa)*
Eso es lo que gana el plan que hemos encontrado para la refinería del reto, frente al mejor plan que permite la forma de
plantearlo que proponía el propio reto. Y con menos qubits: un 18 % menos.
Porque en un ordenador cuántico la pregunta no es cuántos qubits usas. Es cuáles.

## Diapositiva 2 · El problema (0:28 – 0:58)
Planificar una refinería es una cadena de decisiones: qué crudos comprar, a qué temperatura destilarlos, cuánto limpiar el
azufre y cómo repartir el diésel.
El cuello de botella es el tanque: todo el diésel se mezcla, así que un crudo sucio ensucia todo.
Si pasas todas esas decisiones a bits, como proponía el reto, ya pierdes un 8,7 % del margen antes de ejecutar ningún algoritmo.

## Diapositiva 3 · Nivel 1 (0:58 – 1:23)
Lo vimos claro en el primer nivel. Nuestro QAOA, ejecutado en Classiq, encuentra el mejor plan posible: cero por ciento de
error del algoritmo, y 26 veces más probable que el azar.
Pero ese plan ya está un 12 % por debajo del óptimo real. El problema no era el algoritmo. Era la codificación.

## Diapositiva 4 · La idea (1:23 – 2:03)
Así que cambiamos la codificación: partimos la refinería por el tanque.
Dos planes que llenan el tanque igual valen exactamente lo mismo después. Así que todo lo que viene después —el hidrotratador,
el reparto y la importación— depende solo de tres números: masa, azufre y cetano.
Y eso tiene una fórmula exacta: cero errores frente al optimizador oficial y 67 veces más rápida.

## Diapositiva 5 · Cada variable a su sitio (2:03 – 2:38)
Cada variable va donde le corresponde: lo continuo, a la fórmula; lo combinatorio —crudos, temperaturas y destiladora—, a nueve qubits.
Y aquí el hallazgo: el hidrotratador rinde mejor a una intensidad intermedia, 0,68, que la codificación del reto no podía
representar. Decidiéndola en clásico, la pérdida baja del 8,7 % al 1,6 %: un 82 % menos de error, con menos qubits.

## Diapositiva 6 · Los circuitos (2:38 – 3:13)
Lo ejecutamos en Classiq con dos algoritmos.
Grover, a la izquierda, necesita un 98,8 % menos de consultas que buscar al azar, pero cada consulta cuesta unas 40.000 puertas.
Nuestro QAOA, a la derecha, en nueve qubits, encuentra el mejor plan, comprobado con el evaluador oficial.

## Diapositiva 7 · Resultados (3:13 – 3:43)
Y escala. Con dos crudos, un 7,8 % más de margen. Con tres crudos, las codificaciones del reto pierden entre un 5,5 y un 14 %;
la nuestra, un 1,1 %: un 80 % menos de pérdida, con dos qubits menos.

## Diapositiva 8 · Clásico frente a cuántico (3:43 – 4:28)
Y somos honestos sobre dónde estamos.
★ Los dos caminos encuentran el mismo plan, pero hoy lo clásico es más rápido: 0,3 segundos frente a unos 75 minutos en el simulador,
y 13 veces menos consultas.
Grover sí tiene una ventaja demostrada, la raíz de N, pero solo compensará con hardware tolerante a fallos.
Nuestra aportación es la formulación: menos qubits, mucha menos pérdida, y una parte que ya escala dentro del circuito.

## Diapositiva 9 · Cierre (4:28 – 4:48)
No necesitamos más qubits. Necesitamos ponerlos donde importan.
Un 7,8 % más de margen con un 18 % menos de qubits, una fórmula exacta 67 veces más rápida, y un 80 % menos de pérdida al crecer.
Gracias.

---

# Preguntas y respuestas

Respuestas cortas (15–30 s). Las cifras salen de los cuadernos de `Level_2/` y `Level_3/`.

### Sobre el resultado

**1. ¿El 1,6 M€ al mes es un resultado real?**
Es el margen del caso ficticio *Refinery Horizon* del reto, en kEUR por 30 días: 22.226 frente a 20.612 kEUR. Es real dentro del
modelo oficial y está comprobado con el evaluador del reto (`refinery.evaluate`), pero no es una refinería real.

**2. ¿Batís al solver clásico de Moeve?**
No, y no era el objetivo: un solver industrial con el modelo continuo llega al óptimo en segundos. Nosotros nos quedamos a un 1,6 %
(1,1 % con tres crudos). Lo que mejoramos es la formulación cuántica: frente a la codificación propuesta, más margen con menos qubits.

**3. Entonces, ¿qué aporta lo cuántico aquí?**
Hoy, a este tamaño, nada en velocidad: lo decimos en la diapositiva 8. La aportación es cómo formular el problema para un ordenador
cuántico: qué va a qubits, cuánto se pierde por codificar, y qué parte escala dentro del circuito. Eso es lo que pide el reto.

### Sobre el método

**4. ¿No es trampa decidir la severidad del hidrotratador en clásico?**
No. Es una variable continua con un óptimo suave en una dimensión: un ordenador clásico la resuelve en microsegundos y en qubits
solo se podría representar a saltos. Es la misma lógica que usa la vía mixed-integer del propio reto con el reparto.

**5. ¿Por qué la fórmula es exacta y no una aproximación?**
Con el estado del tanque fijado, el reparto es un problema lineal con dos productos ordenados por precio y un recurso compartido. Su
solución se obtiene llenando el Premium hasta el primer límite y el resto al Standard. Lo comprobamos contra el LP oficial: misma
factibilidad en los 2.048 modos y error de una cienmilmillonésima.

**6. ¿Qué supuestos tiene la fórmula?**
Dos. La importación siempre al tope: deja +5 €/t y solo mejora el Premium, y se cumple en el 100 % de los modos. Y que el Premium no llegue a su tope de
ventas. Los dos se comprueban en cada instancia.

**7. ¿El coste del circuito usa información de la solución?**
No. Una versión anterior recortaba el coste usando el valor del óptimo; la descartamos. La que presentamos usa solo el margen de cada
modo dividido por una escala fija. Encuentra el mismo óptimo, aunque con menos probabilidad (4,9× el azar frente a 18×).

**8. Pero el coste de los 512 modos se calcula antes, en clásico, ¿no?**
Sí: es un atajo de simulador y está declarado, como hace el reto. Lo que sí escala es la conexión entre etapas: el estado del tanque
se calcula dentro del circuito sumando lo que aporta cada crudo, con ~23 qubits y 0 errores con tres crudos.

**9. ¿Por qué QAOA y Grover y no solo uno?**
Porque son dos apuestas distintas. QAOA es heurístico, con circuitos cortos (posible en hardware actual con ruido), pero sin garantías.
Grover tiene una ventaja demostrada (√N), pero necesita un oráculo completo y circuitos profundos (hardware tolerante a fallos). Los
comparamos con las mismas métricas.

### Sobre los números

**10. ¿Cómo distinguís el error del algoritmo del de la codificación?**
Siempre por separado. El error de discretización es la distancia entre el óptimo continuo y el mejor plan que permite la codificación.
El de optimización es lo que pierde el algoritmo frente a ese mejor plan. En nuestras ejecuciones el de optimización es 0 %: el error
que queda (1,6 %) es de la codificación.

**11. ¿Por qué no usar más bits por variable y ya está?**
Lo probamos: con 3 bits en todo (16 qubits) se pierde un 0,9 %, pero con 7 qubits más. Y más bits no siempre ayudan: con 3 bits en
las temperaturas la pérdida sube al 9,2 %, porque la nueva rejilla no contiene 355 °C. Poner la severidad en clásico da un 1,6 % con 9 qubits.

**12. ¿Qué probabilidad tiene QAOA de dar el mejor plan?**
Un 0,95 % tras entrenar en Classiq, unas cinco veces el azar (1 entre 512). Basta con unas 240 muestras para verlo con un 90 % de
seguridad. El problema es el entrenamiento: 11.000 shots.

**13. ¿Cuánto tarda cada cosa?**
La etapa 1 clásica con la fórmula: 0,3 segundos. En Classiq: la síntesis del circuito de 2 capas tardó 71 minutos, y el entrenamiento,
poco más de un minuto. Todo en simulador, sin hardware real.

### Sobre el futuro

**14. ¿Funcionaría en hardware real?**
QAOA de 9 qubits y ~4.000 puertas de dos qubits es pequeño en qubits pero profundo para el ruido actual. Grover, con ~40.000 puertas
por consulta, necesita corrección de errores. Por eso decimos "todavía no".

**15. ¿Escala a la refinería completa de Moeve (5 crudos, 3 tanques)?**
La idea sí: el enlace pasa a ser 9 números (3 por tanque) y la segunda etapa vuelve a ser un problema lineal, ya sin fórmula cerrada. La etapa 1
serían unos 50 qubits de decisiones. El límite real es representar en el circuito el valor del tanque, que salta en los límites de calidad.

**16. ¿Qué se puede usar ya, fuera del hackathon?**
La fórmula, en clásico: evalúa un plan entre 30 y 100 veces más rápido que el LP, lo que permite barrer miles de escenarios de
precios o valorar un cargamento de crudo al instante. Y el dato operativo: el hidrotratador rinde mejor a una intensidad intermedia que al máximo.
