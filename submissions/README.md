# FS_HUBO · Selección de variables diagnósticas con un Hamiltoniano HUBO, QAOA y VQE

Proyecto del equipo para el **challenge de QAOA del Qiskit Fall Fest 2026**.

**La idea.** Elegir un panel de $K$ pruebas médicas que juntas informen lo máximo posible sobre un
diagnóstico. La información mutua de cada variable, de cada pareja y de cada tripleta con el
diagnóstico define un Hamiltoniano **HUBO** (términos de 1, 2 y 3 cuerpos). Su estado
fundamental es el mejor panel, incluidas las **sinergias de orden 3** (tipo XOR) que los métodos
de selección habituales, que miran las variables de una en una, no ven. Ese Hamiltoniano se
resuelve con **QAOA** (con el mezclador XY, que conserva $K$) y con **VQE**, en simulación y en
**hardware real de IBM** (`ibm_kingston`, `ibm_fez`).

Punto de partida: Flores-Garrigós et al., *Quantum Feature Selection with Higher-Order Binary
Optimization on Trapped-Ion Hardware* (arXiv:2604.26834, 2026), que resuelve un HUBO parecido con
DCQO en un ordenador de iones atrapados.

## Equipo

Mikhael Halioua, Arturo Jerónimo, Guillermo López, Martín Galarreta, Bruno Ríos y Javier Jiménez

## Estructura

```
FS_HUBO/
├── src/                  código: todas las funciones, organizadas por bloques
├── data/                 datasets (CSV) y su procedencia (data/README.md)
├── Notebooks/            notebooks ligeros que importan src/ y ejecutan, con sus salidas
├── results/
│   ├── figuras/          PNG generados por los notebooks
│   ├── tablas/           CSV con los resultados numéricos
│   ├── ejecuciones/      ejecuciones costosas guardadas (pickle/JSON) y cuentas del QAOA en IBM
│   └── hardware/         resultados del VQE en IBM (cuentas + ángulos)
├── scripts/              pruebas sueltas (pruebas_sinteticas/: HUBO frente a métodos wrapper)
├── requirements.txt
└── README.md
```

### Módulos de `src/`

| Módulo | Contenido |
|---|---|
| `config.py` | Rutas y parámetros por defecto (K, λ, umbral, disparos, presupuesto…) |
| `datos.py` | Carga del CSV de 10 análisis, o generación del sintético XOR3 |
| `informacion.py` | Entropía e información mutua, con corrección opcional de Miller-Madow |
| `hamiltoniano.py` | Coeficientes HUBO (versión del equipo y versión del paper), umbral, normalización, penalización, polinomio → `SparsePauliOp`, energías exactas |
| `referencia.py` | Óptimo con restricción por fuerza bruta, paneles casi óptimos |
| `circuitos.py` | Mezclador X, `MixerXY` (completo o en anillo), estado de Dicke eficiente (Bärtschi-Eidenbenz), reescalado, rampa |
| `simulador.py` | Simulación exacta y rápida (verificada contra Qiskit); con mezclador XY simula solo el subespacio de K variables |
| `qaoa.py` | `ProblemaQAOA`, `ejecutar_qaoa`, probabilidades, muestreo con `Sampler`, verificación |
| `metricas.py` | P(óptimo), P(casi óptimo), P(factible), razón de aproximación, importancias del paper |
| `optimizadores.py` | COBYLA, Powell, SPSA y QNSPSA con contabilidad de circuitos; métrica de Fubini-Study |
| `cribado.py` | Cribado top-M con evaluación exacta, refinamiento local con certificado |
| `cribado_variables.py` | Cribado del equipo a 15 variables y traducción cúbit → variable original |
| `experimentos.py` | Barridos en p y λ, comparación de optimizadores, cribado agregado, referencias al azar, ruido por permutación |
| `graficos.py` | Estilo común y figuras (se guardan en `results/figuras`) |
| `resultados.py` | Guardar y cargar en `results/` (pickle y CSV), `calcular_o_cargar` |
| `pipeline.py` | `preparar_problema()`: datos → MI → HUBO → Hamiltonianos en una llamada |
| `prompts.py` | Extensión exploratoria a compresión de prompts (GPT-2 en ONNX) |
| `hardware.py` | Transpilación y recursos para IBM Heron, envío con `SamplerV2`, post-selección; conexión a IBM con alternativa local (`FakeKingston`) si no hay cuenta |
| `gallstone.py` | Dataset de cálculos biliares: carga, discretización y HUBO del equipo (`preparar_gallstone()`) |
| `penalizacion.py` | Cota exacta de la penalización λ y QAOA de referencia en numpy |
| `clasificador.py` | Validación clínica del panel (regresión logística, panel elegido solo con entrenamiento) |
| `vqe.py` | VQE con `real_amplitudes` y de peso fijo (rotaciones de Givens), simulador del subespacio, CVaR, SPSA y QNSPSA con presupuesto, ruido del chip |
| `clasicos.py` | Métodos clásicos: voraz, recocido simulado, ramificación y acotación, TTS99; selección por MI, mRMR, JMI, LASSO y Random Forest |
| `dcqo.py` | DCQO con término contradiabático de primer orden y HUBO del paper |

### Notebooks

Todos se ejecutan de principio a fin **sin cuenta de IBM**: los que usan hardware leen las cuentas
guardadas de los trabajos reales y transpilan contra `FakeKingston`. Las salidas incluidas son las
de una ejecución completa.

| Notebook | Qué hace | Tiempo |
|---|---|---|
| `01_hamiltoniano_y_baseline` | Datos → HUBO → Hamiltoniano verificado; QAOA con mezclador X + penalización; barridos en p y λ | 3 min |
| `02_mixer_xy` | Mezclador XY + estado de Dicke frente al baseline | 40 s |
| `03_optimizadores` | COBYLA / Powell / SPSA / QNSPSA con igual presupuesto, coste exacto y con ruido de disparo | 5 min |
| `04_cribado` | Cribado top-M, evaluación exacta, refinamiento local, comparación con el azar (usa el 03) | 10 s |
| `05_gallstone` | **Caso real** (cálculos biliares): estudio del dataset, ruido de la información mutua, cribado a 15 variables, QAOA-XY + Powell, top-M, validación predictiva | 4 min |
| `06_compresion_prompts` | Exploratorio: el mismo esquema aplicado a comprimir un prompt de 9 palabras | 1 min (+ descarga del modelo) |
| `07_gallstone_lambda` | Cota exacta de λ (λ* ≈ 0,70) y mezclador X + λ frente a XY + Dicke con datos reales | 5 min |
| `08_gallstone_clasificador` | AUC del panel del HUBO elegido solo con entrenamiento, para K = 1…4 | 1 min |
| `09_gallstone_qaoa_ibm` | Los circuitos QAOA-XY del 05 (p = 0, 1, 3) en **`ibm_kingston`**; optimizadores con el ruido medido en el chip (usa el 05) | 4 min |
| `09b_gallstone_qaoa_ibm_reducido` | Propuesta de circuitos QAOA reducidos (no ejecutada en hardware) | 4 min |
| `10_gallstone_vqe_real_amplitudes` | VQE con `real_amplitudes` + penalización, SPSA + CVaR; muestreo en **`ibm_fez`** | 5 min |
| `11_gallstone_vqe_peso_fijo_ibm` | **VQE de peso fijo** entrenado en local y ejecutado en **`ibm_kingston`** con 140 puertas de dos cúbits; SPSA frente a QNSPSA con el ruido del chip | 1 min |
| `12_comparacion_clasicos` | ¿Qué consigue un ordenador clásico con el mismo HUBO? Buscadores (voraz, recocido, ramificación y acotación) y métodos de selección clásicos (usa las tablas del 01 y el 02) | 1 min |
| `13_dcqo_exploratorio` | DCQO contradiabático frente a QAOA con el HUBO del paper, en datos de juguete | 1 min |

## Uso

```bash
pip install -r requirements.txt
jupyter lab            # abrir Notebooks/
```

Los notebooks añaden la raíz del proyecto al `sys.path`, así que funcionan abiertos desde
`Notebooks/` sin instalar el paquete. Desde un script:

```python
from src.pipeline import preparar_problema
from src.circuitos import MixerXY, estado_dicke
from src.qaoa import ejecutar_qaoa, probabilidades
from src.metricas import metricas

prob = preparar_problema(K=4)
res = ejecutar_qaoa(prob.H_datos, p=3, estado_inicial=estado_dicke(prob.N, prob.K),
                    mixer=MixerXY.completo(prob.N), metodo="Powell")
print(metricas(probabilidades(res), prob.E_datos, prob.REF_XY))
```

### Hardware de IBM

- **La clave nunca va en el código ni en el repositorio.** Se guarda una vez en el ordenador con
  `QiskitRuntimeService.save_account(...)` (o con `GUARDAR_CUENTA = True` en los notebooks 09–11,
  que la piden con `getpass`) y queda en `~/.qiskit/qiskit-ibm.json`.
- El envío está **desactivado por defecto** (`ENVIAR_A_IBM = False`, `USAR_IBM = False`). Con él
  activado, cada notebook envía un único trabajo de `SamplerV2` y guarda las cuentas en `results/`.
- Estrategia: los ángulos se entrenan en simulación y en el chip solo se **muestrea** el circuito
  (el plan gratuito da 10 minutos de QPU cada 28 días y no admite sesiones).

## Datos y fuentes

Detalle en [`data/README.md`](data/README.md).

- **Dataset real: Gallstone** (UCI Machine Learning Repository, CC BY 4.0). 319 pacientes, 38
  variables demográficas, de bioimpedancia y de laboratorio, y el diagnóstico de cálculos biliares
  (161 pacientes con cálculos). Esen, I., Arslan, H., Aktürk, S., Gülşen, M., Kültekin, N. y
  Özdemir, O. (2024). *Gallstone* [Dataset]. https://doi.org/10.1097/md.0000000000037258 ·
  https://archive.ics.uci.edu/dataset/1150/gallstone-1. Artículo: *Early prediction of gallstone
  disease with a machine learning-based method from bioimpedance and laboratory data*, Medicine
  (2024).
- **Dataset sintético del equipo** (`pacientes_ficticios_xor3_1000.csv`): 1000 pacientes ficticios
  y 10 análisis binarios; el diagnóstico es la XOR de los análisis 0, 1 y 2 con ≈ 4 % de ruido.
  Sirve para comprobar que el método detecta una sinergia pura de orden 3. **No son datos reales.**
- **Datos de juguete** del notebook 13: generados por el propio notebook.

## Resultados principales

**Dataset sintético XOR3 (N = 10, K = 4; notebooks 01–04 y 12)**

- **Mezclador X + penalización:** aprende la restricción ($P(\text{factible})\approx 0{,}88$),
  pero entre los paneles factibles acierta como el azar ($P(\text{casi óptimo}) = 0{,}034$ frente a
  $7/210 = 0{,}033$). Ni subir $p$ ni cambiar λ lo arregla.
- **Mezclador XY + Dicke:** $P(\text{factible})=1$ y $P(\text{casi óptimo}) = 0{,}84$ con $p=5$
  (unas 25 veces el azar); las importancias recuperan las variables causales 0, 1 y 2.
- **Optimizadores:** Powell es el mejor con y sin ruido; COBYLA se para antes de tiempo con ruido
  de disparo; QNSPSA no compensa su coste a este tamaño.
- **Cribado:** el panel más medido del QAOA-XY ya es casi óptimo en el 81 % de los circuitos; con
  refinamiento local se llega al óptimo con un certificado de optimalidad local.
- **Frente a lo clásico (12):** los métodos que miran variable a variable (MI individual, mRMR,
  LASSO) y el voraz **no encuentran el trío** y diagnostican como una moneda (AUC ≈ 0,5); el panel
  del HUBO sí (AUC 0,958 con Random Forest, con 4 análisis en vez de 10). Pero **un clásico también
  gana:** la ramificación y acotación resuelve el HUBO de forma exacta con 19 nodos, y la
  importancia en Random Forest también encuentra el trío. **A este tamaño no hay ventaja cuántica.**

**Cálculos biliares (notebooks 05, 07, 08)**

- El panel óptimo es **acumulación de grasa hepática, proteína C reactiva, hemoglobina y vitamina D**,
  el mismo con 15 y con 38 variables. El QAOA-XY lo encuentra con cribado top-M y refinamiento.
- λ = 2 es suficiente (λ* ≈ 0,70), y subirla solo empeora el QAOA con mezclador X: dentro de los
  paneles válidos acierta como el azar. Con XY + Dicke ($p=4$), P(casi óptimo) ≈ 0,43 frente a
  ≈ 0,004 al azar.
- En diagnóstico, el panel del HUBO elegido solo con entrenamiento da AUC 0,82 con 2 variables
  (CRP y vitamina D) frente a 0,84 con las 38. Aquí la señal es sobre todo individual, así que el
  HUBO iguala a los filtros simples, no los mejora.

**Hardware real (`ibm_kingston`, 29-11-2026; 15 variables, K = 4, 1365 paneles válidos)**

Si el chip devolviera ruido puro, solo un ≈ 4,2 % de los disparos tendría exactamente 4 unos.

| Circuito | Puertas de 2 cúbits | Disparos válidos | Distancia chip–ideal |
|---|---|---|---|
| QAOA-XY, solo Dicke (p = 0) | 644 | 15,7 % | 0,63 |
| QAOA-XY, p = 1 | 2744 | 5,2 % | 0,90 |
| QAOA-XY, p = 3 | 7238 | 3,8 % | 0,94 |
| **VQE de peso fijo** (Givens, 5 capas) | **140** | **55,2 %** | **0,16** |

- **QAOA-XY con Dicke:** con p ≥ 1 el chip devuelve prácticamente ruido; el estado de Dicke y los
  términos de 3 cuerpos sobre 15 cúbits cuestan demasiadas puertas.
- **VQE de peso fijo:** sobrevive al chip. Tras la post-selección, P(casi óptimo) = 0,18, unas 47
  veces el azar; el mejor panel medido es el 2.º de 1365, a un intercambio del óptimo, y diagnostica
  igual que el óptimo (AUC 0,84).
- **VQE con `real_amplitudes` (`ibm_fez`):** al no conservar K, los disparos se reparten en
  paneles de cualquier tamaño; el óptimo aparece, pero con probabilidad 0,0008.
- **Lectura:** en el hardware actual lo que decide es el número de puertas de dos cúbits. Un
  ansatz que conserva K con puertas entre vecinos funciona; el QAOA con Dicke y términos HUBO no.

**Exploratorios.** DCQO (13): el término contradiabático mejora la evolución adiabática, pero
QAOA con $p=2$ da más probabilidad al estado fundamental (0,50 frente a 0,08) con un circuito
varias veces más corto. Compresión de prompts (06): la idea se traslada, pero construir el HUBO
cuesta más consultas al modelo que un greedy clásico.

## Uso de inteligencia artificial

Hemos usado asistentes de IA, sobre todo **Claude (Anthropic)**, como herramienta de programación
y redacción:

- **Código.** Gran parte del código de `src/` y de los notebooks se escribió con ayuda de Claude a
  partir de las indicaciones y decisiones del equipo: la estructura del proyecto, el QAOA con
  mezcladores X y XY, los optimizadores, el cribado, los notebooks de hardware y VQE, la comparación
  con métodos clásicos y la integración final de todas las piezas en esta carpeta (incluido sacar
  las funciones de los notebooks a `src/`). Los notebooks de Arturo lo indican en su cabecera.
- **Texto.** Las explicaciones de los notebooks y este README se redactaron con ayuda de Claude.
- **Lo que es del equipo:** la idea y la formulación del problema, la elección del dataset y de
  los métodos, las decisiones sobre qué probar, las ejecuciones en hardware y la revisión de los
  resultados.
- **Verificación.** Todos los números que aparecen proceden de ejecutar el código incluido; las
  salidas de los notebooks son las de esa ejecución. Las piezas críticas se comprueban dentro de
  los propios notebooks: el Hamiltoniano de Pauli contra la energía clásica, el simulador rápido
  contra Qiskit, el circuito del VQE contra la simulación del subespacio y el óptimo contra la
  fuerza bruta.

## Convenciones

- **Estados:** el entero `b` codifica el panel con $s_i$ = bit $i$ de `b` (orden little-endian de
  Qiskit: cúbit $i$ = variable $i$, cúbit 0 a la derecha de la cadena).
- **Energías:** en los notebooks 01–05 los coeficientes de datos se normalizan por el mayor en
  valor absoluto, así que λ es relativa a ese coeficiente; en 07–11 se usan en bits.
- **Parámetros del QAOA:** orden de Qiskit `[β_0..β_{p-1}, γ_0..γ_{p-1}]`.
- **«Casi óptimo»:** panel factible a menos del 2 % del rango factible por encima del óptimo.

## Requisitos

Probado con Python 3.13, Qiskit 2.6, qiskit-aer, qiskit-ibm-runtime, NumPy 2.5, SciPy 1.18,
scikit-learn, pandas y Matplotlib 3.11 (ver `requirements.txt`). El notebook 06 descarga GPT-2 en
ONNX (~650 MB) la primera vez en `modelos/`, que no se sube al repositorio. La corrección de lectura
M3 al enviar a IBM es opcional (`pip install mthree`).

## Referencias

- C. Flores-Garrigós, A. Simen, Q. Zhang, E. Solano y N. N. Hegade, *Quantum Feature Selection with
  Higher-Order Binary Optimization on Trapped-Ion Hardware*, arXiv:2604.26834 (2026).
- E. Farhi, J. Goldstone y S. Gutmann, *A Quantum Approximate Optimization Algorithm*,
  arXiv:1411.4028 (2014).
- S. Hadfield et al., *From the Quantum Approximate Optimization Algorithm to a Quantum Alternating
  Operator Ansatz*, Algorithms 12, 34 (2019) (mezcladores que conservan restricciones).
- A. Bärtschi y S. Eidenbenz, *Deterministic Preparation of Dicke States*, FCT 2019.
- P. Kl. Barkoutsos et al., *Improving Variational Quantum Optimization using CVaR*, Quantum 4, 256 (2020).
- J. Gacon et al., *Simultaneous Perturbation Stochastic Approximation of the Quantum Fisher
  Information*, Quantum 5, 567 (2021) (QNSPSA).
- J. C. Spall, *Implementation of the simultaneous perturbation algorithm for stochastic
  optimization*, IEEE Trans. Aerosp. Electron. Syst. 34, 817 (1998) (SPSA).
- G. Brown et al., *Conditional Likelihood Maximisation: A Unifying Framework for Information
  Theoretic Feature Selection*, JMLR 13 (2012) (mRMR, JMI).
