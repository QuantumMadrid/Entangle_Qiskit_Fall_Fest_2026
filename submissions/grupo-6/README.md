# Grupo 6 · Qiskiteros: selección de cartera con QAOA

Solución del **reto 2 del Qiskit Fall Fest 2026**: de un conjunto de acciones, elegir exactamente **K** buscando mucha rentabilidad y poco riesgo, usando algoritmos cuánticos. Hemos resuelto los niveles **Beginner** e **Intermediate** con **datos reales de bolsa**, comparando siempre con la solución exacta (fuerza bruta) y con métodos clásicos.

Cada acción es un qubit ($x_i = 1$ si se elige) y buscamos la cartera que minimiza

$$f(x) = \underbrace{q\,x^T\Sigma x}_{\text{riesgo}} - \underbrace{\mu^T x}_{\text{rentabilidad}} \qquad\text{con}\qquad \textstyle\sum_i x_i = K,$$

donde $\mu$ y $\Sigma$ se estiman con precios mensuales reales.

Resumen en diapositivas: [`slides.pdf`](slides.pdf).

## Qué hemos hecho

### 1. Beginner: QAOA con penalización · [`beginner_solution.ipynb`](notebooks/beginner_solution.ipynb)

Elegimos 3 de 6 acciones (Apple, JPMorgan, J&J, Exxon, Coca-Cola y oro) con 5 años de precios. QAOA no entiende reglas, así que la condición "elegir 3" se añade como una multa, $\lambda(\sum_i x_i - K)^2$.

- **Capas ($p$):** la calidad media de las carteras válidas sube de 0.64 (azar) a **0.82 con $p = 2$**, y después apenas mejora.
- **Multa ($\lambda$):** más multa da más carteras válidas (del 45 % al 97 %), pero peores (de 0.81 a 0.63, el nivel del azar). El mejor equilibrio está entre **1.1 y 2 veces el umbral** mínimo.
- **Ruido:** con el ruido de un chip IBM simulado, $p = 1$ funciona mejor que $p = 2$, porque cada capa añade errores ([`ruido_minimo.ipynb`](notebooks/ruido_minimo.ipynb)). [`QAOA_ruido.ipynb`](notebooks/QAOA_ruido.ipynb) repite los experimentos de $p$ y $\lambda$ con ruido (`FakeGuadalupeV2`) sobre un dataset sintético, con un mapa de calor del rendimiento y el efecto del número de shots.

### 2. Intermediate: QAOA que respeta la restricción · [`intermediate_solution.ipynb`](notebooks/intermediate_solution.ipynb)

Escalamos a **12–16 qubits** (hasta 12 870 carteras válidas) y comparamos varias estrategias en 6 instancias de test con datos de un periodo posterior al de entrenamiento.

- **Mixer XY con estado de Dicke:** el circuito solo puede generar carteras con K acciones. Da un **100 % de carteras válidas**, multiplica por 18–270 la probabilidad de acertar la óptima frente al azar y elimina el ajuste de $\lambda$.
- **Ángulos aprendidos y transferidos (nuestra elección):** los ángulos se entrenan una vez y se reutilizan en problemas nuevos sin volver a optimizar. Conservan el 70–106 % de la mejora, incluso en un tamaño que no se vio en el entrenamiento.
- **Comparación honesta:** a este tamaño, el método clásico (greedy + búsqueda local) sigue encontrando siempre la óptima con muy pocas evaluaciones.

### 3. Intermediate, ruta QML: máquina de Born · [`intermediate_qml_born.ipynb`](notebooks/intermediate_qml_born.ipynb)

Un modelo generativo cuántico que también produce solo carteras válidas y se compila sin SWAPs en hardware IBM. Con suficientes capas concentra el **98–99 % de la probabilidad en la cartera óptima**, pero entrenarlo cuesta unos $10^9$ disparos por problema y no se transfiere a otros problemas. Explicación detallada en [`docs/maquina_de_born.pdf`](docs/maquina_de_born.pdf).

### 4. Ejecución en un ordenador cuántico real · [`ibm_sim.py`](ibm_sim.py)

Enviamos un circuito de 12 qubits con el diseño de la máquina de Born al chip **`ibm_fez`** de IBM (144 puertas de dos qubits, sin SWAPs). El ruido hace que solo el 57 % de las medidas tengan K = 4 (el ideal es el 100 %). Como el circuito ideal nunca cambia K, descartar esas medidas reduce a la mitad la distancia a la distribución ideal. Resultado en [`results/ibm/`](results/ibm/).

### 5. Demo web · [`backend/`](backend/) y [`web/`](web/)

Un asesor de carteras: partiendo de las acciones que tienes, recomienda hasta 3 cambios (vender una y comprar otra) con QAOA, y lo compara con la recomendación clásica. Usa las 25 mayores empresas del MSCI World entre 2012 y 2017.

## Estructura

| Ruta | Contenido |
|---|---|
| [`slides.pdf`](slides.pdf) | Presentación del proyecto |
| `notebooks/` | Las soluciones (Beginner, Intermediate, máquina de Born, ruido) |
| `src/quantum/` | Datos, Hamiltoniano, simulador QAOA rápido (verificado contra Qiskit), mixer XY y máquina de Born |
| `ibm_sim.py`, `results/ibm/` | Ejecución en `ibm_fez` y su resultado |
| `results/*.json` | Resultados guardados de los notebooks intermedios (evitan horas de cálculo) |
| `backend/`, `web/`, `run.sh` | Demo web (FastAPI + Vite) |
| `data/` | Dataset sintético de prueba y datos de la web |

## Cómo ejecutarlo

Requiere [uv](https://docs.astral.sh/uv/) y Python ≥ 3.13.

```bash
uv sync                                                    # dependencias
uv run python -m quantum.portfolio_data_yfinance --download  # descarga los precios (no se incluyen)
uv run --with jupyter jupyter lab                          # notebooks
./run.sh                                                   # demo web (necesita Node.js 18+)
```

Los notebooks ya incluyen sus resultados. Los precios se descargan de Yahoo Finance hasta octubre de 2026, que son los datos usados. Si Yahoo ha corregido algún dato, los números pueden variar ligeramente. Para ejecutar en IBM: `API_KEY=<tu clave>` en un fichero `.env` y `uv run python ibm_sim.py direct`.

## Créditos, datos y uso de IA

- **Punto de partida:** el tutorial *Combinatorial Optimization with QAOA: Max-Cut* de Benjamin Tirado (BasQ Qiskit Fall Fest 2026, código bajo Apache 2.0).
- **Datos:** precios mensuales de Yahoo Finance, obtenidos con [`yfinance`](https://github.com/ranaroussi/yfinance). Los de la parte cuántica no se incluyen y se descargan con el comando anterior. La demo web incluye estadísticas y precios derivados de un proxy del MSCI World top-25 (2012–2017), construido con el ranking de [marketcapranked.com](https://marketcapranked.com/rankings/2012/) y precios de Yahoo Finance.
- **Librerías:** Qiskit, Qiskit Aer, Qiskit IBM Runtime, NumPy y SciPy; `ibm_sim.py` incluye además una versión con el SDK de Classiq.
- **Uso de IA:** parte del código, los notebooks y la documentación se han desarrollado con ayuda de **Claude Code** (Anthropic) como asistente de programación.
- **Licencia:** Apache-2.0, según las bases del evento.
