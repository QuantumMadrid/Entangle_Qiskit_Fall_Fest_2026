# Level 2 · Instancia `intermediate` (crudos A y C, dos CDU y el HDS no lineal)

El reto propone dos vías para el Level 2, y hay un cuaderno para cada una:

| Cuaderno | Vía | Qué hace |
|---|---|---|
| [Level2_A_via_discreta_grover.ipynb](Level2_A_via_discreta_grover.ipynb) | **2a · todo discreto** | 17 → 15 qubits (importación analítica), Grover / Dürr-Høyer, escalado, recursos en Classiq y el HDS compilado en tablas dentro del circuito |
| [Level2_B_via_mixta_formula.ipynb](Level2_B_via_mixta_formula.ipynb) | **2b · mixed-integer** | La refinería en dos etapas unidas por el estado del tanque: la etapa 2 es una **fórmula exacta**, y la etapa 1 son **9 qubits** con QAOA en Classiq. Termina con la comparación de las dos vías, el escalado de los Levels 1 y 2 y la tabla de resultados |

La idea de la vía 2b está explicada para cualquier lector en [IDEA.md](IDEA.md).

## Resultados principales

| Método | Qubits | Mejor plan (comprobado con `refinery`) | Pérdida frente al óptimo continuo (22.584,77 kEUR) | Consultas al óptimo (90 %) |
|---|---|---|---|---|
| 2a · Grover / Dürr-Høyer | 15 | 20.375,43 kEUR | 9,8 % | 611 llamadas al oráculo |
| 2b oficial · QAOA (11 q + LP) | 11 | 20.612,12 kEUR | 8,7 % | 15.418 shots |
| **2b con la fórmula · QAOA (9 q + severidad clásica)** | **9** | **22.226,07 kEUR** | **1,6 %** | 11.242 shots |

- **La fórmula de la etapa 2** coincide con el LP oficial en los 2.048 modos (error de $10^{-11}$ kEUR) y es unas 67 veces más rápida.
- **Hallazgo:** casi toda la pérdida de la codificación oficial venía de la severidad del HDS. Su mejor valor, $z \approx 0{,}68$,
  no está entre {0; 0,5; 1}. Tratarla como continua ahorra 2 qubits y reduce la pérdida a la quinta parte.
- **Grover** mantiene el escalado $\sqrt N$ también con el HDS, pero cada oráculo cuesta decenas de miles de puertas.
- **La unidad no lineal:** probamos las tres opciones del reto. (a) Aritmética coherente: solo cabe para las capacidades.
  (b) Tablas compiladas del HDS: 0 errores, 26 qubits. (c) Evaluación clásica: el mejor plan con menos qubits.

## Estructura

```
Level_2/
├── Level2_A_via_discreta_grover.ipynb   cuaderno de la vía 2a
├── Level2_B_via_mixta_formula.ipynb     cuaderno de la vía 2b y comparación final
├── IDEA.md                              la idea de la vía 2b, explicada
├── library/                             todo el código; los cuadernos solo lo usan
│   ├── common.py      rutas, evaluador oficial, Classiq y caché
│   ├── formula.py     la fórmula W(M, S, C, z) y los 512 modos de la etapa 1
│   ├── baselines.py   enumeración, búsqueda aleatoria, simulated annealing
│   ├── qaoa.py        simulación exacta, CVaR, polinomio de coste, modelo y entrenamiento en Classiq
│   └── track_2a.py    modelo de 15 qubits, Dürr-Høyer, oráculos de Grover, HDS compilado
└── results/
    ├── A_*, B_*, tabla_resultados_level2.csv   salidas de los cuadernos
    ├── circuitos/     programas cuánticos .qprog (se pueden abrir en la web de Classiq)
    └── cache/         resultados de las ejecuciones reales en Classiq
```

## Cómo ejecutarlo

Desde la carpeta `Level_2/`, con Python 3.10–3.13 y las dependencias del reto
(`pip install classiq numpy scipy pandas matplotlib`):

1. Abrir y ejecutar **primero la Parte A** y después la **Parte B**, porque B usa una tabla que genera A.
2. Por defecto `RUN_CLASSIQ = False`. Las secciones de Classiq cargan las ejecuciones reales guardadas en `results/cache/`,
   y cada cuaderno se ejecuta entero en uno o dos minutos.
3. Con `RUN_CLASSIQ = True` se vuelven a sintetizar y ejecutar los circuitos. Requiere sesión de Classiq
   (`python -c "import classiq; classiq.authenticate()"`) y puede tardar más de una hora: la síntesis del QAOA con p = 2
   tardó 71 minutos.

Los cuadernos usan el evaluador oficial `refinery.py` y los datos de `data/`, en la raíz del repositorio.

## Atajos declarados (lo exige el reto)
- El oráculo de Grover de la sección 4 de la Parte A es una **tabla de fases** construida evaluando todos los planes.
- Las tablas del HDS compilado (Parte A, sección 5) se construyen evaluando los 1.024 modos.
- El coste de QAOA de la Parte B (512 valores) se calcula con la fórmula antes de construir el circuito. La severidad del HDS
  se decide fuera del circuito.
- La parte que escala de forma coherente es el cálculo del estado del tanque dentro del circuito (Parte B, sección 8).
