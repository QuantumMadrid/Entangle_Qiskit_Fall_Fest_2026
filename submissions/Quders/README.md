# Reto 2: Optimización cuántica de una cartera con QAOA

Selección de una cartera de $K$ activos entre $N=6$ que equilibra rentabilidad y riesgo, formulada como problema QUBO y resuelta con el **Quantum Approximate Optimization Algorithm (QAOA)** en Qiskit. El resultado se compara con la solución exacta por fuerza bruta.

> Notebook principal: `Solucion_reto_2.ipynb`

---

## 1. El problema

Cada activo $i$ se representa con una variable binaria $x_i\in\{0,1\}$ (1 = lo incluimos en la cartera). Buscamos minimizar

$$
C(x)=q\sum_{i,j}\Sigma_{ij}x_ix_j-\sum_i\mu_i x_i+A\left(\sum_i x_i-K\right)^2
$$

- $\Sigma$: matriz de covarianzas (riesgo).
- $\mu$: rentabilidades esperadas.
- $q$: aversión al riesgo.
- $A$: peso de la penalización que fuerza $\sum_i x_i = K$.

**Parámetros usados:** $N=6$, $K=2$, $q=0.5$, $A=0.5$. Los vectores $\mu$ y $\Sigma$ están definidos en la primera celda de código del notebook.

## 2. Del coste clásico al Hamiltoniano

1. **QUBO.** Como $x_i^2=x_i$, el coste queda como
   $C(x)=\sum_i Q_i x_i+\sum_{i<j}Q_{ij}x_ix_j+c_0$, con

   $$Q_i=q\Sigma_{ii}-\mu_i+A(1-2K),\qquad Q_{ij}=2q\Sigma_{ij}+2A,\qquad c_0=AK^2 .$$

2. **Operadores de Pauli.** Se sustituye $x_i\to\frac{I-Z_i}{2}$, lo que da

   $$H_C=\text{offset}\cdot I+\sum_i h_iZ_i+\sum_{i<j}J_{ij}Z_iZ_j,$$

   $$h_i=-\frac{Q_i}{2}-\frac14\Big(\sum_{j>i}Q_{ij}+\sum_{j<i}Q_{ji}\Big),\qquad J_{ij}=\frac{Q_{ij}}{4},\qquad \text{offset}=c_0+\frac12\sum_iQ_i+\frac14\sum_{i<j}Q_{ij}.$$

3. **Propiedad clave.** $H_C$ es diagonal en la base computacional y $H_C|x\rangle=C(x)|x\rangle$. El *offset* solo añade una fase global, así que no entra en el circuito, pero se suma al comparar energías con costes clásicos.

El notebook **valida numéricamente** esta construcción: compara el coste clásico de las $2^6=64$ carteras con la diagonal de $H_C$ (más el offset). El error máximo es del orden de $10^{-15}$.

## 3. Método

| Paso | Descripción |
|---|---|
| Referencia exacta | Fuerza bruta sobre las 64 carteras; se toma la mejor con $\sum_i x_i=K$. |
| Circuito | `QAOAAnsatz` de Qiskit con $H_C$ como operador de coste y $p$ capas. |
| Evaluación | `StatevectorEstimator` (simulación exacta, sin ruido de muestreo) para calcular $\langle H_C\rangle$. |
| Optimización clásica | `scipy.optimize.minimize` con COBYLA, `maxiter=500`. |
| Métricas | Energía esperada, probabilidad de medir una cartera factible, probabilidad de medir la cartera óptima y estados más probables. |

Se prueban dos estrategias de inicialización de parámetros para $p\in\{1,\dots,12\}$:

1. **Aleatoria con varias semillas** (15, 42, 213) para $p\in\{1,3,8,12\}$, con parámetros en $[0,\pi]$.
2. **Transferencia de parámetros** (*warm start*): se parte de los parámetros óptimos de $p=1$ (semilla 42) y, para cada $p$ siguiente, se inicializa con los óptimos de $p-1$ repitiendo el último valor de cada bloque de parámetros.

## 4. Resultados

**Óptimo clásico (fuerza bruta):** cartera `[0 1 0 1 0 0]` (activos 2 y 4), con coste $C=-0.197$.

Referencias de un muestreo uniforme al azar: $P(\text{óptimo})=1/64\approx0.0156$ y $P(\text{factible})\approx0.234$.

### Inicialización aleatoria

| $p$ | Semilla | Energía | P(factible) | P(óptimo) |
|---|---|---|---|---|
| 1 | 42 | 0.116 | 0.554 | 0.038 |
| 3 | 213 | 0.080 | 0.804 | 0.053 |
| 8 | 213 | −0.131 | 0.978 | 0.064 |
| 12 | 213 | −0.106 | 0.940 | 0.102 |

(Se muestra la mejor semilla por profundidad en energía, salvo $p=12$, donde se muestra la de mayor P(óptimo). La tabla completa está en el notebook.)

### Transferencia de parámetros

| $p$ | Energía | P(factible) | P(óptimo) |
|---|---|---|---|
| 1 | 0.116 | 0.554 | 0.038 |
| 3 | −0.117 | 0.960 | 0.067 |
| 6 | −0.138 | 0.993 | 0.070 |
| 9 | −0.146 | 0.997 | 0.080 |
| 12 | −0.150 | 0.998 | 0.091 |

### Conclusiones

- Al aumentar $p$, la energía esperada baja de forma sostenida hacia el óptimo clásico ($-0.197$) y la probabilidad de medir una cartera factible pasa de ~55 % a más del 99 %.
- La probabilidad de la cartera óptima crece de 0.038 a 0.091, unas **6 veces el azar uniforme**. Con la transferencia de parámetros la cartera óptima es la más probable en **todos** los $p$ probados.
- La transferencia de parámetros da curvas mucho más suaves y estables que la inicialización aleatoria, donde el resultado depende de la semilla (por ejemplo, para $p=12$ la P(óptimo) va de 0.039 a 0.102 según la semilla).

### Limitaciones

- Con $N=6$ la fuerza bruta es trivial; el objetivo es validar la formulación y el comportamiento de QAOA, no demostrar ventaja cuántica.
- COBYLA agota las 500 iteraciones en casi todas las ejecuciones ($p\geq2$), así que los valores de energía y probabilidad todavía podrían mejorar con más iteraciones.
- La semilla 42 en $p=1$ se eligió tras probar varias, por lo que ese punto de partida está seleccionado a posteriori.
- La estrategia de transferencia se ejecuta una sola vez por $p$, por eso no hay desviaciones típicas en esa serie.
- Todo es simulación exacta con vector de estado, sin ruido ni hardware real.

## 5. Estructura del notebook

1. Derivación teórica del Hamiltoniano de coste.
2. Construcción de $H_C$ con `SparsePauliOp`.
3. Solución exacta por fuerza bruta.
4. Validación del Hamiltoniano frente al coste clásico.
5. Función `run_qaoa` y primera ejecución con $p=1$.
6. Barrido en $p$ con inicialización aleatoria y con transferencia de parámetros.
7. Gráficas: energía esperada vs. $p$, probabilidad del óptimo vs. $p$ y barras de los 6 estados más probables.

## 6. Cómo ejecutarlo

Requisitos: Python 3.10 o superior.

```bash
pip install numpy scipy matplotlib pandas qiskit jupyter
jupyter notebook Solucion_reto_2.ipynb
```

Ejecuta las celdas en orden. Todo se simula en local y el cálculo completo tarda del orden de minutos.

## 7. Convenciones

- **Orden de bits:** el bit $i$ del índice del estado corresponde a $x_i$ (little-endian, como en Qiskit). Las cadenas de Pauli se construyen invirtiendo el orden (`"".join(reversed(pauli))`), y los *bitstrings* mostrados en las gráficas se invierten para leerse como $x_0x_1\dots x_5$.
- Los activos se numeran desde 1 en el enunciado (Activo 1…6) y desde 0 en el código.

