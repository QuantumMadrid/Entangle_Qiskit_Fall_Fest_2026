# docs/historial/PROGRESS.md

Log de progreso por sesión. Añadir una entrada nueva al principio (orden
cronológico inverso) cada vez que se cierre un bloque de trabajo.

---

## Sesión 19 — Corrección de contradicciones entre textos de cara al público y decisiones (2026-11-28)

**Estado**: segundo día del hackathon. Auditoría de coherencia entre la
interfaz, `docs/SYSTEM_OVERVIEW.md`, `docs/ARCHITECTURE.md`, el guion del pitch y
las decisiones D13–D22. El código ya era coherente con los documentos
técnicos; los textos de presentación se habían quedado atrás.

**Corregido**:
- "El ruido tiene que ser impredecible", "integridad demostrable
  matemáticamente" y "prueba física" (en contra de D17 y del "Límite más
  importante" de `docs/project.md`) → "registro auditable de dónde salió cada
  semilla". En `ui/app.py` (intro, diagrama del insider, resumen,
  conclusión, sección DP-SGD) y en `docs/SYSTEM_OVERVIEW.md`.
- Caso 2 del insider (`ui/app.py`): mezclaba sigma≈0 con degradar la
  semilla, y atribuía al XEB la protección contra la filtración. Ahora
  cada amenaza se asigna a su pieza: registro auditable (semilla
  sustituida), reserva cifrada de un solo uso (filtración), y sigma como
  configuración que la auditoría de la semilla no cubre.
- DP-SGD presentado como existente: subtítulo de la UI, diagrama de
  `docs/ARCHITECTURE.md` y `docs/SYSTEM_OVERVIEW.md` (en contra de D13).
- Originalidad "comprobar que el esquema funciona en IBM" (en contra de
  D14): `docs/ARCHITECTURE.md` y `docs/SYSTEM_OVERVIEW.md`.
- "Robustez certificada" sin matizar: límite del radio frente al ataque
  añadido en `docs/ARCHITECTURE.md` y `docs/SYSTEM_OVERVIEW.md`.
- Bitcoin "nadie pudo elegirlo (el PoW lo garantiza)" → compromiso
  público frente al equipo, no fuente incorruptible (D17).
- Datos desactualizados en `docs/ARCHITECTURE.md` (qubits, Nighthawk, etapa
  "QRNG Hadamard" inexistente) y notas posteriores en D15 (radio ya
  implementado) y D21 (cuota actual ~230s).
- `docs/PITCH.md` nuevo con el guion reescrito; sustituye al de la Sesión 0.

**Aclaración del usuario**: el token de IBM caducó, pero se puede crear
otra cuenta; el acceso a hardware real sigue disponible.

**Límite 1 (XEB falsificable) — D23 implementado**: se descartó
OpenTimestamps (su recibo no demuestra la hora hasta confirmarse en
Bitcoin, después de la ronda de drand) en favor de sellos RFC 3161 en dos
TSA independientes (FreeTSA, DigiCert). Tras ejecutar el circuito, el
hash de los counts con sal se sella y la ronda de drand es la primera
posterior al sello: aunque los counts fueran falsos, el operador no
puede elegir la semilla. Commit-reveal: counts y sal solo en la reserva
cifrada, exportables para auditar solo tras consumir la semilla.
Nuevo `seed_pool/verify_seed.py`. Modo `--simulator` en
`generate_pool.py`. Prueba real en simulador: 3/3 semillas, auditoría
superada, y un count alterado hace fallar compromiso, semilla y XEB.

**Hueco "abortar a conveniencia" — D24 implementado**: cada compromiso
se firma con una clave del proyecto (pública fijada en el repo) y se
publica en Rekor antes de la ronda de drand, que pasa a ser la primera
posterior a los tres sellos. `verify_seed.py --completeness` exige que
toda entrada de la clave en Rekor esté en el registro. Prueba real en
simulador contra Rekor staging: 3/3 semillas, auditoría superada (12
controles), y un intento quitado del registro se detecta.

**Nota de coordinación**: otra persona del equipo trabaja en
commit-reveal en una rama aparte; D23/D24 se solapan con ese trabajo y
hay que reconciliarlos cuando llegue su push.

**Pendiente**: decidir si el Bloque 1 se ejecuta en directo contra
hardware real durante la demo o se enseña una corrida guardada
(`docs/PITCH.md`). Regenerar la reserva real con D23+D24 cuando haya cuenta
nueva de IBM. Hueco 2 (ligar semilla e inferencia). Resto de límites.
Lista completa y ordenada en `docs/historial/TASKS.md`, "Prioridades para el cierre
del hackathon".

**Límites nuevos, textos corregidos**: (1) frente al operador la parte
cuántica no aporta a esta escala, la garantía es la de drand; frente a
terceros sí (`docs/project.md`, `docs/SYSTEM_OVERVIEW.md`, `docs/PITCH.md`, nota en D19).
(3) La demo es la versión digital del ataque de las gafas: corregidos el
diagrama ("neutraliza perturbaciones pequeñas"), el Caso 1 de la
interfaz y el guion. (4) `seed_pool/ejemplo_auditoria.md` con la salida
real del verificador sobre semillas de simulador, para enseñar D23+D24.

**Curva de coste de falsificación (`spoofing_cost/`)**: para reforzar la
propuesta de valor de la parte cuántica con datos. Ventana del operador:
23,5 s (mediana real de 65 jobs). Resultados en portátil: el circuito
actual se falsifica en 0,01 s; la cadena 1D no escala (MPS polinómico:
64 qubits en 186 s); la rejilla 2D sí escala de forma exponencial, pero en
Heron los SWAP hunden el XEB (0,025 a 25 qubits). Con rejilla nativa y
las mismas tasas de error, 49-64 qubits darían XEB 0,13-0,06. Hallazgo
lateral: la calibración guardada de `ibm_marrakesh` marca 26 operaciones
con error 1, que el modelo sustituye por la mediana.

**Primer lote real con D23+D24**: cuenta nueva de IBM conectada (mismos
tres backends Heron, cuota fresca). NUM_ATTEMPTS subido a 30 antes de
lanzar. 30/30 intentos validaron en `ibm_marrakesh` (XEB 0,585-0,843, mediana
0,70), 30 `job_id` distintos, 90 s de cuota facturada, 30 compromisos en
Rekor de producción y completitud verificada. Después se borraron de la reserva las 5 semillas sin
consumir que no tenían traza en Rekor: 4 de hardware de D22 (marcadas en
`generation_log.json` con `later_invalidated` y el motivo, nunca borradas
del registro) y 1 de simulador que la interfaz había guardado al pulsar
"Validar semilla" en el Bloque 2. La reserva queda con 30 semillas, todas
de hardware real y con el protocolo completo.

**Riesgo de la demo corregido**: el Bloque 2 guarda semillas de simulador
en la misma reserva que las de hardware, y el modo Real ofrecía por
defecto la más nueva: validar una en el Bloque 2 durante la demo habría
hecho consumir una semilla de simulador presentada como real. El modo
Real solo ofrece ahora semillas de backends `ibm_*`, y el desplegable
muestra el backend y si es auditable. Test adaptado.

**Ruta de producción probada**: se consumió a propósito una semilla real
(`2d1d09eb…`) para auditarla de punta a punta contra Rekor de producción:
12/12 controles. Además, con la cuenta de IBM, los counts del job
`dc5gafls2omc738gnrvg` coinciden exactamente con los comprometidos (2000
tiradas). `seed_pool/ejemplo_auditoria.md` regenerado con esta semilla.

**Ejemplos con semillas reales (`demo_examples/`)**: 9 semillas reales
consumidas para atacar y defender 9 parejas elegidas por regla, con los
parámetros de la demo. El ataque engaña al modelo en 9/9; la defensa
recupera la identidad en 4/9 (barrido anterior: 70-75%). Las 9 auditorías
pasan. Implicación para la demo: elegir la pareja en modo Ensayo antes
del pitch y no afirmar que la defensa funciona siempre. Quedan 20
semillas.

**D25, a raíz de una pregunta del usuario**: el auditor aceptaba un sello
de FreeTSA duplicado y etiquetado como DigiCert, y no comprobaba la hora
de envío declarada a IBM (una de 2020 pasaba). Arreglado: cada sello se
verifica solo contra la raíz de su TSA, y la hora de envío se comprueba
por coherencia con el sello y, con credenciales, contra el job en IBM
(hora, backend y counts). Las 10 auditorías publicadas siguen pasando.

**Cambio de enfoque del pitch**: se vende la auditabilidad del origen del
ruido, no la defensa. Se descartó afirmar que la manipulación por un
insider sea "imposible" (la garantía máxima es computacional, la
auditabilidad detecta pero no impide, y la filtración por quien tiene la
clave no la cubre ninguna auditoría).

**D26, hueco 2 cerrado en el código**: registro público de cada decisión
de la defensa, verificable recalculando la decisión desde la semilla
revelada; orden fijo de consumo; modelo con semilla fija. Tests sin red.
Un error de rutas hizo que un test escribiera en el repo; detectado y
limpiado. Con el visto bueno del usuario, se probó en producción: decisión
#1 (semilla `182a77a2…`, #34 → #7), publicada en Rekor, 9/9 controles al
auditarla. Quedan 19 semillas.

**Énfasis del pitch, a propuesta del usuario**: el valor está en que la
cuántica es la única tecnología capaz de certificar aleatoriedad sin
confiar en el dispositivo ni en quien lo opera. Formulado con precisión
(garantía computacional, no absoluta) y apoyado en las dos demostraciones
de 2025: CURBy (NIST, Bell, aleatoriedad pública) y RCS de
Quantinuum/JPMorganChase (aleatoriedad privada a distancia, la que
necesita una defensa). `docs/PITCH.md` reescrito de 1:20 a 3:30 alrededor de
esto, con la demo centrada en auditar una decisión (`verify_inference.py`)
y no en la defensa; nueva sección en `docs/SYSTEM_OVERVIEW.md` y CURBy en la
literatura de `docs/project.md`.

**Pestaña "Demo" en tres actos** (`ui/demo_tab.py`), a petición del
usuario (presentación de muy alto nivel: problema, solución): inicio (la
IA se puede engañar), nudo (la defensa funciona con azar, pero hay que
creérselo) y desenlace (la cuántica lo hace verificable: cadena de
custodia, auditoría en verde y manipulación de un insider en rojo). Una
franja arriba muestra en todo momento la etapa. La auditoría corre en un
subproceso (`verify_inference.py --json`): recalcular el XEB importa
Qiskit, que en el proceso de Streamlit y PyTorch provocaba un fallo de
segmentación. Barra lateral plegada al abrir. Revisada visualmente con
capturas de Chrome sin interfaz; tests nuevos y recuentos adaptados. Recordatorio: la API key de IBM se
pegó en el chat; conviene revocarla tras el hackathon.

---

## Sesión 18 — Preparar el repo para que se incorporen compañeros (2026-11-27)

**Estado**: primer día del hackathon. Se levantó la UI en local
(`streamlit run ui/app.py`, sin incidencias) y se auditó si el repo y
la documentación bastan para que alguien nuevo lo monte desde cero.
El repo estaba sincronizado con `origin/main` y sin cambios pendientes.

**Huecos encontrados**:
- No había `README.md` en la raíz. `CLAUDE.md` y `AGENTS.md` están
  pensados para agentes, no para personas.
- La instalación estaba repartida: el procedimiento de torch/facenet
  (conflicto de numpy con Qiskit) solo aparecía en
  `docs/modules/dp_smoothing.md`, y la configuración de la cuenta de IBM
  solo como relato en la Sesión 10.
- `tests/test_backend.py` (D22) fallaba en cualquier máquina sin
  credenciales de IBM válidas: 96 tests pasaban y ese fallaba.
- `CLAUDE.md` seguía diciendo "24–48h de desarrollo", cuando el plazo
  real han sido semanas.

**Cambios** (commit `50e9042`):
- `README.md` nuevo con la instalación (incluido el stack de ML), las
  credenciales de IBM (`save_account` con
  `channel="ibm_quantum_platform"`, comprobado contra
  qiskit-ibm-runtime 0.49), cómo lanzar la UI y los tests, qué no se
  versiona a propósito (reserva de semillas, su clave, checkpoints) y
  el orden de lectura de los docs.
- `tests/test_backend.py`: el test se salta con `pytest.skip` si
  `QiskitRuntimeService()` no se puede crear, en vez de fallar.
- `CLAUDE.md`: el plazo real sustituye al de 24–48h y el README pasa a
  ser el primer documento de la lista.

**Pendiente**:
- El token de IBM guardado en la máquina del usuario ya no es válido
  ("Unable to retrieve instances"). Hay que renovarlo con
  `save_account` antes de volver a usar hardware real.
- La reserva cifrada de semillas validadas por XEB solo existe en el
  portátil del usuario. Un clon nuevo empieza con la reserva vacía: si
  la demo se hace desde otra máquina, habrá que generar semillas allí
  (gasta cuota de IBM).

---

## Sesión 17 — Séptima revisión externa: regla de selección de backend por código (D22), lote grande de regeneración, hallazgo de calibración desfasada

**Estado**: cierre de los puntos de una séptima revisión externa —
riesgo de tener solo 3 semillas en la reserva, la selección de backend
de la 5ª corrida era manual/post-hoc (no una regla fijada de antemano),
sospecha de que el mal rendimiento de `ibm_kingston` pudiera deberse al
layout del transpilador más que al backend en sí, y tres fixes
editoriales menores en `docs/project.md`.

**D22 en `docs/DECISIONS.md`**: se comprobó primero, con datos reales, que
"elegir el backend con menor error medio de todo el chip" habría sido
una regla incorrecta — `ibm_kingston` tenía menor promedio de chip
(0.031) que `ibm_marrakesh` (0.051) pese a haber fallado 13/13 veces.
Se implementó en su lugar `pick_backend_by_layout_calibration()`
(`rcs_xeb/backend.py`): transpila el circuito real contra cada backend
candidato y compara el error medio de los acopladores físicos concretos
que el transpilador asignaría a ESE circuito — no el chip entero. Es
una regla fijada de antemano y aplicada por código, sustituyendo tanto
la selección por cola más corta (D18) como la selección manual
post-hoc de la Sesión 16. Test añadido (`tests/test_backend.py`,
contra la API real).

**Lote de regeneración, en dos tandas de 20 intentos fijos**: con la
regla D22 ya en el código, se lanzó un primer lote de 20 — la regla
eligió `ibm_marrakesh` las 20 veces (mismo snapshot de calibración
durante toda la ventana), pero el rendimiento real fue malo: XEB
0.15-0.27 en 19 de 20, **1/20** validó — peor que cualquier corrida
anterior de `ibm_marrakesh` en solitario. Antes de sacar conclusiones,
se verificó que no fuera un artefacto del propio código (cada intento
tiene `job_id` y timestamp reales, separados ~20-30s, sin indicio de
resultado cacheado) y se comprobaron las colas de los tres candidatos
(bajas: fez=2, kingston=6, marrakesh=1). Se lanzó un segundo lote de 20
a continuación — mismo patrón: `ibm_marrakesh` elegido las 20 veces,
XEB 0.16-0.32 en 17 de 20, **3/20** validó. Combinando ambos: **4/40
(10%)**, las 4 semillas validadas quedan en la reserva.

**El hallazgo — extensión de D18/D19 con datos más contundentes**: ni
siquiera una regla objetiva y fijada de antemano basada en calibración
del layout físico específico garantiza buen rendimiento, porque el
snapshot de calibración que publica IBM (`backend.properties()`) no se
actualiza de forma continua — puede quedar desfasado frente al estado
real del dispositivo durante varios minutos seguidos. La regla D22
sigue siendo mejor que las alternativas descartadas (cola más corta,
promedio de chip entero, selección manual), pero es la mejor política
verificable disponible, no una predicción fiable del rendimiento en el
momento exacto de ejecutar. Documentado así, sin suavizarlo, en D22,
`docs/project.md` y `seed_pool/README.md`.

**Diagnóstico del mal rendimiento de `ibm_kingston`**: parcialmente
resuelto — se confirmó que el promedio de chip entero es un mal
predictor (motivo real para implementar D22), pero no se hizo un
análisis forense completo qubit por qubit de por qué `ibm_kingston`
específicamente rinde peor; se priorizó diseñar la regla de selección
correcta sobre seguir investigando un backend que, de cualquier forma,
la nueva regla ya no elige.

**Cuota real actualizada**: +60.0s del primer lote y +60.0s del
segundo, verificados por `job.metrics()` — total verificado con
precisión **195.0s** sobre los 65 trabajos con `job_id`, más la
estimación de ~36s de los 12 jobs anteriores a esa captura: **~230s de
los 600s** disponibles (~38%), corregido en `docs/project.md` y
`seed_pool/README.md`.

**Otros cierres de esta sesión**: los tres fixes editoriales señalados
en la revisión — un puntero "descrito más abajo" que en realidad
apuntaba a una sección anterior, corregido a "más arriba"; la sección
"Estado" ampliada para mencionar la regla D22 y la falta de anclaje
externo (OpenTimestamps) como pendientes explícitos; la referencia a
"las diez semillas de la reserva" en la sección de falsificabilidad se
revisó y ya es correctamente histórica (no implica que sigan en la
reserva actual). Suite completa de tests verificada tras los cambios en
`rcs_xeb/backend.py` y `seed_pool/generate_pool.py`: **95/95 pasan**.

---

## Sesión 16 — Regeneración final de la reserva + corrección de metodología de cuota (D21)

**Estado**: cierre de la decisión pendiente de la Sesión 15 (el usuario
eligió "regenerar la reserva una vez más" con el orden ya corregido, en
vez de seguir con OpenTimestamps o pasar directamente a la demo). En el
proceso se encontró un error de metodología propio, más importante que
la propia regeneración.

**Regeneración, en dos intentos más**: las 7 semillas de la Sesión 15
(orden vulnerable, D20) se borraron. Un primer intento con el orden ya
corregido, contra el backend elegido automáticamente por menor cola —
resultó ser `ibm_kingston` otra vez—, dio **0/8** (XEB 0.18-0.22, peor
que su propio 0/5 de antes). `ibm_kingston` acumuló así 13/13 fallos en
el día. Dado ese historial, se dirigió el siguiente intento
deliberadamente contra `ibm_marrakesh` (decisión declarada, hecha antes
de lanzar, no una selección retrospectiva) — **3/4** validaron, XEB
0.62-0.69. Esa es la reserva que queda: 3 semillas operativas.

**El hallazgo importante — D21**: uno de los jobs de esa corrida tardó
2074.6s "de reloj" según la medición del propio script (cola de
`ibm_marrakesh` cargada ese momento) — una cifra lo bastante extraña
como para comprobarla contra la fuente real en vez de asumirla.
`job.metrics()['usage']['qpu_charge_time_seconds']` dio **3 segundos**.
Confirma que todas las cifras de "cuota real acumulada" citadas hasta
ahora en el proyecto (docs/project.md, seed_pool/README.md,
hardware_comparison/README.md, y las entradas anteriores de este mismo
fichero) medían tiempo transcurrido (incluye cola), no tiempo de
ejecución facturado — que es lo único que IBM descuenta del
presupuesto de la cuenta gratuita.

**Corrección aplicada**: se consultó la métrica real de facturación
para los 25 jobs con `job_id` registrado — suma exacta **75.0s**. Los
12 jobs anteriores a esa captura no se pueden verificar con precisión;
estimados por el mismo orden de magnitud (~3s cada uno), dando un total
aproximado de **~110s de los 600s disponibles (~18%)** — muy lejos de
las cifras (llegaron a superar 2800s por el método de medición
anterior) que se habían ido citando. Corregido en `docs/project.md`,
`seed_pool/README.md` y `hardware_comparison/README.md`. Las entradas
anteriores de este mismo `docs/historial/PROGRESS.md` (Sesiones 12, 14, 15) se dejan
tal cual, como registro de lo que se reportó en su momento — esta
entrada es la corrección, no una reescritura de la historia.

**Nota sobre el propio proceso de esta sesión**: hubo un corte de turno
por límite de uso a mitad de la investigación del error de cuota
(justo después de confirmar los 3s reales del primer job, antes de
sumar los 25). Se retomó sin perder el hilo — el propio hallazgo (y la
necesidad de verificarlo bien antes de corregir cifras por todo el
proyecto) es la razón por la que esta sesión quedó separada de la 15
en vez de fusionarse con ella.

---

## Sesión 15 — Sexta revisión externa: fallo real en D19 (orden de revelado), correcciones de referencias

**Estado**: una sexta revisión, sobre lo hecho en la Sesión 14, encontró
un fallo real — no de redacción — introducido por la propia
implementación de D19: `generate_pool.py` pedía la ronda de drand
*antes* de ejecutar el circuito. Como el operador controla de hecho los
counts cuánticos a esta escala (D18), ese orden permitía, en teoría,
ver drand y Bitcoin primero y fabricar counts a conveniencia — la
combinación no aportaba nada frente a ese adversario concreto.
Verificado contra el código antes de aceptarlo (no solo el argumento).

**D20 en `docs/DECISIONS.md`**: corregido el orden (`generate_pool.py`
ejecuta el circuito antes de pedir drand) — cierra la versión ingenua
del problema, no del todo: sin compromiso de los counts anclado
externamente (p.ej. OpenTimestamps), sigue dependiendo de que el equipo
reporte el orden con honestidad. Documentado así, sin suavizarlo, en
`docs/project.md` y en el propio código. Manejo de errores ajustado: si
drand falla *después* de gastar cuota real (ejecutar el circuito), el
intento queda igual registrado en `generation_log.json`, no se pierde
por una excepción sin capturar.

**Cinco detalles menores, todos corregidos**:
1. Umbral de XEB `[0.5, 1.5]` ahora explícito en el Bloque 1 de
   `docs/project.md` (antes solo "rango establecido"), con nota honesta de
   que ninguno de los dos límites está validado estadísticamente ni se
   acepta sobre una cota de confianza (a diferencia de Clopper-Pearson
   en Bloque 3) — sobre el valor puntual, con la incertidumbre que eso
   implica a shots finitos.
2. Reordenada cronológicamente la sección "Validación en hardware real"
   de `docs/project.md`: antes la regeneración de la reserva aparecía antes
   que la corrección de la que depende.
3. Presupuesto final corregido para incluir las cinco corridas reales
   (312.0s de 600s), no solo algunas.
4. Añadida la matización del orden de revelado también en
   "Planteamiento" (la tesis de drand), no solo en el código.
5. Documentada, sin implementar, la idea de guardar la calibración del
   backend (error de puerta/lectura) junto al `job_id` y comparar el
   XEB observado contra el predicho — explicaría con datos la deriva
   temporal ya encontrada, no solo documentarla como hallazgo.

**Decisión pendiente de este cierre**: la propia revisión recomienda
explícitamente parar de refinar el documento y pasar a la demo
(conectar la reserva + mostrar el EOT-PGD) — ver la pregunta al usuario
al final de esta sesión.

---

## Sesión 14 — Implementado: combinación con drand + regeneración de la reserva (D19)

**Estado**: cerradas las dos acciones de la quinta revisión que el
usuario aprobó (regenerar la reserva, combinar con drand) — las dos a
la vez, ya que la reserva se regeneró usando directamente el nuevo
mecanismo de combinación.

**`seed_management/drand_beacon.py` (nuevo)**: `fetch_latest_drand_round()`,
mismo patrón que `public_seed.py` para Bitcoin (HTTPS a la API pública
`api.drand.sh/public/latest`, nunca cae en silencio a un valor
arbitrario si falla). Probado contra la API real antes de integrarlo
(no se asumió el formato de la respuesta). Deliberadamente sin
verificación de la firma BLS de la ronda — mismo nivel de confianza que
ya acepta el proyecto para Bitcoin.

**`extraction.extract_xeb_validated_seed()` ampliada**: nuevos parámetros
`extra_entropy: bytes = b""` y `extra_entropy_sources: list[str] | None`,
mezclados en el mismo SHA-512 que ya condensaba los counts cuánticos —
`seed = SHA-512(counts ‖ extra_entropy)`. Por defecto vacío, no cambia
el comportamiento de ninguna llamada existente (verificado: los tests
originales siguen pasando sin modificar). `XebValidatedSeed` gana el
campo `extra_entropy_sources` (etiquetas, nunca los bytes de entropía).
6 tests nuevos (`test_seed_management.py` +4, `test_drand_beacon.py`
+2) — 94/94 en total.

**`seed_pool/generate_pool.py`**: cada intento ahora fija también una
ronda de drand (además del bloque de Bitcoin) antes de ejecutar el
circuito, y combina `extra_entropy = drand.randomness_bytes +
bytes.fromhex(bitcoin_hash)`. Si drand no responde, el intento aborta
—mismo criterio que con Bitcoin, nunca genera una semilla combinada a
medias en silencio. Registro (`generation_log.json`) cambiado de
"append al final de la corrida" a **incremental, tras cada intento** —
si algo interrumpe el script a mitad (p.ej. drand caído), los intentos
ya hechos no se pierden.

**Regeneración de la reserva**: las 10 semillas del proceso anterior a
D18 (sin `job_id`/timestamp, política de reintentos ya descartada) se
borraron de la reserva (`SeedStore.delete()`, no consumidas —
eliminadas explícitamente, revisado el contenido antes de borrar). 8
intentos fijos contra `ibm_marrakesh` (combinando drand + Bitcoin) — 7/8
validaron, XEB 0.50-0.72, 65.6s de cuota real. Hallazgo no buscado: el
mismo `ibm_marrakesh` había dado 0.79-0.89 esa misma mañana — confirma
con un segundo dato independiente que la variabilidad no es solo entre
backends distintos, también hay deriva temporal del mismo backend.

**Cuota real acumulada del proyecto**: 312.0s de 600s (~52%).

**Bug de formato encontrado y corregido de paso**: una edición anterior
de `docs/project.md` había partido la tabla comparativa en dos con un
párrafo insertado en medio — la fila "Coste de desplegar" quedaba fuera
de la tabla en el markdown renderizado. Corregido.

**Actualizado**: D19 en `docs/DECISIONS.md`; `docs/project.md` (nueva sección "La
tesis que sí se sostiene" en Planteamiento, reserva y regeneración
documentadas en Validación en hardware real, Estado); `seed_pool/README.md`
reescrito con el historial completo de las tres corridas (10/10 →
0/5 → 7/8, la primera ya borrada); `docs/modules/rcs_xeb.md` (deriva temporal
del mismo backend); `docs/modules/drbg_seeds.md` (interfaz ampliada).

---

## Sesión 13 — Quinta revisión externa: contradicciones propias + verificación de si los job_id de IBM son públicos

**Estado**: una quinta revisión, sobre los cambios de la Sesión 12,
encontró contradicciones reales introducidas por ir parcheando
`docs/project.md` por partes en turnos distintos — no errores de la revisión
anterior, errores propios de no releer el documento completo tras cada
cambio.

**Cinco correcciones de coherencia**:
1. "Límite más importante" decía que el código descartaba `job_id`/
   timestamp; "Validación en hardware real" decía que ya se capturaban
   — contradicción directa, dos secciones editadas en turnos distintos
   sin releer la otra. Reescrito en pasado ("hasta que se corrigió...").
2. La tabla comparativa (escrita antes que "Límite más importante" en
   el documento) decía "ver arriba" apuntando a una sección que en
   realidad está más abajo. Corregido a "más abajo".
3. "no capturado de forma consistente hasta esta sesión" — lenguaje
   interno de sesión que se coló en `docs/project.md`. Quitado.
4. El umbral de aceptación de XEB (`[0.5, 1.5]`) no aparecía explícito
   cerca de los números (0.928, 0.574, 0.36-0.46) que se comparan contra
   él. Añadido explícitamente, junto con los parámetros (8 qubits,
   profundidad 16) de la corrida 0/5 que antes quedaban implícitos.
5. Encontrado de paso, no señalado por la revisión: un desliz de
   terminología propio — "certificaron a la primera" en vez de
   "validaron a la primera" en texto escrito *después* del renombrado
   de la Sesión 11. Corregido.

**Hallazgo verificado, no solo corregido por pedirlo**: la revisión
sospechaba que los trabajos de IBM Quantum Platform son privados de
cada cuenta, y que por tanto un auditor externo no puede consultar un
`job_id` publicado por su cuenta. Se verificó contra la documentación
oficial de IBM (búsqueda web, no de memoria): recuperar un trabajo
(`service.job(job_id)`) requiere autenticación con rol de acceso a esa
instancia concreta — no existe consulta pública sin credenciales.
Confirma la sospecha. Se corrigió la afirmación "IBM da fe" en dos
sitios de `docs/project.md` (la tabla comparativa y "Límite más importante")
por algo más preciso: la raíz de confianza real es que el equipo
reporte el `job_id` con honestidad, verificable por un tercero solo si
el equipo concede acceso delegado o IBM confirma bajo petición expresa
— no una verificación independiente y unilateral.

**Nota honesta añadida**: las diez semillas de la reserva
(`seed_pool/`) se generaron *antes* de la corrección de `job_id`/
timestamp — ninguna las tiene capturadas. Si se usaran hoy en una
demostración, serían las semillas menos auditables del proyecto.
Documentado explícitamente en `docs/project.md`; no regeneradas todavía
(decisión de alcance pendiente con el usuario, ver más abajo).

**Dos sugerencias de la revisión que sí necesitan decisión del usuario,
no aplicadas todavía**: (1) añadir el EOT-PGD como "paso 5b" de la demo
en vivo (`ui/app.py`) — cambia el flujo principal, mismo criterio de
cautela que el modelo robusto; (2) combinar la semilla cuántica con una
ronda de drand y el hash de Bitcoin (`SHA-512(ronda_drand ‖ muestras
cuánticas ‖ hash_bitcoin)`) como tesis de valor positiva ("supuestos de
seguridad independientes, no competimos con drand, lo complementamos")
— funcionalidad nueva, no solo documentación.

---

## Sesión 12 — Cuarta revisión externa: falsificabilidad del XEB a esta escala, ataque adaptativo, comparación con beacons clásicos

**Estado**: una cuarta revisión externa (la más rigurosa de las cuatro
hasta ahora) encontró el hueco más importante de todo el proyecto: a
8-12 qubits, calcular la distribución ideal para puntuar XEB toma
milisegundos — la misma capacidad que necesitaría un operador que
quisiera fabricar counts falsos sin tocar hardware cuántico. Es
exactamente por lo que el protocolo completo de Certified Randomness
exige ventana temporal, y este proyecto no la tiene (D4). Se verificó
técnicamente antes de actuar: correcto, y confirmado contra el propio
código (`run_experiment()` nunca capturaba `job_id` ni timestamp).

**Acciones acordadas con el usuario** (multi-select, dos preguntas):
capturar job_id+timestamp (sí), cambiar la política de reintentos de
`generate_pool.py` (sí), medir latencia bloque→envío (sí), tabla
comparativa vs. beacons clásicos (sí), reconsiderar EOT-PGD (sí).

**1. `rcs_xeb/experiment.py`**: `CircuitScore` gana `job_id` y
`submitted_at` (ISO-8601 UTC), capturados justo tras `sampler.run()`,
antes de bloquear en `job.result()`. Propagado a
`hardware_comparison/run_comparison.py` y
`nist_sts_validation/generate_seed_and_noise.py`.

**2. `seed_pool/generate_pool.py` reescrito**: la versión anterior
reintentaba hasta conseguir `TARGET_POOL_SIZE` semillas, descartando en
silencio (solo consola) las que no validaban — exactamente el patrón de
"lanzar varias veces y quedarse con lo que convenga" que el compromiso
de Bitcoin pretendía evitar. Ahora: número de intentos FIJO
(`NUM_ATTEMPTS`), decidido antes de empezar, y cada intento —válido o
no— queda en `generation_log.json` de forma permanente (nunca se
sobrescribe). Mide además la latencia entre fijar la semilla pública y
enviar el job.

**3. `dp_smoothing/eot_attack.py` (nuevo)**: ataque EOT-PGD adaptativo
— Athalye et al. 2018 / SmoothAdv (Salman et al. 2019) — que promedia
el gradiente sobre copias con ruido de la misma σ que la defensa, sin
necesitar los bits del DRBG del defensor (solo σ, pública por diseño).
Tests en `tests/test_eot_attack.py` (5 tests, mismo patrón que los de
`attack.py`). Script de comparación
`hardware_comparison/eot_attack_comparison.py`, reutilizando una
semilla ya validada (reconstrucción determinista, sin gastar cuota).

**4. Tabla comparativa vs. drand y el beacon de NIST**, añadida a
`docs/project.md`: qué garantiza cada uno, en qué confías, coste de
desplegar. Conclusión honesta explícita: frente a drand en concreto
(gratuito, distribución de confianza entre operadores independientes),
el proyecto no ha demostrado que la fuente cuántica aporte una
propiedad que drand no ofrezca ya más barata — pregunta abierta, no
respondida a favor del proyecto por defecto.

**Resultados, con datos reales**:

- **Comparación de ataques** (local, gratis, mismo par que el resto de
  la sesión — id#0→#5, ε=0.02, σ=0.045): el ataque no adaptativo da un
  voto repartido sin mayoría clara (123/300, CERTIFY abstiene); el
  EOT-PGD (15% más L2, 6× más cómputo) derrota la defensa con mucha más
  claridad — 201/300 votos (67%) hacia la identidad falsa, y CERTIFY
  certifica un radio de 0.0101 para esa clase falsa (no cubre la
  distancia real del ataque). El certificado no está mal — certifica
  correctamente que esa predicción (incorrecta) es estable en una bola
  pequeña. Confirma lo que predice la literatura: un ataque consciente
  de la defensa es más efectivo que uno que no lo es.
- **Corrida real con la política nueva**: 5 intentos fijos contra
  `ibm_kingston` (cola más corta en ese momento) — **0/5 validaron**.
  Mismo circuito exacto (mismo bloque de Bitcoin) las 5 veces, XEB entre
  0.356 y 0.457 siempre por debajo de 0.5 — evidencia real de que
  `ibm_kingston` tiene peor fidelidad que `ibm_marrakesh` para este
  circuito en ese momento: los backends de la misma generación (Heron,
  156 qubits) no son intercambiables sin más. Los 5 intentos quedan
  registrados en `generation_log.json`, ninguno se descartó. Latencia
  bloque→envío: 2.96-5.47s (media 4.09s) — indicio, no prueba, de que no
  hubo ventana para fabricar una respuesta clásicamente. 141.2s de
  cuota real consumidos en esta corrida.
- **Cuota real acumulada del proyecto**: 246.4s de 600s (~41%).

**Actualizado**: `docs/project.md` (nueva sección "Límite más importante" en
Alcance real, tabla vs. beacons, ataque adaptativo documentado, sección
de hardware real ampliada), `docs/modules/rcs_xeb.md` (variabilidad entre
backends), `docs/modules/dp_smoothing.md` (hallazgo del EOT-PGD),
`seed_pool/README.md` (segunda corrida completa).

**Incidencia técnica de la sesión, no del proyecto**: el clasificador de
seguridad de Bash (parte de la infraestructura de Claude Code, no del
proyecto) estuvo caído de forma intermitente durante buena parte de
esta sesión, cortando el turno una vez tras 10 reintentos fallidos
seguidos. El usuario cambió a aprobación manual de cada comando para
poder seguir trabajando mientras tanto.

---

## Sesión 11 — Renombrado "semilla certificada" → "semilla validada por XEB" en todo el repo

**Estado**: una tercera revisión externa (sobre la sección "Validación en
hardware real" de `docs/project.md`) señaló un problema de precisión más
grave de lo que parecía a primera vista: el propio `docs/project.md` ya
admite que "XEB proporciona evidencia de la fidelidad del muestreo... no
una prueba de que los bits sean criptográficamente aleatorios ni una
certificación criptográfica completa" — y a la vez seguía llamando
"semilla **certificada**" al resultado. En la literatura que el propio
proyecto cita (Aaronson, Quantinuum/JPMorganChase), "certified
randomness" tiene un significado técnico específico (protocolo con cota
de min-entropía demostrada y verificación clásica) que este proyecto
explícitamente no implementa (D4). Se preguntó al usuario el alcance de
la corrección (solo prosa vs. renombrar también el código) — eligió
renombrar también el código.

**Alcance del renombrado** (no solo `docs/project.md` — todo el repo):
`CertifiedSeed` → `XebValidatedSeed`, `extract_certified_seed` →
`extract_xeb_validated_seed` en `seed_management/` y en todos sus
consumidores (`rcs_xeb/`, `ui/app.py`, `nist_sts_validation/`,
`hardware_comparison/`, `seed_pool/`, tests). Variables y claves JSON
derivadas (`certified_seed_id`/`certified_seed_sha256` →
`xeb_seed_id`/`xeb_seed_sha256`, variable local `certified` → `xeb_seed`)
renombradas también, incluidos los `metadata.json` YA generados en
`hardware_comparison/output_*/` (reescritos con las claves nuevas,
verificado que `photo_pair_sweep.py::reconstruct_seeds()` sigue leyendo
esos ficheros y reconstruyendo las 4 semillas exactas después del
cambio). Botón de la interfaz "Certificar semilla" → "Validar semilla"
(y su variable `certify_clicked` → `validate_clicked`, distinta del
`certify_clicked` del botón de Cohen et al. en Bloque 3, que sí sigue
llamándose así porque ese uso es correcto).

**Regla aplicada de forma consistente, no solo en el código**: distinguir
en cada frase si "certificar/certificación" se refería (a) a la semilla
del Bloque 1/2 — renombrado a "validar/validación por XEB" — o (b) al
procedimiento CERTIFY de Cohen et al. (radio de robustez certificado,
Bloque 3) o a un nombre propio externo (protocolo "Certified Randomness"
de Quantinuum/JPMorganChase, el paper de Cohen et al., "certificación
regulatoria" en el sentido bancario/gubernamental de D15) — estos
últimos se dejaron sin tocar por ser terminología correcta y ya
establecida en la literatura citada. Aplicado a mano, fichero por
fichero, no con un `sed` ciego de todo el repo, precisamente para no
romper esta distinción: `CLAUDE.md`, `AGENTS.md`, `docs/SYSTEM_OVERVIEW.md`,
`docs/ARCHITECTURE.md`, `docs/DECISIONS.md` (D4/D5/D7/D12/D13/D14/D15), `docs/historial/TASKS.md`,
`docs/modules/rcs_xeb.md`, `docs/modules/drbg_seeds.md`, `docs/modules/dp_smoothing.md`,
los tres README de experimentos, y `docs/project.md`. La marca del proyecto
("Randomness certificada", título de la app en `ui/app.py` y usada en
toda la narrativa del pitch) pasó a **"Randomness auditable"** — más
preciso además de evitar la confusión: es literalmente la propiedad que
el proyecto reivindica (D7), no la que evitaba reivindicar.

**Verificación**: los 83 tests de la suite completa pasan después del
renombrado (`pytest tests/`, incluidos los de `test_ui_app.py` que
comprueban los textos exactos de los botones y mensajes de éxito, ya
actualizados). Un `grep` final de "certif" en todo el repo confirma que
lo único que queda son referencias legítimas de Bloque 3 (Cohen et al.)
o nombres propios externos.

**Encontrado y corregido de paso**: la Sesión 10 (más abajo) se había
insertado por debajo de la Sesión 9 en vez de encima — orden
cronológico invertido respecto a la convención de este fichero.
Reordenado.

---

## Sesión 10 — Primera ejecución real contra hardware de IBM

**Estado**: el usuario obtuvo una cuenta gratuita de IBM Quantum
Platform (10 minutos de cuota de ejecución) y pidió la primera corrida
real, documentada, comparando la semilla obtenida en hardware real
contra la misma obtenida en `AerSimulator` — llevando ambas por todo el
pipeline (ataque + defensa), no solo el Bloque 1.

**Credenciales**: guardadas por el usuario vía `QiskitRuntimeService.
save_account(...)`, pegando el token y el CRN directamente en la
conversación (decisión explícita del usuario tras que se le advirtiera
del riesgo). Manejo: escrito a un script temporal en el scratchpad de la
sesión (nunca en el repo), ejecutado una vez, borrado inmediatamente
después. Verificado que `~/.qiskit/qiskit-ibm.json` quedó creado sin
volver a mostrar el token en ningún momento posterior.

**Backends disponibles en la cuenta**: `ibm_fez`, `ibm_kingston`,
`ibm_marrakesh` (156 qubits, Heron, los tres) — consultado sin gastar
cuota (`service.backends()` con `pending_jobs`). Elegido `ibm_marrakesh`
por tener 0 jobs en cola.

**Experimento nuevo**: `hardware_comparison/run_comparison.py` — no
reutiliza `nist_sts_validation/generate_seed_and_noise.py` tal cual
porque el objetivo era distinto (comparar dos backends con el MISMO
circuito, no expandir una sola semilla para NIST STS). Genera una única
semilla pública de circuito (hash de Bitcoin), construye el mismo
circuito para las dos ramas, ejecuta en `ibm_marrakesh` y en
`AerSimulator`, valida ambas semillas, entrena el mismo modelo que
`ui/app.py`, ataca una foto una sola vez (PGD, id #0→#5, ε=0.02), y
defiende esa misma imagen atacada con cada semilla por separado (voto
empírico de 300 muestras + `certify_radius` formal). Todo documentado en
`hardware_comparison/README.md` y `hardware_comparison/output/`
(circuito en QASM3 + diagrama, imágenes, `metadata.json` completo — sin
publicar los 512 bits de ninguna semilla en claro, solo su sha256, mismo
criterio que `nist_sts_validation/`).

**Confirmación antes de gastar cuota**: parámetros (8 qubits, profundidad
16, 2000 shots, `ibm_marrakesh`) acordados explícitamente con el usuario
en el turno anterior, antes de lanzar. Coste real: 13.5s de los 10
minutos disponibles.

**Resultado**: XEB hardware real = 0.928 (13.5s); XEB simulador ideal
(mismo circuito) = 1.287 — ambos dentro de `[0.5, 1.5]`, la diferencia
es el comportamiento ya documentado de convergencia de XEB con la
profundidad (`docs/modules/rcs_xeb.md`), no una señal de que un backend sea
"mejor". Con la semilla cuántica, el voto empírico de la defensa
recuperó la identidad correcta (112/300 votos); con la del simulador,
no (104/300, con la correcta muy cerca en segundo lugar con 97).
Ninguna de las dos llegó a un certificado formal (`CERTIFY` abstuvo en
ambas, pA̅≈0.30). Interpretación aplicada en la documentación (coherente
con D7): esto no demuestra que el origen cuántico del ruido sea mejor
defendiendo — es la varianza esperable entre dos realizaciones de ruido
igualmente válidas en una votación reñida, y es precisamente ese punto
(no una demo "limpia") lo que se documentó sin suavizar.

**Actualizado**: `docs/historial/TASKS.md` (tres pendientes del Bloque 1 cerrados o
matizados), `docs/modules/rcs_xeb.md` (nueva sección de validación en
hardware real).

**Segunda corrida, a petición del usuario ("¿no deberíamos aumentar a 32
qubits y máxima profundidad?")**: respondida con datos, no solo opinión
— 32 qubits rompe directamente el cálculo de XEB (`rcs_xeb/xeb.py`
simula el circuito ideal como vector de estado completo vía
`Statevector`, y además construye un diccionario de Python con las 2ⁿ
probabilidades una por una; a 32 qubits eso es ~4.300 millones de
entradas, muy por encima de lo que cualquier máquina normal puede tener
en memoria — no es "lento", es un `MemoryError` casi garantizado, y es
exactamente el techo de ~25-30 qubits que ya fijaba D4/ARCHITECTURE.md).
"Máxima profundidad" tampoco es gratis en sentido contrario: ayuda a que
el XEB *ideal* converja a 1, pero en hardware real acumula más error y
puede tirar el XEB observado hacia 0. Se propuso en su lugar 12
qubits/profundidad 20 (los parámetros "buenos" que ya usa el resto del
proyecto en simulador) como paso intermedio, confirmado por el usuario
vía `AskUserQuestion`.

Resultado, con datos reales que confirman la advertencia: XEB en
hardware real cayó de 0.928 (corrida 1, 8/16) a **0.574** (corrida 2,
12/20) — cerca ya del límite inferior aceptable (0.5). Confirmación
empírica propia del trade-off profundidad↔ruido en hardware NISQ, no
solo teórica. La defensa con las dos semillas de la corrida 2 sí
recuperó la identidad correcta en el voto empírico (a diferencia de la
corrida 1, donde solo lo hizo la semilla cuántica) — ninguna de las
cuatro ramas (dos corridas × dos semillas) llegó nunca a un certificado
formal. Cuota real acumulada: 27.7s de 600s (~4.6%).

Reestructurado `hardware_comparison/` para no perder ninguna corrida:
cada combinación de parámetros escribe en su propia carpeta
`output_<qubits>q_depth<depth>/` (el script se parametrizó para esto).
`README.md` reescrito con las dos corridas comparadas lado a lado y la
misma interpretación honesta de siempre (ninguna gana, ninguna
certifica formalmente). Ampliado también `docs/modules/rcs_xeb.md` con la
tabla de las dos corridas y el hallazgo de degradación de XEB.

**Reserva de semillas para la demo en vivo** (`seed_pool/`, a petición
del usuario — "usemos algo de la cuota que sobra... para generar una
pool de semillas cuánticas que podamos utilizar durante la
demostración"): `generate_pool.py` genera semillas reales y las guarda
en `seed_management.store.SeedStore` (cifrado, consumo único — la
infraestructura de D5/D12 que ya existía pero no se había usado con
semillas reales todavía). Parámetros conservadores a propósito (8
qubits/profundidad 16, los ya validados como fiables, no los de mayor
XEB posible) porque para una reserva operativa interesa que cada
intento valide, no explorar el límite. Resultado: **10/10
intentos validaron** (XEB 0.79-0.89), 77.5s de cuota real. Las 10
comparten circuito (mismo bloque de Bitcoin, #968987 — la corrida
entera tardó menos que el tiempo medio entre bloques) pero son
validaciones independientes: la aleatoriedad viene de la medición
física en cada ejecución, no de la selección del circuito. Cuota real
acumulada del proyecto: 105.2s de 600s (~17.5%). Documentado en
`seed_pool/README.md`, incluyendo explícitamente que **la reserva
todavía no está conectada a `ui/app.py`** — es una decisión de interfaz
aparte, no asumida aquí.

**Barrido de pares de fotos** (`hardware_comparison/photo_pair_sweep.py`,
para responder si vale la pena probar más pares — sí, y sin coste de
cuota porque `extract_xeb_validated_seed` es determinista sobre los `counts`
ya guardados, así que las 4 semillas de las dos corridas anteriores se
reconstruyen exactas sin volver a tocar hardware): 20 pares de ataque
aleatorios (semilla RNG fija), voto empírico con las 4 semillas sobre
todos, `CERTIFY` formal sobre los primeros 3. Bug propio detectado y
corregido antes de que diera un resultado incorrecto: la primera versión
comparaba `seed.id` (un uuid4 fresco en cada llamada, nunca coincide)
en vez del hash de los bits (lo único determinista).

**Resultado**: quantum y qiskit coincidieron en el voto empírico en los
**20/20 pares**, dentro de cada corrida (8q/16: 15/20 ambas; 12q/20:
14/20 ambas) — la única discrepancia de todo el barrido fue entre las
dos corridas en un solo par, no entre origen cuántico y clásico. Mucho
más sólido que la anécdota de un solo par: con datos suficientes, el
origen del ruido no cambia el resultado, ni una sola vez sobre 20.
Además, primer certificado formal real del proyecto (no ABSTAIN): el
par #1 certificó en las 4 semillas, radios 0.011-0.016. Detalle completo
y interpretación en `hardware_comparison/README.md` (nueva sección
"Barrido de 20 pares de ataque").

---

## Sesión 9 — `docs/project.md` para revisión externa + corrección de framing tras dos jurados-IA

**Estado**: creado `docs/project.md` (descripción objetiva del proyecto, sin
opiniones, pensada para pasarla a otras IAs a modo de jurado técnico).
Se pasó a dos IAs distintas, ambas devolvieron una crítica poniéndose en
el papel de un jurado técnico de un hackathon de IBM. Las dos coincidían
en un mismo agujero conceptual (la frase de impredecibilidad del ruido
entraba en tensión con D7) y añadieron precisiones técnicas concretas
sobre Bitcoin, XEB, SHA-512 y el modelo de ataque. Registro íntegro de
ambas revisiones y el veredicto punto por punto en `docs/historial/REVISION_EXTERNA.md`;
razonamiento condensado en D17 de `docs/DECISIONS.md`.

**Verificación contra código, no solo contra las críticas**: antes de
aceptar cualquier corrección se comprobó el código real. `dataset.py`
usa un split train/test estratificado sin fuga (una de las dos críticas
sobre esto no se sostenía). `attack.py` sí confirmó la otra: el ataque
PGD de la demo optimiza contra el modelo base sin ruido, no contra el
clasificador suavizado — es un ataque no adaptativo respecto a la
defensa que muestra la demo, hallazgo real, no solo una opinión externa.

**Cambios en `docs/project.md`**: reformulación de la frase de
impredecibilidad (la garantía de Cohen et al. no depende del secreto de
la semilla, solo de la distribución del ruido); el hash de Bitcoin
reformulado como compromiso público contra selección retrospectiva por
el equipo, no como fuente incorruptible; XEB aclarado como evidencia de
fidelidad, no de aleatoriedad criptográfica, con nota sobre la
circularidad de medirlo enteramente en simulador ideal; "SHA-512 corrige
sesgos" corregido a "condensa/acondiciona"; separación explícita entre
"quantum aporta la semilla" y "el volumen de ruido es clásico y
determinista"; nota sobre el ataque no adaptativo; precisión de qué
significa el 99.9% de confianza del radio certificado.

**Sección nueva "Alcance real de la contribución"**: a petición
explícita del usuario ("quiero que sea muy honesto en la magnitud del
aporte... esa humildad fruto de la profunda comprensión del modelo tiene
que estar reflejada"), se añadió una sección central y explícita en
`docs/project.md` que declara, sin ambigüedad y por separado: el aporte
conceptual (auditabilidad de la semilla, cero mejora de ninguna garantía
matemática, sin comparación frente a alternativas no cuánticas de
auditabilidad); el vector de reconocimiento facial (el certificado
formal no cubre el ataque de la propia demo, no hay ataque adaptativo
probado, no cubre spoofing físico, el modelo es un banco de pruebas de
laboratorio sin evidencia de escalado); el vector de entrenamiento/DP-SGD
(aporte nulo, no parcial — nada implementado ni medido); y la extensión a
otros mecanismos estocásticos de ML (extrapolación razonable, no
demostrada).

**Qué no se tocó**: ni la simplicidad de la demo en vivo (se descartó
añadir threat model o comparativas simulador/hardware al flujo
principal, coherente con la reversión previa del modelo robusto) ni el
peso narrativo del caso de uso biométrico (D8/D9) ni la mención a DP-SGD
como futuro trabajo (D13). Sigue pendiente la ejecución en hardware real
de IBM — ambas revisiones externas coinciden en que es la brecha más
importante.

**Ataque no adaptativo — decisión explícita de no tocar código**: se
preguntó directamente si el hallazgo de que `attack.py` ataca el modelo
base y no el clasificador suavizado debía traducirse en un cambio de
código (implementar un ataque adaptativo tipo EOT-PGD, Athalye et al.
2018 / SmoothAdv, Salman et al. 2019). Decisión: no — se deja solo
documentado en `docs/project.md` y D17, coherente con la prioridad de
simplicidad ya establecida. Quedan registradas en D17 las dos
alternativas descartadas (script aparte tipo `robust_training.py`, o
integrarlo en la demo en vivo) por si se revisita más adelante.

**Sección "Literatura relacionada" añadida a `docs/project.md`**: a petición
del usuario, de que cada pieza del pipeline quedara respaldada por
literatura científica verificable, y de que se indicara si el campo
combinado (entropía validada por XEB + randomized smoothing) ya se explora en
conjunto. Búsqueda web dirigida (no sistemática) el 2026-09-28: cada
componente del pipeline tiene respaldo directo en literatura publicada
(Cohen et al. 2019 para randomized smoothing; Arute et al. 2019 para
XEB/RCS sobre superconductores; Aaronson & Gunn 2019 y trabajo posterior
sobre los límites de XEB como métrica; Quantinuum/JPMorganChase Nature
2025 para certified randomness; NIST SP 800-90A/90B/800-22 para el DRBG
y su validación). Confirma con referencias concretas la conclusión de
D14: no se encontró ninguna publicación que combine una semilla de
entropía validada por RCS+XEB con randomized smoothing clásico sobre
un clasificador clásico — lo que existe combina quantum computing con
randomized smoothing de otra forma (acelerar el cálculo de la
certificación, o proteger clasificadores que son ellos mismos cuánticos).
Hallazgo adicional de peso: Amer et al., "Applications of Certified
Randomness" (Nature Reviews Physics 2025, arXiv:2503.19759, mismo grupo
de Quantinuum/JPMorganChase) valida, desde la literatura original de
certified randomness y no solo desde una crítica externa, la misma
distinción de D7/D17 — no todas las aplicaciones de certified randomness
se benefician de ella; algunas solo necesitan uniformidad, no
impredecibilidad frente a un adversario. Ampliación registrada en D14 de
`docs/DECISIONS.md`.

**Pregunta de seguimiento del usuario, verificada antes de responder**:
¿la literatura encontrada explora el quantum asumiendo un computador
"completo" (tolerante a fallos) futuro, y este proyecto es aplicable ya?
Respuesta verificada, no de memoria: en parte sí, pero con matiz —
arXiv:2408.00895 (aceleración de smoothing vía estimación de amplitud
cuántica) es, por la naturaleza del método, una construcción que exige
hoy más profundidad de circuito de la que el hardware NISQ sostiene bien
a escala útil, sin confirmación de ejecución en hardware real;
arXiv:2211.00887 (clasificadores cuánticos robustos) reporta resultados
simulados con ruido calibrado de un dispositivo IBM real, no ejecución
directa — el mismo nivel de madurez que tiene el proyecto ahora mismo.
Hay debate activo en la comunidad sobre la ventaja práctica del ML
cuántico en la era NISQ (arXiv:2607.07530, "The NISQ Trap"). Por
contraste, el componente cuántico real de este proyecto (el patrón de
certified randomness adaptado vía RCS+XEB) pertenece a una categoría
distinta y ya
demostrada en hardware NISQ actual (Sycamore 2019, Quantinuum H2-1
2025) — no depende de tolerancia a fallos, coherente con por qué D4/D6
eligieron XEB y un backend intercambiable desde el primer commit.
Añadido a `docs/project.md` (sección "Literatura relacionada") y ampliado en
D14 de `docs/DECISIONS.md`.

**Dos hallazgos más de una tercera ronda de revisión externa**: (1) la
sugerencia de comparar en vivo la distancia L2 del ataque contra el
radio certificado y mostrar un veredicto explícito de "cubierto" /
"no cubierto" ya estaba implementada — verificado en `ui/app.py`
(líneas ~2443-2519, `dp_attack_l2_distance` vs. `certify_result.radius`,
con aviso verde/amarillo explícito según el caso). No hizo falta tocar
código, solo reflejarlo en `docs/project.md`. (2) La frase "un generador
clásico no puede demostrar por sí mismo que nadie con acceso privilegiado
alteró o predijo su salida" era demasiado absoluta — HSMs, remote
attestation, registros append-only, esquemas de compromiso, randomness
beacons verificables y TEEs ya ofrecen distintos grados de auditabilidad
sin computación cuántica. Corregido en `docs/project.md`: el proyecto no
investiga si el quantum es la única vía hacia la auditabilidad, sino si
aporta valor como mecanismo adicional, no como sustituto necesario de
los mecanismos clásicos ya establecidos.

---

## Sesión 8 — Rediseño visual del caso de uso + validación NIST STS

**Estado**: interfaz rediseñada (tema, iconos, pestañas) y el pendiente
de NIST STS en docs/historial/TASKS.md cerrado con una corrida real documentada.

**Rediseño visual de `ui/app.py`**: tema oscuro violeta/cian
(`.streamlit/config.toml`, IBM Plex Sans/Mono), navegación por pestañas
(Resumen + un bloque por pestaña en vez de un scroll único), iconos
Material Symbols en vez de emoji, y una pestaña de Resumen nueva con el
pipeline completo y el caso de uso como storytelling: dos casos
separados — el pasajero con gafas adversarias (demo en vivo, Bloque 3)
y el insider que controla el ruido, con sus dos mecanismos concretos
(degradar la entropía, enlazado con el slider de sigma real del Bloque
3; filtrar el ruido a un cómplice, documentado sin demo en vivo — mismo
criterio que DP-SGD). Diagrama de vectores de ataque generado con
matplotlib, sin imágenes de terceros.

**Validación NIST SP 800-22 (STS)**: en vez de una reimplementación
parcial en vivo dentro de la app, se hizo una corrida real y completa
del software oficial de NIST (`sts-2.1.2`, compilado sin modificar)
sobre datos reales del pipeline — bloque de Bitcoin público → circuito
RCS (12 qubits, profundidad 20) → XEB 1.047 → semilla validada por XEB →
DRBG expandido a 100 secuencias de 10⁶ bits (config. estándar
recomendada por NIST). **Los 15/15 tests pasan.** Documentado en
`nist_sts_validation/` (README, informe crudo, script reproducible,
hash del fichero probado) — decisión explícita de no montarlo como
demo en vivo, ver el README de esa carpeta.

De paso: `HmacDrbg.generate()` tiene un patrón `output += self._value`
en bucle que es O(n²) para peticiones grandes de una sola llamada
(irrelevante en el uso actual de la app, que pide bloques pequeños;
se evitó en el script de validación pidiendo en trozos de 16 KB). No
se ha tocado — pendiente si algún día se piden bloques grandes de una
sola vez.

---

## Sesión 7 — Reflexión de cierre: originalidad y material de pitch

**Estado**: sin cambios de código. Discusión de evaluación honesta del
proyecto (¿aporte científico real?, ¿propuesta de valor?, ¿escalabilidad?)
y trabajo de framing para el pitch.

**D14 en DECISIONS.md**: se investigó (búsqueda web, no revisión
sistemática) si "ejecutar XEB en hardware IBM" sería defendible como
primicia — no lo es: es un benchmark estándar de la industria, y hay un
paper de 2026 dedicado a benchmarking Heron vs. Eagle con estos
protocolos. Se encontró en cambio que el ángulo realmente poco
transitado es otro: toda la literatura de "quantum + randomized
smoothing" trata de clasificadores que son ellos mismos cuánticos; nada
combina una fuente de entropía cuántica validada por XEB con randomized
smoothing clásico sobre un clasificador clásico — que es exactamente lo
que hace este proyecto. Framing recomendado: no "primera vez en el
mundo", sino "no proponemos un modelo cuántico, proponemos que la
fuente de ruido de una defensa ya existente sea auditable".

**Material de pitch nuevo** (a partir de D14 y la tesis de
`docs/SYSTEM_OVERVIEW.md`):

*Párrafo estrella:*
> Los sistemas de IA que hoy se defienden de ataques adversarios
> —randomized smoothing incluido— dependen de una promesa que nadie
> puede verificar: que el ruido que los protege es genuinamente
> aleatorio y no ha sido manipulado por quien controla el generador.
> Nosotros sustituimos esa promesa por una prueba física: generamos ese
> ruido con un circuito cuántico real ejecutado en hardware
> superconductor de IBM, validamos su calidad con cross-entropy
> benchmarking, y lo usamos para defender un sistema de reconocimiento
> facial frente al mismo tipo de ataque que ya ha engañado a
> clasificadores reales en el mundo físico. No proponemos un modelo de
> IA cuántico — proponemos que la fuente de ruido de una defensa ya
> establecida sea auditable por cualquiera, cerrando una asunción de
> confianza que ni la IA clásica ni la cuántica habían cuestionado
> hasta ahora.

*Elevator pitch (~15s):*
> Usamos un ordenador cuántico de IBM para generar ruido cuya
> honestidad se puede demostrar matemáticamente, y con él defendemos
> sistemas de reconocimiento facial de los mismos ataques adversarios
> que hoy dependen de confiar ciegamente en el generador.

*Línea de cierre (ya en el guion completo, la más memorable de las
tres):*
> Cambiamos "confía en que el ruido es aleatorio" por "aquí está la
> prueba física de que lo es".

**Siguiente paso** (según lo acordado, queda en TODO): seguir con el
guion de pitch completo — preparar las 4 imágenes, ensayar el timing,
preparar respuestas a preguntas esperadas.

---

## Sesión 1 — Arranque del repo y primera implementación de Bloque 1

**Estado**: repo git inicializado. Entorno Python (venv + requirements.txt
con qiskit/qiskit-aer/qiskit-ibm-runtime/numpy) funcionando. Primera
implementación del generador de circuitos RCS y cálculo de XEB en
`rcs_xeb/`, validada en `AerSimulator` ideal (sin modelo de ruido
todavía, sin credenciales de IBM configuradas).

**Qué se cerró en esta sesión**:
- Documentación reorganizada: raíz del repo (CLAUDE.md, AGENTS.md,
  docs/SYSTEM_OVERVIEW.md, docs/ARCHITECTURE.md, docs/DECISIONS.md, docs/historial/TASKS.md,
  docs/historial/PROGRESS.md) + `docs/modules/` (rcs_xeb.md, drbg_seeds.md, dp_smoothing.md),
  según la estructura que los propios documentos definen.
- Andamiaje de paquetes por bloque: `rcs_xeb/`, `seed_management/`,
  `dp_smoothing/`.
- `rcs_xeb/circuits.py`: generador de circuitos RCS parametrizable
  (num_qubits, depth como argumentos, no constantes) con entrelazamiento
  en patrón brickwork.
- `rcs_xeb/xeb.py`: cálculo de probabilidades ideales (Statevector) y XEB
  fidelity lineal, con control negativo verificado (bitstrings aleatorios
  dan XEB ≈ 0).
- `rcs_xeb/backend.py`: backend intercambiable simulador/real (D6).
- `rcs_xeb/experiment.py`: orquesta generación + envío batch (SamplerV2)
  + scoring.
- D10 (ver docs/DECISIONS.md): corregido un error de diseño real — puertas de
  un qubit deben tener ángulo continuo aleatorio, no ser un set Clifford
  discreto, o el circuito es simulable clásicamente en tiempo polinómico
  y el XEB pierde sentido. Confirmado empíricamente que el XEB de un
  circuito ideal converge a 1.0 con suficiente profundidad (~20-30 capas
  en el rango probado), no con las 8-12 capas iniciales.

**Interfaz visual añadida en la misma sesión**: `ui/app.py` (Streamlit),
vista del Bloque 1 — circuito generado, histograma de resultados, XEB
score y barrido de profundidad interactivo. Apareció un segundo hallazgo
real al construirla: Qiskit no se puede ejecutar directamente desde el
hilo en el que Streamlit corre el script (segmentation fault
reproducible al 100%, diagnosticado con `faulthandler` hasta el `__init__`
de `QuantumCircuit`). Solución: `rcs_xeb/cli_worker.py` + `runner.py`
aíslan todo el trabajo de Qiskit en un subproceso `python -m
rcs_xeb.cli_worker`, devolviendo solo datos planos (JSON + PNG) — ver
detalle completo en `docs/modules/rcs_xeb.md`. Test de regresión en
`tests/test_ui_app.py` (usa `streamlit.testing.v1.AppTest` para simular
los clics reales).

**Semilla pública (auditabilidad de qué circuito se ejecuta)**: se
discutió si añadir un chip QRNG comercial como fuente adicional de
entropía — descartado (D11): un QRNG comercial es una caja negra, no
auditable por terceros, exactamente el tipo de fuente que la tesis del
proyecto (D7) usa como problema a resolver. En su lugar se implementó
`rcs_xeb/public_seed.py`: la semilla que decide *qué circuito RCS se
genera* se deriva del hash del último bloque de Bitcoin minado (mismo
patrón que el protocolo VRS citado en docs/ARCHITECTURE.md), en vez de un
entero elegido a mano — nadie puede elegir ni predecir ese hash de
antemano, y es verificable por cualquiera. La interfaz permite elegir
entre semilla manual (desarrollo) o pública (auditable), y muestra la
altura/hash del bloque usado con enlace de verificación.

**Sección educativa de la esfera de Bloch**: añadida a `ui/app.py` (nuevo
modo `"bloch"` en `cli_worker.py`/`runner.py`) — selector de eje
rx/ry/rz + ángulo, encadenable, que muestra la esfera resultante y las
amplitudes/probabilidades. Sigue la misma regla de aislar Qiskit en el
subproceso worker. Cubierta por `test_bloch_sphere_no_crash` en
`tests/test_ui_app.py`.

**Filtros de color del diagrama del circuito**: `cli_worker.py` gana un
modo `"circuit_image"` que redibuja el circuito (misma seed, por tanto
idéntico) sin volver a simular — permite cambiar el color barato. Tres
modos: normal, resaltar solo CNOT (para ver el patrón de entrelazamiento
en "ajedrez"), resaltar todo menos CNOT. Se usa `style={"displaycolor":
{...}}` de Qiskit, apagando en gris el grupo de puertas no resaltado. El
modo "experiment" del worker dejó de dibujar el circuito (quedaba sin
usar) — la interfaz pide la imagen por separado y la cachea por
(num_qubits, depth, seed, color_mode).

**Reestructuración visual en bloques**: `ui/app.py` ahora envuelve todo
el contenido del Bloque 1 (explicación, esfera de Bloch, circuito,
resultados, XEB score y sus desplegables) dentro de un único
`st.container(border=True)`, para que cada bloque de la tesis se vea
como una sección independiente apilada en la página a medida que se
implementen (Bloque 2, Bloque 3 irán en sus propios containers debajo).
Se cambiaron los `st.stop()` tempranos por una estructura if/else, para
que un fallo o falta de datos en el Bloque 1 no corte la ejecución del
resto de la página una vez existan más bloques.

**Siguiente paso**: probar `rcs_xeb` con modelo de ruido de un backend
real (requiere credenciales IBM Quantum Platform, pendiente de que el
usuario las configure) y empezar Bloque 2 (DRBG + gestión de semillas en
`seed_management/`), que consume la salida de este módulo — su propia
vista en la interfaz irá en un nuevo `st.container(border=True)` debajo
del de Bloque 1.

---

## Sesión 2 — Bloque 2: DRBG y gestión de semillas

**Estado**: implementación inicial completa en `seed_management/`
(seed_record.py, extraction.py, drbg.py, store.py), con 16 tests nuevos
en `tests/test_seed_management.py` (29/29 tests del proyecto pasan).
Deliberadamente independiente de Qiskit y de `rcs_xeb` (solo datos
planos en la interfaz de entrada).

**Qué se cerró en esta sesión**:
- `XebValidatedSeed`: formato de la semilla validada por XEB (id, bits de 512
  bits, xeb_score, num_qubits, depth, backend_name,
  circuit_seed_source, created_at, consumed/consumed_at).
- `extract_xeb_validated_seed`: costura entre Bloque 1 y Bloque 2 — recibe
  los `counts` del experimento RCS+XEB, rechaza si el XEB score cae
  fuera de `[0.5, 1.5]`, y si pasa, serializa deterministamente todos
  los `(bitstring, nº de veces observado)` y aplica SHA-512 como
  extractor de entropía (los bitstrings crudos no son perfectamente
  uniformes, no se usan directamente).
- `HmacDrbg`: HMAC_DRBG (NIST SP 800-90A §10.1.2, SHA-256) implementado
  a mano — D12 en docs/DECISIONS.md explica por qué no una librería de
  terceros. Verificado determinista (misma semilla → mismo primer
  bloque), no repite salida entre llamadas sucesivas, y balance de bits
  ~50% sobre 50.000+ bytes generados.
- `SeedStore`: reserva cifrada en disco con `cryptography.fernet`.
  Cumple las 3 reglas no negociables de AGENTS.md: cifrado en reposo,
  consumo de una sola vez (verificado con test — segunda consumición
  lanza `SeedAlreadyConsumedError`), clave maestra nunca hardcodeada
  (variable de entorno `SEED_STORE_KEY`, o archivo local auto-generado
  en `.gitignore` solo para desarrollo).
- D12 añadida a docs/DECISIONS.md. De paso, se corrigió el orden numérico de
  D10/D11 en ese archivo (D11 se había insertado antes que D10 por un
  descuido de una sesión anterior).

**Pendiente para cerrar el Bloque 2**:
- Tests estadísticos NIST STS completos (solo hay un chequeo básico de
  balance de bits por ahora).
- Integrar con la interfaz: nuevo `st.container(border=True)` en
  `ui/app.py`, mostrando la extracción desde un resultado real del
  Bloque 1, la reserva de semillas (metadata, nunca los bits en claro) y
  una demo de generación de ruido vía DRBG.
- Política de cuándo re-sembrar el DRBG en producción (cada N bytes
  generados, o cada cierto tiempo).

**Bloque 2 integrado en la interfaz**: nuevo `st.container(border=True)`
en `ui/app.py` debajo del Bloque 1. Como `seed_management/` no usa
Qiskit, se importa y se llama directamente en el hilo de Streamlit (sin
pasar por el patrón de subproceso aislado del Bloque 1). Tres pasos: (1)
validar una semilla desde el resultado actual del Bloque 1, con el
botón deshabilitado si el XEB score cae fuera de `[0.5, 1.5]`; (2) tabla
de la reserva de semillas (metadata, nunca los bits); (3) consumir una
semilla no gastada y generar ruido con el DRBG, mostrando una muestra en
hex y un histograma de la distribución de valores de byte.

Apareció un bug de UX real al construirlo: tras consumir una semilla, la
tabla de arriba (ya renderizada en ese mismo ciclo de Streamlit, antes
de que el botón de consumir llegara a ejecutarse) seguía mostrando la
fila como "no gastada" hasta la siguiente interacción del usuario —
Streamlit construye el árbol de arriba a abajo en un solo paso, así que
un cambio de estado más abajo no revierte lo ya renderizado más arriba.
Solución: guardar el mensaje de éxito en `session_state` y llamar a
`st.rerun()` tras un consumo exitoso, para forzar un refresco inmediato
de toda la sección. `tests/test_ui_app.py` gana
`test_block2_validate_and_consume_seed_no_crash`, que habría detectado
esta regresión (verifica que tras consumir la única semilla, ya no
queda ningún botón "Consumir" disponible).

Para que ese test pudiera redirigir el store a un directorio temporal
(nunca debe escribir en la reserva real de desarrollo), se ajustó
`SeedStore.__init__`/`load_master_key` para resolver sus paths por
defecto dentro del cuerpo de la función en vez de como valor default de
argumento — un valor default se evalúa una sola vez al importar el
módulo, así que `monkeypatch` sobre la variable de módulo no tenía
efecto hasta este cambio.

**Reserva siempre visible + borrado manual**: a petición del usuario, la
sección "2. Reserva de semillas" y "3. Consumir..." dejaron de depender
de `payload is not None` (antes solo se veían tras generar un circuito
nuevo en esa sesión) — ahora se muestran siempre, incluyendo semillas
guardadas en sesiones anteriores. La tabla pasó de `st.dataframe` a
filas con `st.columns` para poder añadir un botón 🗑️ por semilla
(`SeedStore.delete()`, nuevo). Se añadió el fixture `isolated_seed_store`
en los tests de UI para no depender de tres bloques casi idénticos de
`monkeypatch`.

**Bug encontrado por el usuario tras probar en real**: al consumir la
*última* semilla disponible, la sección caía en la rama "reserva
agotada" y el bloque que mostraba el ruido generado (hex + histograma)
—que vivía dentro de la rama contraria— nunca se ejecutaba, aunque los
bits ya estuvieran en `session_state`. Solución: ese bloque se movió
fuera del `if not unconsumed / else`, para que se muestre siempre que
haya un resultado, sin importar cuántas semillas queden. Cubierto ahora
en `test_block2_validate_and_consume_seed_no_crash`.

**Decisión de alcance para el Bloque 3 (D13)**: se discutió cómo empezar
Bloque 3 (dos opciones: investigar primero si Opacus/TF Privacy permiten
inyectar el DRBG, o montar primero un pipeline DP-SGD estándar). El
usuario decidió algo más de fondo: dejar DP-SGD (Bloque 3a) solo como
mención/diseño documentado, sin implementarlo, y centrar todo el
esfuerzo de implementación en randomized smoothing (Bloque 3b). Dos
motivos: (1) sustituir el generador de ruido interno de una librería de
DP-SGD por nuestro DRBG es una integración incierta con estructuras
internas de PyTorch/TF en el tiempo disponible; (2) coherencia de
storytelling — DP y smoothing comparten el vector de ataque (biometría)
pero se aplican en momentos distintos del ciclo de vida del modelo
(entrenamiento vs. inferencia), y mezclarlos con el mismo peso diluye el
foco del pitch. `docs/ARCHITECTURE.md` (Bloque 3a) y `docs/historial/TASKS.md` actualizados
para reflejar esto — el diseño de DP-SGD se mantiene documentado como
parte de la tesis completa, solo que sin demo.

**Siguiente paso**: empezar Bloque 3b (`dp_smoothing/` — el nombre del
módulo se mantiene, aunque el foco activo sea solo smoothing): elegir
dataset y modelo baseline de reconocimiento facial, luego implementar
randomized smoothing consumiendo el ruido del DRBG del Bloque 2.

---

## Sesión 3 — Bloque 3b: modelo base de reconocimiento facial

**Estado**: modelo base implementado y verificado (`dp_smoothing/`),
99.17% de precisión en test. 42/42 tests del proyecto pasan.

**Instalación de ML, con fricción real**: instalar `torch` +
`facenet-pytorch` + `scikit-learn` degradó `numpy` a 1.x (pin
desactualizado de `facenet-pytorch`), lo que rompió Qiskit
(`ValueError: NoneType copy mode not allowed` — cambio de semántica de
`numpy.array(copy=None)` entre numpy 1.x/2.x). Subir numpy de vuelta a
2.x dejó a su vez `torch` con el bridge a numpy roto
(`RuntimeError: Numpy is not available`, `torch.from_numpy` fallando) —
hubo que reinstalar `torch` y `torchvision` limpios (`--force-reinstall
--no-deps`, mismo índice CPU), en ese orden, después de fijar numpy≥2.0.
Verificado que Qiskit y el stack de ML conviven bien en la instalación
final. Procedimiento completo documentado en `docs/modules/dp_smoothing.md`
(sección "Instalación de las dependencias de ML") para no tener que
redescubrirlo.

**Decisión de dataset y modelo confirmada con el usuario**: dado el
storytelling del proyecto (biometría, D9 — no reproducir el caso real de
Milla Jovovich/Sharif et al., solo el mecanismo del ataque), se usa
AT&T/ORL Faces (consentimiento explícito, dominio público) vía
`sklearn.datasets.fetch_olivetti_faces()`, con un extractor de
embeddings preentrenado (`facenet-pytorch`,
`InceptionResnetV1(pretrained='vggface2')`, congelado) + una cabeza de
clasificación pequeña entrenada encima. El riesgo anticipado (mismatch
de dominio: fotos en blanco y negro de los 90 vs. el dominio de
entrenamiento del extractor, a color y "in the wild") se verificó
empíricamente y NO resultó ser un problema — 99.17% de precisión en
test (119/120).

**Bug real encontrado y corregido**: `FaceIdentityClassifier.train()` se
sobrescribió para mantener el extractor congelado siempre en modo
`eval()`, pero un `nn.Module` recién construido empieza en modo
`training=True` por defecto en PyTorch — sin pasar por ningún método
`.train()`/`.eval()` explícito. El extractor arrancaba en modo training,
lo que hacía fallar su `BatchNorm` con lotes de tamaño 1 (`ValueError:
Expected more than 1 value per channel when training`) — justo el caso
que necesitará el ataque PGD, que ataca una imagen a la vez. Solución:
llamar a `self.embedder.eval()` también en `__init__`, no solo en el
`train()` sobrescrito. Cubierto por
`test_gradient_flows_to_input_image`, que verifica además que el
pipeline completo es diferenciable respecto a la imagen de entrada
(imprescindible para el ataque).

**Siguiente paso**: implementar el ataque PGD dirigido (perturbar una
imagen para que el modelo la clasifique como otra identidad), luego
randomized smoothing consumiendo el ruido del DRBG del Bloque 2, y
finalmente el visual antes/después para la demo.

**Bloque 3 arrancado en la interfaz**: a petición del usuario ("vete
construyendo el bloque 3... quiero ver las caras"), nuevo
`st.container(border=True)` en `ui/app.py` con el mismo patrón que
Bloque 1/2 — explicación del plan completo (dataset → modelo → ataque →
defensa) y, como primer contenido real, el dataset completo: las 400
fotos de AT&T Faces en una grid ancha (40 identidades en columnas, 10
muestras en filas), construida con `dp_smoothing.dataset.build_identity_grid`
y cacheada con `st.cache_data`. Primera vez que `dp_smoothing` (PyTorch)
se ejecuta dentro del hilo de Streamlit — a diferencia de Qiskit, no dio
ningún problema de threading, verificado con `AppTest`. Se seguirá
completando este mismo bloque con el modelo, el ataque y la defensa.

---

## Sesión 4 — Bloque 3: modelo, selección manual y ataque PGD en la interfaz

**Estado**: pasos 1 y 2 del Bloque 3 completos en la interfaz (selección
manual de foto + predicción, y el ataque). 47/47 tests del proyecto
pasan.

**Optimización de entrenamiento**: `train_classifier` recalculaba el
forward completo del extractor congelado en cada época — 30 épocas
tardaban >2 minutos. Precalcular los embeddings una sola vez (el
extractor no cambia durante el entrenamiento) y entrenar la cabeza sobre
esos embeddings fijos da el mismo resultado en ~5s para 200 épocas.
Necesario para cachear el modelo con `st.cache_resource` sin que el
primer arranque del servidor tarde minutos. Con 200 épocas: 100% de
precisión en test, loss final ~0.02 (mucha más confianza que con las 30
épocas iniciales).

**Ataque PGD dirigido implementado** (`dp_smoothing/attack.py`): perturba
una imagen para que el modelo la clasifique como una identidad objetivo
concreta, acotando la perturbación en norma L-infinito. Integrado en la
interfaz siguiendo el flujo que pidió el usuario: seleccionar
identidad+foto → ver la predicción del modelo → elegir identidad
objetivo y epsilon → botón "🦠 Infectar la foto" → comparación
antes/después con las dos predicciones.

**Pregunta del usuario sobre un resultado que parecía "demasiado
bueno"**: con epsilon=0.05 (el extremo bajo del slider), el ataque tenía
99.7% de confianza en la imagen mostrada — el usuario preguntó si eso
era correcto. Se verificó sistemáticamente sobre 20 pares aleatorios
(imagen, objetivo): 100% de éxito, confianza media 99.7%, confirmando
que no era un caso afortunado aislado. Es coherente con la literatura
(menos extremo que panda→gibón de Goodfellow et al., epsilon=0.007 ya
citado en el pitch) y con tres factores concretos de este modelo:
ataque de caja blanca con gradiente completo, alta dimensionalidad de
la imagen, y una cabeza de clasificación lineal (frontera de decisión
simple). Sin bug — `test_pgd_attack_perturbation_bounded_by_epsilon` ya
confirmaba que la perturbación nunca excede epsilon.

**Siguiente paso**: randomized smoothing (paso 3, la defensa) —
consumir el ruido del DRBG del Bloque 2 para generar copias ruidosas de
la imagen atacada, votar entre las predicciones, y mostrar que la
predicción vuelve a ser la identidad correcta.

---

## Sesión 6 — Randomized smoothing: cierra el pipeline completo

**Estado**: los 3 pasos del Bloque 3 completos (dataset, modelo+ataque,
defensa). 53/53 tests del proyecto pasan. Verificado end-to-end: una
foto atacada exitosamente vuelve a clasificarse correctamente tras
randomized smoothing con ruido del DRBG del Bloque 2, sembrado por una
semilla validada por XEB real consumida de la reserva.

**`dp_smoothing/smoothing.py`**: `bytes_to_gaussian_noise` (Box-Muller,
convierte bytes del DRBG en ruido N(0,sigma²), verificado
estadísticamente: media/std/fracciones dentro de 1-2 sigmas coinciden
con la teoría) + `randomized_smoothing_predict` (vota entre N copias
ruidosas, batched para velocidad — 300 muestras de 9.5s a 5.9s).

**Hallazgo importante de calibración**: el primer intento con sigma=0.3
(valor típico en papers de ImageNet) no funcionó — ni siquiera recuperó
la identidad correcta, votó por una tercera identidad. Diagnóstico:
este modelo es mucho más frágil al ruido Gaussiano de lo esperado —
**incluso la imagen sin atacar ya falla a partir de sigma≈0.06**
(extractor nunca entrenado con este tipo de ruido, cabeza de
clasificación sin margen aprendido). Barrido fino encontró una ventana
útil de solo ~0.02 de ancho (sigma≈0.04-0.05 para epsilon=0.02 de
ataque): por debajo, el ataque sigue funcionando pese al ruido; por
encima, el ruido ya rompe también la imagen limpia. Slider de sigma
acotado a esa ventana en la interfaz, con la advertencia explícita en
el texto de ayuda.

**Integración en la interfaz, con foco en que se vea explícita la
conexión con el Bloque 2** (pedido explícito del usuario: "que quede
bien clara cuál es la semilla y el ruido generado"): selector de qué
semilla validada por XEB de la reserva consumir, mensaje destacado con el ID
y el XEB score de la semilla realmente usada, una copia ruidosa de
ejemplo, un gráfico de barras de votos por identidad (la ganadora
resaltada en verde), y el veredicto final comparado con la predicción
sin defensa.

**Siguiente paso**: pulir el guion de demo con el pipeline completo, y
considerar el radio de robustez certificado formal (Cohen et al.) como
extensión si queda tiempo — de momento el veredicto es el voto
mayoritario empírico, no la cota estadística certificada del paper
original.

---

## Sesión 5 — Ajustes del ataque a partir de feedback visual del usuario

**Rango de epsilon reducido**: el usuario notó que epsilon=0.05 (el
mínimo del slider original) ya era visualmente apreciable. Barrido con
10 pares aleatorios: a partir de epsilon≈0.02 el ataque ya es
prácticamente siempre exitoso (10/10, confianza media 94.5%) y mucho
más sutil visualmente que 0.05. Slider bajado a [0.01, 0.15], valor por
defecto 0.02.

**Comparación visual ampliada a 4 paneles**: a petición del usuario, la
fila de comparación pasó de 2 columnas (antes/después) a 4: antes,
**patrón de ruido** (`|después − antes|` amplificado ×8, ya que la
perturbación real es demasiado pequeña para verse directamente),
después, y una **foto real de la identidad objetivo** — para que se vea
el contraste entre la cara real perseguida y la cara realmente atacada.

**Pregunta del usuario sobre otro resultado "sospechoso"**: con
epsilon=0.01 (por debajo del punto donde el barrido general decía
~50% de éxito), una foto concreta (Identidad #0) daba 97.5% de
confianza. Se reprodujo el caso exacto (determinista, 3 intentos
idénticos) y se probó contra 6 identidades objetivo distintas: 100% de
éxito en todas, con esa misma foto de partida. Conclusión: la dificultad
del ataque depende mucho más del punto de partida concreto que del
epsilon en abstracto — hay fotos "frágiles" (cerca de fronteras de
decisión hacia casi cualquier identidad) y fotos "robustas". No es un
bug; está documentado en `docs/modules/dp_smoothing.md`.

**Ronda de pulido visual de los 4 paneles**, a partir de feedback directo
sobre capturas de pantalla:
- El patrón de ruido en escala de grises oscuro se perdía sobre el tema
  oscuro de la interfaz — cambiado a un colormap perceptual (`inferno`
  de matplotlib), normalizado dinámicamente al máximo real de cada
  imagen (en vez de un factor de amplificación fijo) para que siempre
  use el rango completo de color sin importar el epsilon.
- El slider de epsilon mostraba "0.01" tanto en el extremo mínimo como
  en el segundo paso (0.015) — Streamlit redondeaba a 2 decimales por
  defecto con step=0.005; añadido `format="%.3f"`.
- Las imágenes de `st.image` dentro de columnas se alineaban a la
  izquierda mientras el texto (`st.markdown`/`st.caption`) quedaba
  centrado por su cuenta, desalineados entre sí. Nueva función
  `_render_centered_panel` que renderiza título+imagen+caption como un
  único bloque HTML con `text-align:center`, sustituyendo las llamadas
  sueltas a `st.image`/`st.caption`. Efecto colateral esperado: el
  framework de testing de Streamlit ya no cuenta estas 4 imágenes en
  `at.image` (son HTML embebido, no `st.image` nativo) — no rompió
  ningún test porque ninguno verificaba ese conteo tras atacar.
- Las fotos se veían muy pequeñas para el espacio de columna disponible
  — ancho subido de 140px a 260px.

---

## Sesión 0 — Ideación y diseño (pre-hackathon)

**Estado**: fase de diseño cerrada. Cero código escrito todavía. Toda la
arquitectura, decisiones y guion de pitch están definidos y documentados en
`docs/ARCHITECTURE.md` y `docs/DECISIONS.md`.

**Qué se cerró en esta sesión**:
- Dominio del proyecto (biometría/reconocimiento facial) tras descartar
  varias alternativas (ver docs/DECISIONS.md D1, D2).
- Arquitectura completa de 3 bloques (RCS+XEB, DRBG/semillas, DP-SGD +
  smoothing).
- Guion de pitch completo con timing.
- Backlog inicial en docs/historial/TASKS.md.

**Siguiente paso**: empezar por el Bloque 1 (generador de circuitos RCS en
Qiskit + cálculo de XEB), validado primero en simulador.

### Guion de pitch (cerrado, ~3:30 min)

**[0:00–0:10] Apertura**
"Vamos a enseñaros cuatro fotos. En cada una, os voy a preguntar qué veis.
Luego os voy a decir qué vio una inteligencia artificial real."

**[0:10–0:25] Imagen 1 — bosque nublado vs. soleado**
Pregunta: "¿cuál de estas dos fotos tiene un tanque escondido?"
Revelación: la leyenda del ejército que entrenó una IA para detectar
tanques camuflados, y que en realidad aprendió a distinguir días nublados
de soleados. Matiz obligatorio: "Probablemente esta historia sea
inventada, pero lleva 30 años circulando porque describe algo muy real."

**[0:25–0:40] Imagen 2 — el panda**
Pregunta: "¿qué es esto?" → "Un panda."
Revelación: con ruido invisible al ojo humano, un sistema real lo
clasificó como un gibón con 99.3% de confianza (Goodfellow et al., 2014).

**[0:40–1:00] Imagen 3 — la señal de stop**
Pregunta: "¿qué señal es esta?" → "Un stop."
Revelación: con pegatinas casi invisibles, se clasificó como límite de
velocidad de 45 en el 84.8% de los fotogramas grabados desde un coche en
movimiento real (Eykholt et al., CVPR 2018).

**[1:00–1:20] Imagen 4 — las gafas (bisagra)**
Pregunta: "¿quién es esta persona?"
Revelación: el sistema lo identificó como la actriz Milla Jovovich, con
gafas impresas en una impresora de casa (Sharif et al., CCS 2016).
Pivote (extrapolación explícitamente hipotética, sin volver a mencionar a
la persona real de la foto): "Imaginad esta misma vulnerabilidad en un
control de acceso biométrico real — un aeropuerto, una verificación de
identidad bancaria."

**[1:20–1:45] El problema de fondo**
Randomized smoothing certifica que el modelo no cambia su respuesta bajo
ruido aleatorio; DP-SGD certifica que ningún dato de entrenamiento se
puede reconstruir. Ambas garantías dependen de que el ruido sea
genuinamente impredecible — y hoy ese ruido lo genera software, algo que
hay que creer, no algo que se pueda demostrar.

**[1:45–2:00] El giro — la propuesta**
"Nosotros sustituimos esa promesa por una prueba física: usamos un
ordenador cuántico real de IBM para generar aleatoriedad verificable
matemáticamente por cualquiera."

**[2:00–2:45] Parte técnica**
Circuitos RCS + verificación XEB en Heron/Nighthawk (contribución de
investigación: comprobar si el esquema, demostrado en iones atrapados de
la competencia, se sostiene en la arquitectura de IBM). Esa semilla
auditable alimenta DP-SGD (entrenamiento) y randomized smoothing
(inferencia) sobre el mismo modelo.

**[2:45–3:15] Demo en vivo**
Circuito corriendo en QPU real, cálculo de XEB, y comparación antes/
después de activar randomized smoothing frente al ataque reproducido.

**[3:15–3:30] Cierre**
"Cambiamos 'confía en que el ruido es aleatorio' por 'aquí está la prueba
de que lo es'. Cuántica, IA y seguridad no son tres cosas que hayamos
juntado — es la misma tesis vista desde tres ángulos."
