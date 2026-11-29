# Semáforo de fiabilidad: ¿cuándo podemos fiarnos de un ordenador cuántico?

**Qiskit Fall Fest Madrid 2026 · Track 3 avanzado (BasQ × IBM Quantum): simulación hamiltoniana**
Equipo 1: `[Carlos Bautista Merina, Iván Camacho Moya, Mario Córdoba Burgueño, Pablo Flores Álvarez, David González Molero, Mario del Rio Perez Agua, Alexandra Wightman Moreno.]`

---

## Resumen

Un ordenador cuántico devuelve un valor y una barra de error. Esa barra solo mide el ruido estadístico de los disparos (y, con ZNE, la incertidumbre del ajuste). No incluye el sesgo sistemático que dejan el ruido del chip y las técnicas de mitigación.

Hemos simulado el **modelo de Ising en campo transverso** en procesadores IBM Heron r2 de dos formas:

- **Evolución de Trotter** del hamiltoniano $H = -J\sum Z_iZ_{i+1} - h\sum X_i$ con 10 qubits y $dt = 0{,}2$, en la fase ordenada ($h = 0{,}5$) y en el punto crítico ($h = 1$). Chip: `ibm_kingston`.
- **Kicked Ising** (el circuito de Kim et al., *Nature* 2023, en una cadena 1D): $R_X(\theta_h)$ en todos los qubits y $R_{ZZ}(-\pi/2)$ en cada enlace, desde $\lvert 0\cdots0\rangle$. Cadenas de 25, 50 y 100 qubits en `ibm_kingston` (2, 4, 6, 8, 12 y 20 pasos, 9 ángulos $\theta_h$ entre 0 y $\pi/2$) y una cadena previa de 10 qubits en `ibm_fez` (5, 10 y 20 pasos).

Cada resultado del chip se compara con una **referencia clásica** que sí sabemos calcular: la exacta, el Trotter ideal o la solución de fermiones libres. Con esa comparación construimos un **semáforo de fiabilidad** que clasifica cada punto como fiable (🟢), dudoso (🟡), falso (🔴) o no evaluable (⚪, cuando la señal ideal es ≈ 0).

## Resultados principales


1. **Las barras de error no dicen cuánto se equivoca el chip.**
   - Trotter, $h = 0{,}5$, paso 22 ($t = 4{,}4$), con ZNE: el chip da $M_z = 0{,}637 \pm 0{,}010$ (declara un 1,6 % de error). El Trotter ideal vale $0{,}736$: se equivoca un **13,4 %**, a 9 barras de error.
   - Kicked Ising, 100 qubits, 20 pasos, con TREX: el chip declara un 0,9 % y se equivoca un **56 %**.

2. **La técnica más precisa no es la más fiable.** En el Trotter con $h = 0{,}5$, ZNE tiene el menor error medio en $M_z$ (5,4 %, frente al 10,3 % del crudo y el 15,3 % de TREX + twirling), pero sus barras son las más engañosas: en $\langle Z_0Z_1\rangle$ sale en rojo ya en el paso 2 (7 barras) y en el paso 8 declara $\pm 0{,}0003$ con el valor correcto a 29 barras.

3. **La profundidad fiable es corta.** Con 10 qubits, $M_z$ con ZNE se mantiene sin rojos hasta el paso 8 ($t = 1{,}6$). ZNE corrige el 70–80 % del error hasta ahí y solo el 25–35 % después.

4. **Promediar muchos qubits reduce la barra pero no el sesgo.** La magnetización media sale en rojo desde el primer paso en las tres cadenas del kicked, aunque su error real sea solo del 1–3 %. La barra de $M_z$ la propagamos nosotros. Por eso el notebook da también una cota con la barra más generosa posible y analiza un solo qubit central con la barra del propio chip.

5. **Física robusta: el espín del borde.** En el kicked Ising, el espín del extremo de la cadena está ligado a un **modo cero de Majorana** y su valor exacto se estabiliza cerca de $\cos\theta_h$ (a menos de 0,02 a 20 pasos, en los 9 ángulos). En la cadena de 100 qubits, a 20 pasos (1980 CZ), el borde conserva el **93 %** de su señal y el centro solo el **32 %**. Es el efecto que Google observó con 47 qubits (Mi et al., *Science* 2022), aquí en un procesador Heron con 100 qubits y comparado con la solución exacta.

6. **Las referencias clásicas aproximadas también engañan.** El mismo criterio aplicado a los métodos clásicos (dato de `mps_vs_exacto.csv`, cadena de 100 qubits, $\chi = 64$):
   - El MPS coincide con el exacto para $\theta_h \le \pi/8$ (error $< 10^{-4}$ hasta 24 pasos), pero para $\theta_h \ge 5\pi/16$ se equivoca entre 0,11 y 0,57. Su estimación de error habitual (diferencia entre $\chi$ y $\chi/2$) se queda corta: en $\theta_h = 5\pi/16$ a 16 pasos estima 0,14 y el error real es 0,35.
   - La propagación de Pauli con $10^5$ términos, en la misma cadena a 20 pasos, da 0,018 donde el exacto es 0,355 ($\theta_h = 0{,}6$).

   Por eso la referencia de todo el kicked 1D es la solución exacta de fermiones libres y no el MPS.

**Cadena de 10 qubits en `ibm_fez` (ZNE).** Fue la primera ejecución del kicked Ising y no entra en el semáforo. Frente al exacto, en los ángulos intermedios, el error medio por sitio es 0,025 a 5 pasos, 0,050 a 10 y 0,089 a 20 (máximo 0,07, 0,13 y 0,25). En el punto Clifford $\theta_h = \pi/2$ a 20 pasos, donde esta cadena finita da exactamente $-1$, el chip mide $-0{,}81$.

## Estructura del repositorio



### Notebooks

| Archivo | Qué hace | ¿Gasta QPU? |
|---|---|---|
| `entrega_semaforo_fiabilidad_v4.ipynb` | **Notebook principal**: semáforo, presupuesto, figuras, borde de Majorana y conclusiones | No |
| `Referencias_clasicas4.ipynb` | Referencias clásicas 1D del kicked Ising: statevector, cono de luz, puntos Clifford, **fermiones libres** (exacta para 100 qubits) y MPS medido contra el exacto | No |
| `Mitigacion_de_errores_MDRP_h_0_5_cuantico.ipynb` | Trotter con $h = 0{,}5$: error de Trotter, referencias, simulación con ruido y ejecución en hardware (crudo, TREX + twirling + desacoplo dinámico, ZNE) | Sí |
| `Mitigacion_de_errores_MDRP_h_1_cuantico.ipynb` | Lo mismo con $h = 1$ | Sí |
| `kicked_ising_1d_heron_10q_ruido.ipynb` | Kicked Ising en 10 qubits: cadena de menor error, referencia exacta, simulación con el ruido del chip y trabajo para el chip | Sí (con `ENVIAR = True`) |
| `Plots_Kicked_v2.ipynb` | Recupera los seis trabajos del kicked (25, 50 y 100 qubits; TREX y ZNE), dibuja las figuras y exporta los CSV para el semáforo | No (solo descarga resultados; necesita la cuenta de IBM) |
| `Referencias_clasicas_heron2D.ipynb` | Extensión a la red heavy-hex completa (156 qubits): circuito, cono de luz exacto hasta 5 pasos, propagación de Pauli y presupuesto de QPU. **Preparado, no ejecutado en hardware** | No (`ENVIAR = False`) |
| `[kicked_ising_solo_qpu.ipynb]` | Envío del kicked de 25, 50 y 100 qubits | Sí |

### Datos

| Archivo | Contenido | Lo genera |
|---|---|---|
| `resultados_hw_trotter_h_05.csv` | Trotter $h = 0{,}5$ en hardware (3 configuraciones) con `exacta_tfim` y `trotter_ideal`; 10 observables ($M_z$ y $\langle Z_0Z_j\rangle$), pasos 0 a 22 | `Mitigacion_…_h_0_5_cuantico` |
| `[resultados_hw_trotter_h_1.csv]` | Lo mismo con $h = 1$ | `Mitigacion_…_h_1_cuantico` |
| `[hardware_kicked_L{25,50,100}_ibm_kingston.csv]` | Kicked en hardware, con `hardware_trex` y `hardware_zne` | `Plots_Kicked_v2` |
| `[referencia_exacta_L{25,50,100}.csv]` | Referencia exacta del kicked (fermiones libres) | `[COMPLETAR]` |
| `cadena_heron_10q.csv` | Los 10 qubits físicos de la cadena y sus errores de lectura y de CZ | `kicked_ising_1d_heron_10q_ruido` |
| `sim_ruido_heron_10q.csv` | Exacto y simulación con ruido (crudo, lectura corregida, ZNE lineal y exponencial) | `kicked_ising_1d_heron_10q_ruido` |
| `hardware_heron_10q.csv` | Kicked de 10 qubits en `ibm_fez` con ZNE | `kicked_ising_1d_heron_10q_ruido` |
| `referencia_exacta_N12.csv` | Referencia exacta del piloto (12 qubits, 1 a 3 pasos) | `Referencias_clasicas4` |
| `referencia_nivelB_N100.csv` | Exacta de fermiones libres: 100 sitios, 9 ángulos, pasos 0–8, 12, 16 y 24 | `Referencias_clasicas4` |
| `referencia_mps_N100.csv`, `mps_vs_exacto.csv` | MPS con $\chi = 64$ y su error estimado y real | `Referencias_clasicas4` |
| `estabilizadores_pi2.csv` | Estabilizador más ligero en $\theta_h = \pi/2$ para cada profundidad (peso $t+1$) | `Referencias_clasicas4` |

Todos los CSV usan el formato común del equipo:
`N, theta_h (o h), pasos, sitio, configuracion, valor, error, id_trabajo` (y `observable` cuando hace falta).


## Cómo reproducirlo

**Requisitos:** Python ≥ 3.10, `qiskit`, `qiskit-aer`, `qiskit-ibm-runtime` (probado con la 0.52), `numpy`, `pandas`, `matplotlib`, `rustworkx`. El notebook 2D necesita además `pauli-prop`.

```bash
pip install qiskit qiskit-aer qiskit-ibm-runtime numpy pandas matplotlib rustworkx pauli-prop
```

**Para reproducir el análisis sin gastar QPU**, basta con abrir `entrega_semaforo_fiabilidad_v4.ipynb`, con los CSV en la misma carpeta, y ejecutar todo. Genera `semaforo_resultados.csv`, `semaforo_resumen.csv` y las figuras `semaforo_*.png` y `borde_majorana_L100.png`.

**Para regenerar los CSV del kicked** (no gasta QPU, pero necesita acceso a las cuentas que lanzaron los trabajos): ejecutad `Plots_Kicked_v2.ipynb` y copiad en `QPU_KICKED` del semáforo los segundos que imprime su sección 4. Sobrescribe los `hardware_kicked_L*_ibm_kingston.csv` que haya en la carpeta.

**Para volver a ejecutar en hardware**, usad los notebooks marcados con "Sí":
1. Ejecutadlos primero con `ENVIAR = False` y revisad la cadena de qubits, la profundidad y el tiempo estimado.
2. Poned `ENVIAR = True` y ejecutad la celda de envío **una sola vez**.
3. Los resultados se recuperan con el identificador del trabajo, sin volver a gastar QPU.

> 🔒 **Credenciales.** Los notebooks del Trotter piden la API key y el CRN con `getpass`; los demás cargan una cuenta guardada con `QiskitRuntimeService.save_account` en el ordenador de cada uno (no en plataformas compartidas). La clave no debe aparecer nunca en el código, en el texto del `getpass` ni en las salidas guardadas del notebook.

## Trabajos ejecutados en hardware

| Experimento | Chip | Qubits | Mitigación | Identificador | QPU (s) |
|---|---|---|---|---|---|
| Trotter, $h = 0{,}5$ | `ibm_kingston` | 10 | crudo | `dc5e5l6q4uuc73aa5fg0` | 14 |
| | | | TREX + twirling + DD | `dc5e5o2nj2vs73dlcp9g` | 16 |
| | | | ZNE | `dc5e68qnj2vs73dlcqf0` | 43 |
| Trotter, $h = 1$ | `ibm_kingston` | 10 | crudo | `dc5ebn2nj2vs73dld5dg` | 15 |
| | | | TREX + twirling + DD | `dc5ebqqnj2vs73dld5m0` | 17 |
| | | | ZNE | `dc5eceds2omc738glhdg` | 47 |
| Kicked Ising | `ibm_fez` | 10 | ZNE | `dc5fsdeq4uuc73aa7qog` | 52 |
| Kicked Ising | `ibm_kingston` | 25 | TREX | `dc5gilanj2vs73dlfurg` | `[65: confirmar]` |
| | | | ZNE | `dc5gvils2omc738gona0` | `[192: confirmar]` |
| Kicked Ising | `ibm_kingston` | 50 | TREX | `dc5gomlhdvas73br4s2g` | `[65: confirmar]` |
| | | | ZNE | `dc5h3e6q4uuc73aa9eq0` | `[192: confirmar]` |
| Kicked Ising | `ibm_kingston` | 100 | TREX | `dc5grdls2omc738goic0` | `[65: confirmar]` |
| | | | ZNE | `dc5ha4eq4uuc73aa9m2g` | `[192: confirmar]` |

Los 65 s y 192 s del kicked son los valores provisionales escritos en `QPU_KICKED`, iguales para los tres tamaños. Los reales los imprime la sección 4 de `Plots_Kicked_v2.ipynb`.

Detalles de la ejecución:

- **Trotter.** Línea de qubits físicos 58-71-72-73-74-75-59-55-54-53, sin SWAP, 18 CZ por paso. ZNE con factores (1, 3, 5) y extrapolación exponencial o lineal. Con $h = 0{,}5$ se enviaron los pasos 0 a 18 y el 22; el 26 se quitó porque su circuito transpilado superaba la profundidad máxima.
- **Kicked 1D.** Una CZ por enlace y dos capas por paso: 99 CZ por paso con 100 qubits (1980 a 20 pasos).
- **Kicked de 10 qubits.** Cadena 97-87-88-89-90-91-98-111-110-109, 9 CZ por paso.

## Método

**Referencias clásicas.** Cada régimen usa la referencia que se puede calcular con garantías:
- *Exacta* (evolución continua $e^{-iHt}$) y *Trotter ideal* sin ruido para los 10 qubits del Trotter. El semáforo compara con el Trotter ideal, que es el circuito que se envía, para separar el error del chip del error de discretización.
- *Fermiones libres* (Jordan–Wigner y Pfaffianos) para el kicked Ising 1D. Es exacta para cualquier número de qubits y cualquier profundidad. Está comprobada contra statevector ($3\cdot10^{-14}$), contra el cono de luz en 100 qubits ($2\cdot10^{-14}$) y contra los puntos Clifford.
- *Cono de luz*, *puntos Clifford* y *MPS* como comprobaciones independientes. El MPS no se usa como referencia (resultado 6).

**Semáforo.** Para cada punto $v \pm \sigma$ con valor correcto $v_{\text{ref}}$ se calcula el *factor de engaño* $|v - v_{\text{ref}}|/\sigma$ (el *pull* o residuo normalizado):
- 🟢 ≤ 2,
- 🟡 entre 2 y 5,
- 🔴 > 5,
- ⚪ si $|v_{\text{ref}}| < 0{,}05$: no hay señal que evaluar.

La *profundidad fiable* es el último paso antes del primer punto rojo, sin contar el paso 0 (no tiene puertas). En el kicked el semáforo se evalúa en $\theta_h = 0{,}589$ ($3\pi/16$) para tres observables: $M_z$, el espín del borde y un qubit del centro.

**Barra de $M_z$.** El chip da una barra por sitio. La de la media se propaga como $\sqrt{\sum_i\sigma_i^2}/L$ (sitios independientes) y se da también la cota con correlación total (media de las $\sigma_i$).

**Modo de borde.** Con Jordan–Wigner, el espín del extremo es un operador de Majorana. En el kicked Ising con $R_{ZZ}(-\pi/2)$, el modo cero de Floquet tiene amplitudes que decaen como $\tan^k(\theta_h/2)$ y peso $\cos\theta_h$ en el sitio del borde. Por eso $\langle Z_0\rangle$ se estabiliza cerca de $\cos\theta_h$.

## Limitaciones

- El semáforo necesita una referencia clásica. Solo se puede aplicar donde el problema es simulable. Su papel es **calibrar la confianza** en el chip en ese régimen, antes de usarlo en problemas que ya no se pueden comprobar. Que esa calibración se traslade a un régimen no comprobable es una hipótesis.
- La barra de $M_z$ se propaga suponiendo sitios independientes. El notebook da también la cota con correlación total.
- "El chip miente" es una forma de hablar. La barra del Estimator es un error estándar y no pretende incluir el sesgo de la mitigación: responde a otra pregunta.
- La explicación de por qué el borde resiste el ruido (localización del modo de Majorana) es una interpretación. No la hemos comprobado con un modelo de ruido detallado. El control $\theta_h = 0$ solo es sensible a errores de bit-flip y de lectura.
- En el experimento de 10 qubits, la cadena y la simulación con ruido se calcularon con la calibración guardada en `FakeKingston`, y el trabajo se ejecutó en `ibm_fez`. Esa simulación no es una predicción del chip que lo ejecutó.
- La extensión 2D (heavy-hex) no se ha ejecutado en hardware y su referencia a 20 pasos no está resuelta: entre $3\pi/16$ y $\pi/4$ la propagación de Pauli queda 0,11–0,18 por debajo de la curva publicada.
- No afirmamos ninguna ventaja cuántica: todos los casos estudiados se pueden calcular clásicamente, y por eso sirven como prueba.

## Código reutilizado



- **Material del reto:** `[nombre del notebook tutorial que proporcionó IBM en el evento]`. De él proceden `[funciones o celdas concretas; previsiblemente tfim_hamiltonian, trotter_evolution_circuit y magnetization_op de los notebooks del Trotter: confirmar]`.
- **Documentación y tutoriales de Qiskit:** la construcción de la evolución de Trotter con `PauliEvolutionGate` y `LieTrotter`, la configuración de `EstimatorV2` (TREX, twirling, desacoplamiento dinámico y ZNE) y el modelo de ruido a partir de la calibración del backend (`qiskit_aer.noise.device`).
- **Circuito del kicked Ising:** sigue la definición de Kim et al. (2023), con la descomposición $R_{ZZ}(-\pi/2) = \mathrm{CZ}\,(S^\dagger \otimes S^\dagger)$ para usar una sola CZ por enlace.
- **Propagación de Pauli:** biblioteca `pauli-prop`. El método es el de Begušić y Chan (arXiv:2306.16372); no se usa su código.
- **Curvas publicadas:** el notebook 2D contrasta con las figuras 1 y 2 de Dalla Torre y Roses (arXiv:2308.01339), leídas del PDF.


## Uso de inteligencia artificial

Hemos usado asistentes de IA durante el hackathon. Lo detallamos para que quede claro qué es trabajo del equipo y qué no.

**Claude (Anthropic), en conversación:**
- **Teoría:** explicaciones del TFIM, de Trotter, del cono de luz, de los puntos Clifford, de MPS y de la mitigación de errores. Derivación del modo de borde de Majorana y de la fórmula $\cos\theta_h$, que comprobamos numéricamente.
- **Código:** escritura o reescritura de buena parte de los notebooks. Entre ellos, las referencias clásicas, la selección de la cadena de qubits, el notebook solo cuántico, la referencia exacta de fermiones libres para 25, 50 y 100 qubits, y el notebook del semáforo. También la corrección de errores en los notebooks del equipo.
- **Análisis y redacción:** interpretación de los resultados de hardware, textos de análisis de los notebooks, documentos de resultados y este README.

**Claude Fable (Anthropic), en un proyecto de Claude con la bibliografía del equipo** (Nielsen y Chuang, Wilde, Hayashi y el artículo de Dalla Torre y Roses). Sesiones de `[NOMBRE]`, del 17 al 29 de noviembre:

- **Preparación.** Documento explicativo del experimento de utilidad de IBM para físicos sin formación en hardware, y revisión de los trabajos que derivan de él (simulaciones clásicas con redes tensoriales y propagación de Pauli). Ahí se detectó que el PDF con el que trabajábamos no es el artículo de IBM (Kim et al.) sino el comentario de Dalla Torre y Roses.
- **Planificación.** Plan de trabajo del equipo en PDF a partir del tutorial de IBM, y guía para crear y guardar las credenciales.
- **Referencias clásicas 1D (`Referencias_clasicas4.ipynb`).** Revisión y reescritura del notebook del equipo. Claude añadió la solución exacta por fermiones libres (`z_fermiones`), que sustituyó al MPS como referencia en 100 qubits, y la contrastó con statevector, cono de luz y Clifford. Corrigió dos errores nuestros de planteamiento: la cadena es integrable para todo $\theta_h$, no solo en los puntos Clifford, y a 24 pasos lo que se encarece es el MPS, no el problema. También midió el error real del MPS (`mps_vs_exacto.csv`).
- **Extensión 2D (`Referencias_clasicas_heron2D.ipynb`).** Notebook escrito por Claude: red del chip, circuito con una CZ por enlace, cono de luz exacto con agrupación de sitios equivalentes, propagación de Pauli y presupuesto de QPU. Fue Claude quien señaló que la referencia a 20 pasos no está resuelta.
- **Análisis del experimento de 10 qubits.** Interpretación de la simulación con ruido y de la ejecución en `ibm_fez`. Detectó que la simulación correspondía a `FakeKingston` y no al chip que ejecutó el trabajo. Valoró la escalabilidad a cadenas largas y el paso a nodos de tres enlaces en heavy-hex.
- **Modo de borde.** La conexión entre el kicked Ising y la cadena de Kitaev pulsada, y los precedentes experimentales (Mi et al.), salieron de una consulta sobre aplicaciones del modelo.
- **Semáforo.** La idea del detector de mentiras es del equipo. Claude revisó el notebook, corrigió errores (textos sobre $\cos\theta_h$ y el control $\theta_h = 0$, cifras mezcladas de $M_z$ y $\langle Z_0Z_1\rangle$, ejes de las figuras del kicked) y produjo `Plots_Kicked_v2.ipynb` y `entrega_semaforo_fiabilidad_v4.ipynb`: dos técnicas por cadena, cota de la barra de $M_z$ con correlación total, caso del qubit central y eliminación de los tokens del notebook. Los probó con un servicio de IBM simulado y datos sintéticos, no con nuestros trabajos reales.
- **Presentación y defensa.** Diapositivas con guion y una guía en PDF sobre el semáforo, con las limitaciones que hay que reconocer.
- **README.** Contraste de este documento con los notebooks y los CSV: nombres de ficheros, identificadores de trabajo, segundos de QPU, chip de cada experimento y las cifras del Trotter con $h = 0{,}5$, recalculadas a partir del CSV. El resultado 6 y el párrafo de la cadena de 10 qubits los calculó Claude en esa revisión.



**Trabajo del equipo:** elección del reto y del enfoque, la idea del semáforo, decisión de los experimentos (regímenes, tamaños y mitigaciones), ejecución en hardware, revisión del código y de los resultados, y comprobación de las cifras. Las cifras de este README deben coincidir con las tablas que generan los notebooks.

## Referencias

- Y. Kim et al., "Evidence for the utility of quantum computing before fault tolerance", *Nature* **618**, 500 (2023).
- X. Mi et al., "Noise-resilient edge modes on a chain of superconducting qubits", *Science* **378**, 785 (2022).
- E. G. Dalla Torre y M. M. Roses, "Dissipative mean-field theory of IBM utility experiment", arXiv:2308.01339.
- J. Tindall et al., simulación del experimento de IBM con redes tensoriales, arXiv:2306.14887.
- T. Begušić y G. K.-L. Chan, arXiv:2306.16372; T. Begušić, J. Gray y G. K.-L. Chan, arXiv:2308.05077 (propagación de Pauli).
- A. Yu. Kitaev, "Unpaired Majorana fermions in quantum wires", *Physics-Uspekhi* **44**, 131 (2001).
- P. Pfeuty, "The one-dimensional Ising model with a transverse field", *Annals of Physics* **57**, 79 (1970).
- Documentación de Qiskit y de IBM Quantum: <https://docs.quantum.ibm.com>.
