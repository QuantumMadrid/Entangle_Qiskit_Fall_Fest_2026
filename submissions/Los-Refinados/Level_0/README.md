# Level 0 · Baselines clásicos

> **En una frase:** antes de usar un ordenador cuántico necesitamos saber **cuál es la respuesta correcta** y **cuánto le cuesta a un ordenador normal encontrarla**. Este nivel construye esa vara de medir.

## Resumen ejecutivo

| Lo que pide el reto | Nuestro resultado |
|---|---|
| **Óptimo discreto** (el mejor de los 16.384 planes) | **16.892,3 kEUR**: un único plan óptimo, `11 01 01 00 01 00 11` |
| **Planes factibles** (que cumplen todas las reglas) | **3.184 de 16.384** (19,4 %) |
| **Óptimo continuo** (cota superior, sin limitar los valores) | **19.195,9 kEUR** |
| **Gap de discretización** | **12,0 %**: 2,9 % por discretizar el reparto + 9,1 % por discretizar los crudos y las temperaturas |
| **Heurística**: evaluaciones para encontrar el óptimo con ≥ 90 % de probabilidad | **491** con *simulated annealing* (frente a 14.698 de la enumeración y 37.714 de la búsqueda aleatoria) |
| **Escalado** (evaluaciones ∝ N^pendiente) | enumeración 1,00 · búsqueda aleatoria 1,01 · *simulated annealing* 0,40 |

Todos los planes y márgenes están comprobados con `refinery.evaluate`.

---

## 1. El problema, explicado desde cero

### 1.1 Qué hace una refinería
Una refinería **compra petróleo crudo y lo convierte en productos** que vende: gasolina, queroseno, diésel… El crudo es una mezcla de miles de sustancias. Cada una hierve a una temperatura distinta, así que se separan **calentando** el crudo en una torre de destilación (la **CDU**). Lo ligero sale por arriba, lo pesado (el **residuo**) se queda abajo, y en medio sale el **diésel** (que el reto llama **ADO**).

En nuestro caso pequeño (`easy`) hay:
- **2 crudos**: A (caro, 485 EUR/t, limpio) y C (barato, 425 EUR/t, con mucho azufre).
- **1 torre** con capacidad de 300 kt al mes (kt = miles de toneladas).
- **2 diésels a la venta**: Premium (700 EUR/t, muy exigente) y Standard (620 EUR/t).

### 1.2 Las reglas de calidad (especificaciones)
El diésel no se puede vender de cualquier manera. Tiene que cumplir:

| Producto | Azufre máximo | Cetano mínimo* | Ventas máximas |
|---|---|---|---|
| Premium | 0,07 % | 55 | 140 kt |
| Standard | 0,25 % | 49 | 180 kt |

\* El **cetano** mide lo bien que arranca el diésel en el motor: más es mejor. El **azufre** contamina: menos es mejor.

Un dato que condiciona todo: **ningún crudo da cetano 55 por sí solo** (el mejor llega a unos 53,7). Para hacer Premium hay que **comprar un componente importado** muy limpio (cetano 62, azufre 0,01 %) y mezclarlo. Ese componente cuesta 695 EUR/t y el Premium se vende a 700 EUR/t, así que casi no deja beneficio por sí mismo. Su valor está en que **"limpia" la mezcla**.

### 1.3 Las decisiones (7 en total)
1. **Cuánto crudo A** comprar.
2. **Cuánto crudo C** comprar.
3. **Temperatura de corte de A** (345–375 °C).
4. **Temperatura de corte de C.** Subir la temperatura manda una franja extra del crudo (el *swing cut*, el 5 %) al diésel en lugar de al residuo. Sale **más diésel** (que vale 620–700 EUR/t en vez de 320), pero **más sucio**.
5. **Qué parte del diésel va al Premium.**
6. **Qué parte va al hidrocraqueador** (una salida sin requisitos de calidad, pagada a 500 EUR/t). El resto va al Standard.
7. **Cuánto componente importado** comprar.

### 1.4 Por qué es difícil: el tanque compartido
Todo el diésel de los dos crudos cae en **un solo tanque** (el *pool*) y se mezcla. Lo que sale del tanque tiene la misma calidad vaya donde vaya. Si metes mucho crudo C, **todo** el diésel se ensucia, también el que querías para Premium.

En lenguaje matemático, la calidad del tanque **depende de las decisiones** (crudos, temperaturas), y además se **multiplica por otras decisiones** (cuánto mandas a cada producto). Un problema con productos de decisiones es **no convexo**: puede tener varios "valles" donde un método sencillo se queda atascado.

### 1.5 El objetivo
**Maximizar el margen**: lo que ingresas vendiendo, menos lo que pagas por el crudo, la importación y el uso de la torre. Se mide en kEUR (miles de euros) por cada 30 días.

---

## 2. De decisiones a bits (la codificación)

Un ordenador cuántico trabaja con **qubits**, y cada uno al medirlo da 0 o 1. Para que pueda explorar planes, cada plan tiene que ser una **cadena de bits**. Por eso cada decisión se limita a **4 valores** (2 bits):

| Decisión | `00` | `01` | `10` | `11` |
|---|---|---|---|---|
| Crudo A (kt) | 0 | 60 | 120 | 180 |
| Crudo C (kt) | 0 | 80 | 160 | 240 |
| Temperatura de corte A y C (°C) | 345 | 355 | 365 | 375 |
| Parte del tanque al Premium | 0 | 1/6 | 1/3 | 1/2 |
| Parte del tanque al hidrocraqueador | 0 | 1/6 | 1/3 | 1/2 |
| Importación (kt) | 0 | 15 | 30 | 45 |

7 decisiones × 2 bits = **14 bits**, que dan 2¹⁴ = **16.384 planes posibles**. Por ejemplo, el plan óptimo `11 01 01 00 01 00 11` se lee así:

> 180 kt de A · 80 kt de C · A a 355 °C · C a 345 °C · 1/6 al Premium · nada al hidrocraqueador (el resto, 5/6, al Standard) · 45 kt importados.

Esta simplificación tiene un precio: **el mejor plan de verdad puede caer entre dos valores permitidos**. Ese precio es el **error de discretización** (sección 4).

---

## 3. Lo que hemos hecho: tres partes

### Parte A · Probar todos los planes (enumeración exhaustiva)
**Qué es:** evaluar los 16.384 planes uno a uno con el evaluador oficial y quedarse con el mejor que cumple todas las reglas.
**Por qué:** es la única forma de **saber con certeza** cuál es el óptimo. Con 14 bits tarda menos de un segundo. Con 60 bits tardaría más que la edad del universo: es la **explosión combinatoria**, el motivo por el que se buscan métodos más listos.

**Resultados**

| Tamaño | Planes | Factibles | Óptimos | Óptimo (kEUR) |
|---|---|---|---|---|
| N = 2¹⁰ (sin importación ni hidrocraqueador) | 1.024 | 115 (11,2 %) | 1 | 15.778,0 |
| N = 2¹² (sin importación) | 4.096 | 460 (11,2 %) | 1 | 15.778,0 |
| **N = 2¹⁴ (completo)** | **16.384** | **3.184 (19,4 %)** | **1** | **16.892,3** |

Los tamaños pequeños se obtienen **fijando variables a su primer valor** (`00`). Los usamos para medir cómo crece el esfuerzo con el tamaño (Parte C). Sin importación no se puede fabricar Premium (por el cetano), y por eso 2¹⁰ y 2¹² tienen el mismo óptimo.

![Paisaje de márgenes](results/fig4_paisaje.png)

**Cómo leer esta gráfica:** cada barra cuenta cuántos planes tienen ese margen. En **gris** los que incumplen alguna regla y en **azul** los que cumplen. **Los planes más rentables (a la derecha) son todos infactibles**: si ignoráramos las reglas, el "mejor" plan daría 38.439 kEUR, más del doble. Esto anticipa el gran reto del Level 1: un algoritmo que no vigile bien las reglas se irá directo a planes prohibidos.

![Mapa por crudos](results/fig5_mapa_crudos.png)

**Cómo leer este mapa:** cada casilla es una combinación de compra de crudos, con el mejor margen factible que se puede conseguir con ella. El óptimo (★) compra todo el crudo A disponible y un poco de C. **Con mucho crudo C no hay ningún plan factible**. No es porque sea imposible físicamente, sino porque **la codificación solo permite mandar como mucho la mitad del tanque al hidrocraqueador**. La otra mitad tiene que ir a diésel y, con tanto azufre, no cumple. Lo comprobamos: sin esa limitación (con un reparto continuo), el modo A = 120, C = 160 es factible y da 12.509 kEUR. Es un ejemplo de cómo **la codificación no solo redondea: también puede prohibir zonas enteras del problema**.

### Parte B · Quitar la limitación de 4 valores (óptimo continuo)
**Qué es:** resolver el mismo problema dejando que cada decisión tome **cualquier valor** (por ejemplo 116,2 kt de crudo C).
**Por qué:** los 16.384 planes discretos están incluidos en el espacio continuo, así que el óptimo continuo es **igual o mejor**. Es un **techo** (cota superior) que ningún método de 14 bits puede superar, y la diferencia mide cuánto perdemos por codificar.

Lo hicimos en **tres escalones**, cada uno con más libertad que el anterior, para ver **dónde** se pierde el dinero:

1. **Discreto:** todo en 4 valores (Parte A).
2. **Mixed-integer:** crudos y temperaturas en 4 valores (256 combinaciones, llamadas **modos**). El reparto del tanque y la importación quedan libres. Con el modo fijado, el tanque ya tiene una cantidad y una calidad conocidas, y el reparto óptimo es un **problema lineal (LP)**: un tipo de problema "recto" que se resuelve de forma **exacta** en milisegundos. Resolvimos 256 LPs.
3. **Continuo:** todo libre. Como el problema no es convexo, combinamos tres técnicas:
   - una **malla** (49.368 puntos, como un papel cuadriculado) para encontrar la zona buena,
   - un **refinado local** (Nelder-Mead) desde los 15 mejores puntos,
   - un **optimizador global** independiente (Differential Evolution).

   **Los dos últimos llegan exactamente al mismo plan**, y esa coincidencia es la que nos da confianza.

![Tres escalones](results/fig1_escalones.png)

| | Discreto | Mixed-integer | **Continuo** |
|---|---|---|---|
| Margen (kEUR) | 16.892,3 | 17.444,3 | **19.195,9** |
| Crudo A / C (kt) | 180 / 80 | 180 / 80 | 180 / **116,2** |
| Temperatura de corte A / C | 355 / 345 °C | 355 / 345 °C | **345 / 345 °C** |
| Tanque → Premium / Standard | 16,7 % / 83,3 % | 26,5 % / 73,5 % | 23,0 % / 77,0 % |
| Importación | 45 kt | 50 kt | 50 kt |
| Azufre Standard / Premium | 0,239 % / 0,055 % | 0,239 % / 0,070 % | **0,250 % / 0,070 %** |

**Lo que aprendemos:**
- **El óptimo continuo apura las reglas al milímetro.** Los dos azufres quedan exactamente en el límite. El discreto no puede hacerlo porque va a saltos, y deja un margen de seguridad sin aprovechar.
- **La mayor pérdida (9,1 %) viene de la cantidad de crudo C.** Lo ideal son 116 kt, pero el discreto solo ofrece 80 o 160 (y 180 + 160 supera la capacidad de la torre).
- **Con libertad total, la estrategia cambia.** El discreto "gasta" el margen de azufre subiendo la temperatura de A. El continuo lo gasta **comprando más crudo C barato**, que resulta más rentable. No es el mismo plan un poco mejor: es **otra forma de operar**.

### Parte C · ¿Cuánto le cuesta a un método "listo" encontrar el óptimo?
**La métrica:** el número de **evaluaciones** (veces que el método pregunta "¿cuánto vale este plan?") hasta que evalúa el óptimo. Como los métodos tienen azar, repetimos cientos de veces y damos el número con el que **el 90 % de las ejecuciones** lo ha encontrado. Es la misma métrica que usaremos con los métodos cuánticos: llamadas al oráculo en Grover, *shots* en QAOA.

**Los tres métodos**

1. **Enumeración en orden aleatorio:** probar todos los planes, uno tras otro, sin repetir. Teoría: el 90 % de las veces encuentra el óptimo antes de 0,9·N evaluaciones.
2. **Búsqueda aleatoria:** elegir planes al azar (pueden repetirse). Teoría: hacen falta ln(10)·N ≈ 2,3·N evaluaciones.
3. **Simulated annealing (recocido simulado):** imita cómo se enfría un metal.
   - Empieza en un plan al azar y propone cambiar **una** decisión un paso arriba o abajo.
   - Si el nuevo plan es mejor, se mueve. Si es peor, **a veces** también se mueve (al principio con frecuencia, al final casi nunca), para no quedarse atascado en un valle.
   - Para tratar las reglas usamos una **penalización**: puntuación = −margen + λ × (cuánto incumple). Así, un plan infactible "parece" peor de lo que es su margen.
   - Si una ejecución termina sin encontrar el óptimo, **vuelve a empezar** y las evaluaciones se siguen sumando.

![Curvas de éxito](results/fig2_curvas_exito.png)

**Cómo leer esta gráfica:** el eje horizontal es el esfuerzo (evaluaciones) y el vertical la probabilidad de haber encontrado ya el óptimo. Cuanto más a la izquierda suba la curva, mejor. El punto sobre la línea del 90 % es el número que pide el reto.

| N | Enumeración (teoría 0,9·N) | Búsqueda aleatoria (teoría 2,3·N) | Simulated annealing |
|---|---|---|---|
| 2¹⁰ = 1.024 | 919 (922) | 2.275 (2.358) | **161** |
| 2¹² = 4.096 | 3.666 (3.686) | 9.502 (9.431) | **408** |
| 2¹⁴ = 16.384 | 14.698 (14.746) | 37.714 (37.726) | **491** |

Los métodos aleatorios coinciden con su teoría con menos de un 4 % de diferencia, lo que valida el procedimiento de medida.

![Escalado](results/fig3_escalado.png)

**Escalado:** en ejes logarítmicos, la **pendiente** dice cómo crece el esfuerzo con el tamaño. Pendiente 1 significa que, si duplicas N, duplicas el esfuerzo. Pendiente 0,5 significa que si cuadruplicas N, solo lo duplicas.
- Enumeración y búsqueda aleatoria: **pendiente ≈ 1**, lo esperado en una búsqueda "a ciegas".
- Simulated annealing: **pendiente ≈ 0,40**. Aprovecha que **planes parecidos tienen márgenes parecidos**, y no busca a ciegas.
- La línea discontinua es la **referencia teórica de Grover**, (π/4)·√N (pendiente 0,5). **No es una medida todavía**: es lo que intentaremos comparar en el Level 1.

---

## 4. Los dos tipos de error (clave para todos los niveles)

Cuando un método devuelve un plan, la distancia a "lo mejor posible" se compone de **dos errores distintos**, que mantenemos separados:

```
    óptimo continuo   19.195,9   ← lo mejor que permite la física del problema
          │
          │  ERROR DE DISCRETIZACIÓN  (12,0 %)
          │  culpa de la CODIFICACIÓN: usar solo 4 valores por decisión.
          │  Ningún algoritmo lo puede arreglar; solo más bits o variables continuas.
          ▼
    óptimo discreto   16.892,3   ← lo mejor que se puede representar con 14 bits
          │
          │  ERROR DE OPTIMIZACIÓN
          │  culpa del ALGORITMO: no haber encontrado el mejor bitstring.
          ▼
    plan del método
```

| | Error de discretización | Error de optimización |
|---|---|---|
| Lo causa | la codificación | el algoritmo |
| Cómo se reduce | más bits por variable, o resolver parte del problema de forma continua (LP) | más evaluaciones, *shots* o capas, mejores parámetros |
| En el Level 0 | 12,0 % (2,9 % reparto + 9,1 % modo) | 0 % en la enumeración (exacta); 0 % en SA cuando encuentra el óptimo |

**Consecuencia para el Level 1:** si un algoritmo cuántico de 14 qubits encuentra el plan de 16.892,3 kEUR, lo ha hecho **perfecto**. El 12 % que le separa del continuo no es culpa suya. La versión *mixed-integer* (8 qubits + LP) parte con ventaja: su techo es 17.444,3, solo un 9,1 % por debajo del continuo.

---

## 5. Tabla de resultados (formato del reto)

Óptimo discreto de referencia: 16.892,3 kEUR. Óptimo continuo: 19.195,9 kEUR.

| Nivel, método | Mejor plan (bits) | Margen (kEUR), factible | Gap vs discreto | Gap vs continuo | P(factible), P(óptimo) | Consultas (90 %) | LP calls | Width / depth / 2q |
|---|---|---|---|---|---|---|---|---|
| 0, enumeración exhaustiva | `11010100010011` | 16.892,3 ✔ | 0 % | 12,0 % | 19,4 %, 0,006 % (1/16.384)¹ | 16.384 (certifica el óptimo) | 0 | — (clásico) |
| 0, enumeración en orden aleatorio | `11010100010011` | 16.892,3 ✔ | 0 % | 12,0 % | 19,4 %, 0,006 %¹ | 14.698 | 0 | — |
| 0, búsqueda aleatoria | `11010100010011` | 16.892,3 ✔ | 0 % | 12,0 % | 19,4 %, 0,006 %¹ | 37.714 | 0 | — |
| 0, simulated annealing | `11010100010011` | 16.892,3 ✔ | 0 % | 12,0 % | — ² | **491** (+ 1,15 M de ajuste³) | 0 | — |
| 0, mixed-integer exhaustivo (256 LPs) | modo `11010100` + LP | 17.444,3 ✔ | −3,3 % (mejor) | 9,1 % | — | 256 modos | 256 | — |
| 0, continuo (malla + local + global) | — (continuo) | 19.195,9 ✔ | −13,6 % (mejor) | 0 % | — | — | 89.543 | — |

¹ Proporción de planes factibles y óptimos en una muestra uniforme: es lo que obtendría un "método" que mide sin aprender. Es la línea base contra la que comparar la muestra final de QAOA.
² SA no produce una muestra de planes, sino una trayectoria. Su métrica es la tasa de éxito: 90 % con 491 evaluaciones.
³ Ver la nota de honestidad 3.

---

## 6. Notas de honestidad (qué es real y qué es atajo)

1. **Tabla precalculada.** Para que la Parte C fuera rápida, evaluamos cada plan una vez y guardamos el resultado. **Cada consulta a la tabla cuenta como una evaluación**, aunque repita un plan, así que la métrica no cambia. A gran escala no existiría esa tabla.
2. **"Encontrar" no es "saber que lo has encontrado".** Contamos el momento en que SA **evalúa** el óptimo, pero SA no sabe que es el óptimo. Solo la enumeración exhaustiva lo **certifica**. Esto vale igual para los métodos cuánticos.
3. **Ajuste justo de SA.** Probamos 18 configuraciones (longitud, penalización, temperatura) con un conjunto de semillas, y medimos el resultado final con **semillas nuevas**, para no elegir la configuración a medida de los datos. El ajuste costó 0,39 M / 0,60 M / 1,15 M de evaluaciones (para 2¹⁰ / 2¹² / 2¹⁴). En la tabla lo mostramos aparte, porque en la práctica se ajusta una vez y se reutiliza.
4. **La pendiente de SA (0,40) sale de solo 3 puntos.** Además, 2¹⁰ y 2¹² tienen el mismo óptimo. Es una tendencia medida en este problema, **no una ley**. Un problema con otra estructura podría dar otra pendiente.
5. **El óptimo continuo es numérico, no certificado.** Lo respaldan una malla, un multistart local y un optimizador global que coinciden, pero ninguno garantiza el óptimo global en un problema no convexo. Un *solver* global (por ejemplo BARON o Gurobi no convexo) lo certificaría. Es uno de los *Go further*.

---

## 7. Qué significa esto para el Level 1 (cuántico)

- **La vara de medir:** el método cuántico debe encontrar `11010100010011` (16.892,3 kEUR). Lo comparamos en consultas con **491 (SA)**, **14.698 (enumeración)** y **37.714 (aleatoria)**.
- **La referencia teórica de Grover** a N = 2¹⁴ es del orden de (π/4)·√N ≈ 100 llamadas al oráculo, si se supiera cuántas soluciones buscar. Dürr-Høyer, que no lo sabe, necesita varias veces más. Además, una llamada al oráculo cuántico es **mucho más cara** que una evaluación clásica (7 µs). El Level 1 tiene que poner eso en la balanza con honestidad.
- **El peligro está en las reglas:** los planes más rentables son infactibles (figura 4). La forma de imponer las especificaciones en el circuito decidirá si el método cuántico funciona.
- **Línea base de muestreo:** una muestra uniforme tiene 19,4 % de planes factibles y 0,006 % de óptimos. Una QAOA útil debe mejorar mucho esas proporciones.

---

## 8. Cómo reproducirlo

Requisitos: Python 3.10–3.13 con `numpy scipy pandas matplotlib`. En Windows se usa `py`. Desde esta carpeta:

```powershell
py parte_a_enumeracion.py      # < 1 s    -> results/enumeracion_*.csv, resumen_enumeracion.csv
py parte_b_continuo.py         # ~3 min   -> results/mixed_integer_256_modos.csv, resumen_continuo.csv
py parte_c_heuristicas.py      # ~1 min   -> results/heuristicas.csv, sa_ajuste.csv, curvas_exito.json, pendientes.json
py graficas.py                 # segundos -> results/fig1..fig5.png
```

Todos los resultados son deterministas: semillas fijas.

| Archivo | Contenido |
|---|---|
| [common.py](common.py) | Carga la instancia, tamaños N = 2¹⁰/2¹²/2¹⁴, generación de bitstrings, contador de evaluaciones |
| [parte_a_enumeracion.py](parte_a_enumeracion.py) | Óptimo discreto exacto y recuento de factibles |
| [parte_b_continuo.py](parte_b_continuo.py) | Mixed-integer (256 LPs), malla, refinado local y global, gaps |
| [parte_c_heuristicas.py](parte_c_heuristicas.py) | Enumeración aleatoria, búsqueda aleatoria, simulated annealing, escalado |
| [graficas.py](graficas.py) | Las cinco figuras |
| `results/` | Todas las tablas y figuras |

---

## Glosario rápido

- **Plan:** una elección concreta de las 7 decisiones.
- **Factible:** que cumple todas las reglas (calidad, capacidad, disponibilidad, ventas).
- **Óptimo:** el plan factible con más margen.
- **Discreto / continuo:** decisiones con pocos valores posibles / con cualquier valor dentro de un rango.
- **LP (programa lineal):** problema de optimización con objetivo y reglas "rectos". Se resuelve de forma exacta y rápida.
- **No convexo:** con varios "valles". Un método local puede quedarse en uno que no es el mejor.
- **Heurística:** método que busca buenas soluciones sin garantizar el óptimo.
- **Gap:** diferencia relativa entre dos márgenes.
- **Consultas / evaluaciones:** cuántas veces un método pregunta "¿cuánto vale este plan?". Es la moneda común para comparar métodos clásicos y cuánticos.
- **kt / kEUR:** miles de toneladas / miles de euros.
