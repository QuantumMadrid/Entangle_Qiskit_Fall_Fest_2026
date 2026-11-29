# docs/modules/rcs_xeb.md

## Estado

Implementación inicial en `../rcs_xeb/` (circuits.py, xeb.py, backend.py,
experiment.py), validada en `AerSimulator` ideal. Interfaz visual en
`../ui/app.py` (Streamlit) para ver el circuito, los resultados y el XEB
score paso a paso — ver "Hallazgo de implementación importante" más abajo
sobre por qué esa interfaz no llama a Qiskit directamente. Validado
también contra hardware real de IBM (2026-09-28, ver más abajo). Pendiente:
modelo de ruido de backend real en simulador (variante intermedia, ya no
crítica) y envío en modo batch. Ver Bloque 1 de `docs/ARCHITECTURE.md`
para el diseño completo y `docs/historial/TASKS.md` para el backlog.

## Validación contra hardware real de IBM (2026-09-28)

Primera ejecución contra un QPU real, con cuenta gratuita del usuario
(presupuesto de 10 minutos de ejecución). Backends disponibles en esa
cuenta: `ibm_fez`, `ibm_kingston`, `ibm_marrakesh` — los tres de 156
qubits, generación Heron. Se eligió `ibm_marrakesh` por tener 0 jobs en
cola en el momento de lanzar.

Dos corridas, subiendo los parámetros deliberadamente poco a poco
(nunca se saltó a un extremo — ver más abajo por qué):

| Corrida | Qubits/profundidad | XEB hardware real | XEB simulador ideal | Tiempo real |
|---|---|---|---|---|
| 1 (conservadora) | 8/16 | **0.928** | 1.287 | 13.5s |
| 2 ("buena", igual que el resto del proyecto en simulador) | 12/20 | **0.574** | 1.217 | 14.2s |

**Hallazgo propio con datos reales**: al subir de 8/16 a 12/20, el XEB
en hardware real cayó de 0.928 a 0.574 — cerca ya del límite inferior
aceptable (0.5). Confirma con evidencia empírica propia (no solo
teoría) que más qubits/profundidad acumulan más error real del
dispositivo (decoherencia, error de puerta, lecturas erróneas), y que
"más profundidad" no ayuda en hardware real de la misma forma en que
ayuda a que el XEB *ideal* converja a 1 (tabla de arriba). Con dos
puntos no se puede trazar una curva fiable de degradación de
`ibm_marrakesh`, pero sí queda claro que seguir subiendo sin pasos
intermedios arriesgaría salir del rango válido directamente — por
eso se descartó explícitamente ir a "máxima profundidad y 32 qubits" de
golpe cuando se propuso (ver también el motivo aparte, más fuerte: a 32
qubits el propio cálculo de XEB en `xeb.py` simula el circuito ideal
como vector de estado completo, inviable en memoria — 2³² amplitudes,
del orden de decenas de GB solo para el vector de estado, sin contar el
diccionario de probabilidades que también construye el código).

Las dos corridas se llevaron además por todo el pipeline del proyecto
(Bloques 2 y 3: validación de semilla, ataque PGD, defensa con
randomized smoothing), comparando en paralelo la misma ejecución con una
semilla de `AerSimulator`. Documentación completa, con metadata íntegra
y el circuito exacto ejecutado (QASM3 + diagrama) de cada corrida, en
`../hardware_comparison/`. Conclusión relevante para el framing del
proyecto (coherente con D7): en la corrida 1 la defensa con la semilla
cuántica recuperó la identidad correcta y la del simulador no, en una
votación muy reñida; en la corrida 2 las dos la recuperaron. Ninguna de
las cuatro ramas llegó nunca a un certificado formal. Es variación
esperable entre realizaciones de ruido igualmente válidas, no evidencia
de que el origen cuántico del ruido sea "mejor" defendiendo — ver el
detalle completo en `../hardware_comparison/README.md`.

**Segunda corrida (mismo día, tarde) — variabilidad real entre
backends.** Una revisión externa señaló que, a esta escala de circuito,
un XEB alto es falsificable sin hardware cuántico si no se registra qué
trabajo concreto se ejecutó y cuándo (ver "Límite más importante" en
`docs/project.md`). Se amplió `run_experiment` (`experiment.py`) para
capturar `job_id` y marca de tiempo de envío en cada `CircuitScore`, y
se relanzó la generación de semillas de `../seed_pool/` con esa
captura, un número fijo de intentos (no adaptativo — ver el motivo
completo en `../seed_pool/README.md`) y medición de latencia
bloque-de-Bitcoin→envío. Resultado inesperado y honesto: **0 de 5
intentos validaron contra `ibm_kingston`** (elegido por tener la cola
más corta ese momento) — el mismo circuito exacto (mismo bloque de
Bitcoin, corrida más rápida que el intervalo entre bloques) dio XEB
entre 0.356 y 0.457 las cinco veces, siempre por debajo del umbral de
0.5. Frente al 0.79-0.89 que dio `ibm_marrakesh` con los mismos
parámetros unas horas antes, esto confirma que **los tres backends de
156 qubits (misma generación Heron) no son intercambiables entre sí sin
más** — la fidelidad real depende del backend concreto y del momento
(calibración), no solo de los qubits/profundidad del circuito. Latencia
bloque→envío medida en esa corrida: 2.96-5.47s (media 4.09s) — indicio,
no prueba criptográfica, de que no hubo ventana cómoda para fabricar
una respuesta clásicamente antes de comprometerse al circuito.

**Tercera corrida (mismo día, más tarde) — la variabilidad es también
temporal, no solo entre backends.** Al regenerar la reserva de
`../seed_pool/` con D19 (semillas combinadas con drand + Bitcoin, ver
más abajo), `ibm_marrakesh` — el mismo backend que había dado XEB
0.79-0.89 esa misma mañana — dio esta vez **0.50-0.72** (7/8 intentos
validaron; uno quedó justo por debajo del umbral, en 0.471). Confirma
con un segundo dato independiente lo que la corrida anterior ya
sugería: la calibración de un dispositivo real cambia de una hora a
otra, no es solo que backends distintos rindan distinto entre sí.

**D19 — combinación con drand.** Cada semilla certificada ya no
depende solo de la medición cuántica: se mezcla por hash con una ronda
pública de drand (League of Entropy) y con el mismo hash de Bitcoin que
decide el circuito. Módulo nuevo `seed_management/drand_beacon.py`,
mismo patrón que `public_seed.py` (HTTPS a una API pública, nunca cae
en silencio a un valor arbitrario si falla). Motivo y detalle completo
en D19 de `docs/DECISIONS.md` y en `docs/project.md` ("La tesis que sí se
sostiene").

## Responsabilidad de este módulo

Generar circuitos de muestreo aleatorio (RCS), ejecutarlos contra un
backend (simulador o QPU real de IBM, intercambiable), y calcular la
métrica de cross-entropy benchmarking (XEB) que sirve como evidencia de
calidad de muestreo cuántico.

## Interfaz esperada (a definir al implementar)

- Entrada: número de qubits, profundidad, número de instancias de
  circuito, número de shots, backend (objeto Qiskit intercambiable).
- Salida: bitstrings observados + XEB fidelity score + metadata (backend
  usado, timestamp, parámetros del circuito).
- La salida de este módulo es la entrada del módulo `drbg_seeds` (los
  bitstrings que superan el umbral de fidelidad se convierten en semilla).

## Decisiones de diseño relevantes (ver docs/DECISIONS.md para el detalle completo)

- D4: se usa XEB, no el protocolo completo de Certified Randomness —
  inviable en el tiempo del hackathon.
- D6: el backend debe ser intercambiable por parámetro desde el primer
  commit.

## Notas de implementación pendientes

- Rango de qubits: 15–25 (límite superior dado por la viabilidad de
  simular clásicamente la distribución ideal).
- Validar primero en `AerSimulator` con modelo de ruido del backend
  objetivo antes de cualquier envío a hardware real.
- Usar Qiskit Runtime Sampler en modo batch para minimizar tiempo de cola.

## Tercer hallazgo — qué circuito se ejecuta debe decidirse públicamente

Añadido `public_seed.py`: la semilla que decide *qué circuito RCS se
genera* (qué rotaciones, qué entrelazamiento) ahora puede derivarse del
hash del último bloque de Bitcoin minado, en vez de un entero elegido a
mano. Motivo (ver D11 en `docs/DECISIONS.md`): si el equipo elige la
semilla arbitrariamente, no hay forma de que un verificador externo
confíe en que no se eligió un circuito "fácil" a propósito. El coste del
proof-of-work hace que nadie pueda elegir ese hash a su conveniencia, y
es el mismo patrón que usa el protocolo VRS citado en `docs/ARCHITECTURE.md`
(Quantinuum/JPMorganChase).

Importante: esto decide **qué circuito se ejecuta**, no la semilla
validada por XEB final del proyecto — esa sigue siendo el resultado de
ejecutar ese circuito y verificarlo con XEB (Bloque 2, `drbg_seeds`).

La interfaz (`../ui/app.py`) expone un selector "Manual (desarrollo)" vs
"Hash de blockchain (auditable)"; en modo público muestra la altura y el
hash del bloque usado, con enlace de verificación.

## Hallazgo de implementación importante

Las puertas de un qubit del generador (`circuits.py`) deben tener ángulo
**continuo** aleatorio (`rx`/`ry`/`rz` con ángulo en [0, 2π)), no un
conjunto discreto de puertas Clifford (sx/x/y/z/h). Un circuito construido
solo con puertas Clifford (incluyendo `cx` para el entrelazamiento) es un
circuito estabilizador, simulable en tiempo polinómico clásico
(Gottesman-Knill) — anula el propósito de RCS como fuente de dificultad
clásica certificable. Se detectó porque el XEB score daba valores
erráticos (de ~0 a 3.0) en vez de converger a 1.0 en simulador ideal.

También se confirmó experimentalmente que el XEB score sobre circuito
ideal (sin ruido) converge a 1.0 al aumentar la profundidad (efecto de
"scrambling" hacia estadística Porter-Thomas), no es instantáneo con
pocas capas:

| depth | XEB medio (14 qubits, sim. ideal) |
|---|---|
| 8  | 3.84 |
| 12 | 1.78 |
| 20 | 1.12 |
| 30 | 0.99 |

Implicación para el diseño final: con el rango 15–20 capas sugerido en
`docs/ARCHITECTURE.md`, el XEB de un circuito ideal en simulador **todavía no
converge del todo a 1.0** — conviene acercarse al extremo alto del rango
(o algo por encima) para el experimento final, y tenerlo en cuenta al
interpretar el score obtenido contra hardware real (un score bajo puede
venir tanto de ruido del hardware como de profundidad insuficiente).

## Segundo hallazgo — Qiskit no se puede llamar desde el hilo de Streamlit

Al construir la interfaz visual (`../ui/app.py`), llamar directamente a
`run_experiment` desde el script de Streamlit producía un **segmentation
fault** reproducible al 100%, tanto en `streamlit run` real como con
`streamlit.testing.v1.AppTest`. Diagnóstico con `faulthandler`: el crash
ocurre dentro de `QuantumCircuit.__init__`, específicamente al construir
`CircuitData()` (el núcleo de la librería implementado en Rust).

Causa: Streamlit ejecuta el script de la app en un **hilo secundario**
(`ScriptRunner thread`), no en el hilo principal del intérprete. El
núcleo en Rust de Qiskit no tolera bien ejecutarse ahí. Se descartaron
como solución:
- Variables de entorno para limitar hilos de OpenMP/rayon
  (`OMP_NUM_THREADS=1`, `RAYON_NUM_THREADS=1`) — no cambiaron nada.
- Aumentar el stack size del hilo (`threading.stack_size(...)`) — no
  cambió nada, así que no es un problema de desbordamiento de pila.
- `multiprocessing` con contexto `spawn` — falla por un motivo distinto:
  Streamlit hace que `__main__` apunte al archivo de la app, así que
  `spawn` reintenta re-ejecutar **todo el script de Streamlit** dentro
  del proceso hijo, y ese código falla porque el hijo no tiene contexto
  de sesión.

**Solución adoptada**: `rcs_xeb/cli_worker.py` es un script standalone
(`python -m rcs_xeb.cli_worker`) que se invoca vía `subprocess` (ver
`rcs_xeb/runner.py`) — un intérprete de Python completamente nuevo, sin
relación con el proceso de Streamlit. Hace *todo* el trabajo de Qiskit
ahí dentro, incluido dibujar el diagrama del circuito, y devuelve solo
datos planos (JSON + PNG en base64) por stdout. `ui/app.py` nunca importa
Qiskit ni maneja un objeto `QuantumCircuit` directamente.

**Regla a mantener según se añadan más pantallas a la interfaz** (Bloque
2 y 3 también tendrán su propia vista): cualquier código que llame a
Qiskit debe vivir en un worker de subproceso, nunca ejecutarse en línea
dentro de un script de Streamlit. Hay un test de regresión para esto en
`../tests/test_ui_app.py`.
