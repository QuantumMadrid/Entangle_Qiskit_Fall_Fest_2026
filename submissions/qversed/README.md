# Qversed · ⟨Z₆Z₇⟩ mitigado en hardware de IBM

**Qiskit Fall Fest Madrid 2026** (Hackathon Quantum Madrid by Entangle Tech Hub, 42 Madrid, 27–29 nov 2026)
**Reto 4 · Noise Busters** · Nivel: principiante

**Equipo Qversed:** Rafael Ruiz, Miguel Álvarez, Daniel Fernández, Marcos Herrero, Paulo Reis, Sol Vázquez y Carlos Herranz

> **Resultado:** ⟨Z₆Z₇⟩ = **0,6934 ± 0,0033** en `ibm_kingston` (exacto 0,6953): corrección por ejecución con hermanos,
> con la regla escrita antes de los datos y confirmada el 29/11 por la mañana con 2 ejecuciones nuevas. 
> Nota del grader 91,7 con el valor de la noche anterior (0,6936, 4 ejecuciones).
> También llegamos a la nota máxima, 100, con 0,6953: aplicamos una corrección global con el sesgo conjunto de los hermanos. La decidimos a posteriori, conociendo ya el exacto, y en dos cadenas nuevas no se reprodujo (falló a 3,2σ). Por eso no es el valor que defendemos.


---

## El problema

Estimar ⟨Z₆Z₇⟩ de un circuito fijo de 15 qubits (modelo de Ising transversal, 8 pasos de Trotter, `rx(π/4)`) en hardware real de IBM, mitigando el ruido. La nota va de 0 (|error| ≥ 0,1) a 100 (|error| ≤ 0,001).

## Enfoque y por qué

1. **Dos métodos independientes sobre un modelo de ruido aprendido** (Pauli-Lindblad, `NoiseLearnerV3`, aprendido en cada ejecución):
   - **SLC**: PEC con conos de luz sombreados (`qiskit-addon-slc`). Variantes de posselección (ninguna, *node*, *edge*), con y sin TREX.
   - **PNA**: absorción del ruido propagado (`qiskit-addon-pna`) con observable truncado.
   - Dos métodos que comparten el modelo de ruido pero no la técnica: si coinciden, el resultado es más creíble.
2. **Simular antes que el hardware.** Todo el flujo se probó con `AerSimulator` y backends falsos (FakeTorino, modelo de Kingston), porque el QPU es escaso (unos 10 min por cuenta).
3. **Reglas escritas antes de ver los datos** ([`reto4/qpu/REGLA_HERMANOS.md`](https://github.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026/blob/1c996e6afcae7c565bbd1cef775033269c03c6ea/reto4/qpu/REGLA_HERMANOS.md), commits con hora). El valor exacto nunca se usa para elegir; las decisiones tomadas después de conocerlo están marcadas como *a posteriori*.
4. **Circuitos hermanos como árbitro.** Son el mismo circuito con otro ángulo (3π/16 … 5π/16): mismas capas y mismo ruido, con exacto calculable. Funcionan como conjunto de validación dentro del propio trabajo en hardware. Sustituyeron al espejo corto (4 pasos adelante y 4 atrás, ideal 1), que resultó no predecir el circuito.

## Resultados

![Viaje del valor: de 0,55 sin mitigar a 0,694 ± 0,004](https://raw.githubusercontent.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026/1c996e6afcae7c565bbd1cef775033269c03c6ea/submissions/qversed/figuras/f1_viaje_del_valor.png)

| Valor | ⟨Z₆Z₇⟩ | Cómo se obtuvo |
| --- | --- | --- |
| Sin mitigar | 0,53–0,59 | Hardware crudo |
| SLC edge+TREX (9 ejecuciones) | 0,6874 ± 0,0037 | Media ponderada con factor de escala √(χ²/gl) |
| PNA node sin TREX (3 ejecuciones) | 0,6875 ± 0,0076 | Ídem |
| **Regla v3** (fijada antes) | **0,6874 ± 0,0033** | Combinación SLC + PNA |
| Corrección por ejecución, noche del 28 (a posteriori) | 0,6936 ± 0,0036 | Cada ejecución corregida con sus propios hermanos (4 ejecuciones) |
| **Corrección por ejecución, regla fijada antes** (29/11) | **0,6934 ± 0,0033** | Las 4 anteriores + 2 nuevas; C3 se cumple (χ² p = 0,50) |
| Exacto | 0,6953 | Statevector |

Hallazgos principales:
- **SLC y PNA coinciden** una vez elegida la variante con los hermanos (0,6874 frente a 0,6875).
- **El espejo corto no predice el circuito** (r = 0,15) y llevó a elegir la variante de PNA más sesgada: TREX infla PNA en +0,031 (figuras F3 y F4).
- **Una corrección global dio 100 y no se reprodujo.** El sesgo conjunto de los hermanos era −0,010 ± 0,003. En dos cadenas nuevas, con los criterios fijados antes, salió +0,006 ± 0,004 (3,2σ): el sesgo depende de la cadena (F5).
- **Corrección por ejecución.** Al corregir cada ejecución con sus propios hermanos, la dispersión entre ejecuciones baja de χ²/gl = 2,06 a 0,91, una prueba que no usa el exacto. Resultado: 0,6936 ± 0,0036 (F6).

![Corrección de cada ejecución con sus hermanos](https://raw.githubusercontent.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026/1c996e6afcae7c565bbd1cef775033269c03c6ea/submissions/qversed/figuras/f6_correccion_por_ejecucion.png)

### Prueba final (29/11, mañana; regla en `reto4/qpu/REGLA_HERMANOS.md`, escrita antes de los datos)

Dos ejecuciones nuevas (`inyeccion_1` y `inyeccion_2`, una cuenta nueva cada una, ~4,5 min de QPU cada una). Cada una mide el
objetivo y 4 hermanos: 2 cercanos (3π/16 y 5π/16) y 2 Clifford (π/2 y π, calculables a cualquier tamaño). Todo se mide
dos veces, con el modelo de ruido aprendido y con ese modelo escalado al 70 %.

![Prueba final: el error del modelo cambia en cada ejecución; Clifford ≠ cercanos](https://raw.githubusercontent.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026/1c996e6afcae7c565bbd1cef775033269c03c6ea/submissions/qversed/figuras/f7_prueba_final.png)

- **La corrección por ejecución se confirma fuera de muestra (C3).** Las ejecuciones nuevas dan 0,6925 ± 0,009,
  compatibles con el 0,6936 de la noche anterior. Evaluación con el exacto, solo informativa: en las 2 nuevas, el χ²
  frente al exacto baja de 8,5 sin corregir a 1,7 al corregir.
- **Los hermanos Clifford no sustituyen a los cercanos (C4 refutado, p = 0,012).** Para escalar hacen falta hermanos casi
  Clifford.
- **El error del modelo cambia en cada ejecución.** El hermano en rx = π lo mide con ±0,0025: +0,023 en una ejecución y
  −0,031 en la otra, 15σ de diferencia. No era un criterio fijado de antemano; es una observación.
- **Inyección de sesgo: sin señal.** Escalar el modelo al 70 % movió el objetivo mucho menos de lo estimado (−0,014 y
  +0,019 frente a −0,045 previsto) y el ruido lo tapó. La estimación incluía errores de lectura, que corrige TREX y no
  dependen de la escala del modelo.

### Prueba de deriva: ¿de dónde viene el error del modelo? (29/11, 09:50; regla fijada antes de enviar)

En las dos cadenas de la prueba final repetimos las medidas de dos formas: (A) con el mismo modelo de las 09:25,
ejecutado media hora después, y (B) con un aprendizaje nuevo. El hermano π (exacto 1) mide el error del modelo con
±0,003.

![Prueba de deriva: hermano π en cada cadena, entonces, A y B](https://raw.githubusercontent.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026/1c996e6afcae7c565bbd1cef775033269c03c6ea/submissions/qversed/figuras/f8_deriva.png)

- **Cadena [57…128] → PROPIO DE LA CADENA.** +0,023 → +0,027 (A) → +0,019 (B). El error se reproduce con un aprendizaje
  nuevo y media hora después: es un fallo sistemático del modelo de Pauli-Lindblad en esa cadena.
- **Cadena [15…93] → MEZCLA.** Con el mismo modelo hay algo de deriva (−0,031 → −0,045, 3σ en 30 min). Con un
  aprendizaje nuevo, el error salta a +0,010 (10σ) y el objetivo se mueve +0,080 ± 0,018, solo por volver a aprender
  el modelo cinco minutos después.
- **Consecuencia práctica:** el error del modelo aprendido tiene una parte sistemática propia de la cadena y otra que
  puede cambiar mucho de un aprendizaje a otro. Ni fiarse de un aprendizaje ni volver a aprender lo arregla: hay que
  validar cada modelo dentro del mismo trabajo, que es lo que hacen los hermanos.
- Observación, no pre-registrada: cuando el modelo saltó, los hermanos cercanos se movieron en el mismo sentido que el
  objetivo y recogieron una parte del cambio (44 ± 19 %).

Otras figuras: [F2 notas del grader](https://raw.githubusercontent.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026/1c996e6afcae7c565bbd1cef775033269c03c6ea/submissions/qversed/figuras/f2_notas_grader.png) · [F3 espejo frente a circuito](https://raw.githubusercontent.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026/1c996e6afcae7c565bbd1cef775033269c03c6ea/submissions/qversed/figuras/f3_espejo_vs_circuito.png) · [F4 variantes y hermanos](https://raw.githubusercontent.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026/1c996e6afcae7c565bbd1cef775033269c03c6ea/submissions/qversed/figuras/f4_variantes_hermanos.png) · [F5 sesgo por cadena](https://raw.githubusercontent.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026/1c996e6afcae7c565bbd1cef775033269c03c6ea/submissions/qversed/figuras/f5_sesgo_por_cadena.png).

### Ejecuciones en hardware

Todas en `ibm_kingston`, salvo la primera (`ibm_fez`). Los IDs de aprendizaje y de Executor, con su configuración, están en [`results/jobs.json`](https://github.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026/blob/1c996e6afcae7c565bbd1cef775033269c03c6ea/results/jobs.json) (33 trabajos). Los envíos al grader, en [`reto4/resultados/qpu/envios_grader.json`](https://github.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026/blob/1c996e6afcae7c565bbd1cef775033269c03c6ea/reto4/resultados/qpu/envios_grader.json).

| Ejecución | Executor job ID | Método | Circuito C | Espejo M | Hermanos |
| --- | --- | --- | --- | --- | --- |
| ejecución 1 (fez) | `dc5fi4dhdvas73br3c2g` | SLC edge+TREX | 0,7138 ± 0,0223 | 0,9836 | — |
| rafa_2 | `dc5funthdvas73br3q30` | SLC edge+TREX | 0,6963 ± 0,0107 | 0,9920 | — |
| rafa_3 | `dc5gehlhdvas73br4drg` | SLC edge+TREX | 0,6696 ± 0,0088 | 0,9792 | — |
| miguel_1 | `dc5gsamq4uuc73aa95r0` | SLC edge+TREX | 0,6871 ± 0,0074 | 1,0093 | — |
| miguel_2 | `dc5h57ts2omc738gotlg` | SLC edge+TREX | 0,6770 ± 0,0070 | 0,9884 | — |
| miguel_3 | `dc5hu02nj2vs73dlho60` | SLC edge+TREX | 0,6923 ± 0,0064 | 0,9753 | — |
| PNA v1 | `dc5i7sanj2vs73dlie1g` | PNA node sin TREX | 0,7145 ± 0,0074 | 1,0045 | — |
| PNA v2 | `dc5jbrmq4uuc73aad3k0` | PNA node sin TREX | 0,6807 ± 0,0040 | 0,9711 | — |
| hermanos_1 | `dc5l78uq4uuc73aafeq0` | SLC edge+TREX | 0,6795 ± 0,0077 | 0,9614 | 2 |
| PNA v3 | `dc5lo0eq4uuc73aag6ag` | PNA node sin TREX | 0,6861 ± 0,0040 | 0,9546 | 2 |
| confirmacion_1 | `dc5mnv5hdvas73brd7hg` | SLC edge+TREX | 0,6892 ± 0,0071 | 0,9982 | 4 |
| confirmacion_2 | `dc5mo12nj2vs73dlogu0` | SLC edge+TREX | 0,7043 ± 0,0075 | 0,9846 | 4 |
| inyeccion_1 | `dc5u5adhdvas73brmeag` | SLC edge+TREX (s = 1 y 0,7) | 0,6985 ± 0,0122 | — | 4 + 4 |
| inyeccion_2 | `dc5u60lhdvas73brmf0g` | SLC edge+TREX (s = 1 y 0,7) | 0,6682 ± 0,0094 | — | 4 + 4 |
| deriva_a1 (aprendizaje de inyeccion_1) | `dc5uelqnj2vs73dm24k0` | ídem, 2048 aleat. | 0,6832 ± 0,0165 | — | 4 + 4 |
| deriva_a2 (aprendizaje de inyeccion_2) | `dc5ueols2omc738h9scg` | ídem, 2048 aleat. | 0,6601 ± 0,0123 | — | 4 + 4 |
| deriva_b1 (aprendizaje nuevo `dc5uee5s2omc738h9rvg`) | `dc5ugcinj2vs73dm277g` | ídem, 1536 aleat. | 0,6722 ± 0,0199 | — | 4 + 4 |
| deriva_b2 (aprendizaje nuevo `dc5ueeanj2vs73dm24bg`) | `dc5uh52nj2vs73dm285g` | ídem, 1536 aleat. | 0,7397 ± 0,0134 | — | 4 + 4 |

## Aplicabilidad fuera del hackathon

La mitigación basada en un modelo de ruido aprendido (PEC, SLC, PNA o TEM) solo es fiable si el modelo es correcto. Nuestros datos muestran tres cosas:
- el modelo falla de forma distinta en cada ejecución: en π/4, el sesgo va de −0,004 a +0,010 con SLC según la cadena;
- el espejo no lo detecta;
- 2–4 circuitos hermanos con respuesta calculable, en el mismo trabajo, sí lo detectan.

Esa es la pregunta de cualquier grupo que mida observables cuando ya no hay simulación clásica de referencia. Dos ejemplos reales:
- **BasQ e IBM-Euskadi (San Sebastián).** Primer IBM Quantum System Two de Europa, con un Heron de 156 qubits como el que usamos. Allí ya se ha hecho un cristal de tiempo discreto en 2D con 144 qubits (Switzer et al., *Nat. Commun.* 17, 605, 2026).
- **IBM y Algorithmiq.** En *Observable Estimation in the Absence of Classical Verification* ([arXiv:2607.25998](https://arxiv.org/abs/2607.25998)), validar el resultado se reduce a validar el modelo de ruido. Además, el [Quantum Advantage Tracker](https://quantum-advantage-tracker.github.io/trackers/observable-estimations) exige barras de error rigurosas.

Qué les dicen nuestros datos:
1. No usar el espejo como árbitro.
2. Gastar QPU en unos pocos hermanos antes que en más disparos.
3. Corregir con hermanos de la misma ejecución, nunca con un sesgo global.

**Comparación con el método clásico.** Con 15 qubits, el ordenador clásico gana: Statevector da el exacto. El valor del trabajo está en el protocolo de validación.

**Para escalar**, los hermanos tienen que seguir siendo calculables:
- ángulos casi Clifford dentro del cono de luz del observable. Los de Clifford puros (rx = π/2 y π) los probamos el
  29/11 y no sustituyen a los cercanos (C4 refutado, p = 0,012);
- varias cadenas en paralelo en el mismo circuito, porque la QPU se cobra por disparo y no por qubit, y el aprendizaje de
  ruido es ~1/3 del coste de cada ejecución (1,44 de 4,25 min, medido).

Es la misma familia de ideas que CDR ([Czarnik et al., *Quantum* 5, 592, 2021](https://doi.org/10.22331/q-2021-11-26-592)). Lo nuestro es la medida en hardware de que la calibración debe hacerse en la misma ejecución. El análisis completo está en el documento de aplicabilidad del equipo.

## Cómo reproducirlo

Todo se lanza desde la carpeta [`reto4/`](https://github.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026/tree/1c996e6afcae7c565bbd1cef775033269c03c6ea/reto4/) del repositorio (macOS o Linux; en Windows, `.venv\Scripts\python.exe` y `preparar_entorno.ps1`).

```bash
cd reto4
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python src/comprobar_entorno.py        # debe terminar con «ENTORNO OK»

# Análisis a partir de los datos guardados (sin QPU)
.venv/bin/python qpu/regla_v3.py                  # regla fijada: 0,6874 ± 0,0033 y criterios de confirmación
.venv/bin/python analisis/figuras.py              # las 6 figuras y la corrección por ejecución: 0,6936 ± 0,0036
.venv/bin/python qpu/regla_clifford.py inyeccion_  # C3 y C4 con las ejecuciones nuevas: valor 0,6934 ± 0,0033
.venv/bin/python qpu/regla_inyeccion.py            # prueba de inyección (sin señal)
.venv/bin/python qpu/regla_deriva.py               # prueba de deriva: cadena 1 sistemática, cadena 2 mezcla
.venv/bin/python analisis/figura_deriva.py . analisis/figuras/f8_deriva.png
.venv/bin/python analisis/figura_final.py . analisis/figuras/f7_prueba_final.png
```

Para repetir una ejecución en hardware (gasta minutos de QPU; ver [`reto4/INSTRUCCIONES_QPU.md`](https://github.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026/blob/1c996e6afcae7c565bbd1cef775033269c03c6ea/reto4/INSTRUCCIONES_QPU.md)):

```bash
# 1) La cuenta se guarda una vez con getpass y nunca va en el repositorio (ver INSTRUCCIONES_QPU.md, paso 2)
# 2) Prueba en seco: plan, cadena de qubits y tiempo de QPU estimado
QPU_HERMANOS=4 .venv/bin/python qpu/ejecutar_qpu.py
# 3) Envío real (aprendizaje de ruido + Executor con SLC, espejo y 4 hermanos)
QPU_DRY_RUN=no QPU_PERMITIDO=si IBM_INSTANCE="<tu CRN>" QPU_HERMANOS=4 QPU_NOMBRE=prueba_1 \
  .venv/bin/python qpu/ejecutar_qpu.py
# 4) Posprocesado cuando termine el trabajo
QPU_PERMITIDO=si IBM_INSTANCE="<tu CRN>" QPU_NOMBRE=prueba_1 .venv/bin/python qpu/posprocesar.py
```

PNA en hardware: [`reto4/src/pna/qpu_pna.py`](https://github.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026/blob/1c996e6afcae7c565bbd1cef775033269c03c6ea/reto4/src/pna/qpu_pna.py) (`plan` y `enviar`, con `PNA_VERSION=v3`). Las instrucciones están en `reto4/agentes/B/LANZAR_PNA.md`.

Versiones probadas: Python 3.12, qiskit 2.6.2, qiskit-ibm-runtime 0.52.1, qiskit-aer 0.18.4, qiskit-addon-slc 0.2.0, qiskit-addon-pna 0.2.0, samplomatic 0.21.0 (`reto4/requirements.txt`).

## Limitaciones y siguientes pasos

- **Solo 4 ejecuciones tienen hermanos.** Las otras 8 no se pueden corregir así.
- **Correcciones a posteriori.** La corrección global (nota 100) se decidió conociendo el exacto y no se reprodujo. La corrección por ejecución también nació a posteriori, pero el 29/11 se confirmó con 2 ejecuciones nuevas y una regla escrita antes; una de ellas repite la cadena de confirmacion_1 (aprendizaje nuevo), porque no quedaba ninguna cadena nueva sin qubits malos.
- **La prueba de inyección no tuvo potencia.** El sesgo inducido fue ~3 veces menor de lo estimado.
- **Interpolación en el ángulo.** Se supone que el sesgo de los hermanos varía de forma suave hasta π/4.
- **La incertidumbre real puede ser mayor.** La dispersión entre cadenas sugiere ±0,004–0,006.
- **Siguientes pasos:**
  - confirmar la corrección por ejecución con ejecuciones nuevas, fijando la regla antes;
  - mejorar el aprendizaje de ruido;
  - probar ZNE por plegado (independiente del modelo) y CDR.

## AI tools used

Usamos **Claude** (Anthropic) como asistente de programación y análisis. Cada envío a hardware lo aprobó una persona después de ver el plan (backend, circuitos, disparos, mitigación y segundos de QPU estimados).

- **Claude Code en modo multiagente.** Agente A (SLC), agente B (PNA) y agente C (scripts de QPU), cada uno en su rama, con un contrato común ([`reto4/INTERFAZ.md`](https://github.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026/blob/1c996e6afcae7c565bbd1cef775033269c03c6ea/reto4/INTERFAZ.md)) y la guía [`reto4/GUIA_MULTIAGENTE.md`](https://github.com/Rafx2223/Entangle_Qiskit_Fall_Fest_2026/blob/1c996e6afcae7c565bbd1cef775033269c03c6ea/reto4/GUIA_MULTIAGENTE.md).
- **Barreras:**
  - una guarda de código impide enviar al hardware sin `QPU_PERMITIDO=si`;
  - ninguna clave de API pasó por los agentes ni por el chat: las cuentas se guardaron en local con `getpass`;
  - el valor exacto estaba prohibido para elegir.
- **Transparencia.** Enviamos 9 valores al grader, todos registrados con su descripción y anotando cuáles fueron informativos o *a posteriori*. Las reglas fijadas de antemano están en commits anteriores a los datos que evalúan.

## Licencia

Apache-2.0.
