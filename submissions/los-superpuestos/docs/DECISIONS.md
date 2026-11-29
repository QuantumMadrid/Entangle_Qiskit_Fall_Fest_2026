# docs/DECISIONS.md

Registro ligero de decisiones de diseño tomadas durante la fase de
ideación, con el motivo de cada una. Formato: decisión → alternativas
descartadas → por qué.

## D1 — Dominio del proyecto: reconocimiento facial, no AFDs/regex

- **Descartado**: optimización de minimización de AFDs para regex vía QUBO.
- **Motivo**: la minimización de AFDs es polinómica clásicamente (Hopcroft,
  O(n log n)) — no hay argumento de ventaja cuántica defendible ante un
  jurado técnico.

## D2 — Dominio del proyecto: no coche autónomo, no MusicStocks

- **Descartado**: aplicar DP a telemetría agregada de una flota de coches
  autónomos; cualquier vínculo con MusicStocks / tokenización de royalties.
- **Motivo**: DP sobre estadísticas agregadas de sensores no toca
  realmente un modelo de IA (podría ser cualquier conteo), diluyendo el
  pilar "IA" de la tesis. MusicStocks se descartó explícitamente a
  petición del usuario, sin relación con la viabilidad técnica.

## D3 — DP aplicado como DP-SGD (entrenamiento), no como ruido post-hoc

- **Descartado**: aplicar DP únicamente a estadísticas publicadas después
  de que el modelo ya existe.
- **Motivo**: esa forma de DP no toca el modelo de IA en sí. DP-SGD inyecta
  el ruido dentro del propio bucle de entrenamiento de la red neuronal,
  manteniendo el pilar "IA" presente en ambos extremos del ciclo de vida
  del modelo (entrenamiento + inferencia), simétrico con randomized
  smoothing en producción.

## D4 — Verificación con XEB, no el protocolo completo de Certified Randomness

- **Descartado**: replicar el protocolo completo de Quantinuum/
  JPMorganChase (Nature 2025), que requiere verificación clásica con
  supercomputadores.
- **Motivo**: inviable en el tiempo de un hackathon. Cross-entropy
  benchmarking (XEB) es una alternativa establecida, factible con
  15–25 qubits, y honesta de comunicar como "evidencia de calidad de
  muestreo" en vez de "certificación criptográfica completa".

## D5 — Reservar semillas validadas por XEB, no ruido masivo

- **Descartado**: generar y almacenar grandes volúmenes de ruido cuántico
  "en bruto" para consumo posterior.
- **Motivo**: la randomness auditable por RCS es extremadamente cara por
  bit (el experimento de referencia certificó del orden de 71.000 bits en
  todo el protocolo); los experimentos de DP-SGD/smoothing necesitan
  órdenes de magnitud más ruido. Solución: validar por XEB solo semillas
  (cientos de bits) y expandirlas con un DRBG local.

## D6 — Backend intercambiable (simulador ↔ QPU real) desde el primer commit

- **Motivo**: el acceso a hardware real durante el hackathon es limitado y
  compartido entre equipos. Todo el pipeline debe poder ejecutarse contra
  `AerSimulator` con modelo de ruido, cambiando solo el objeto backend para
  correr contra hardware real. Minimiza el tiempo de desarrollo gastado en
  cola real.

## D7 — Marco de amenaza: manipulación/predictibilidad del generador, no mejora del bound matemático

- **Aclaración importante que debe repetirse en el pitch**: la randomness
  auditable NO mejora numéricamente el ε de DP ni el radio certificado de
  smoothing frente a un buen CSPRNG clásico. Lo que aporta es una prueba
  verificable de que el generador de ruido no pudo ser predicho ni
  manipulado por un adversario (incluyendo un insider con acceso
  privilegiado al sistema). Esta es la tesis única que conecta ambas
  aplicaciones — no dos ideas distintas.

## D8 — Caso de uso: biometría (aeropuerto/control de acceso), no ejemplos genéricos

- **Descartado**: usar el ataque de las gafas adversarias (Sharif et al.)
  como ejemplo genérico sin caso de uso, o mezclarlo con el ataque de
  spoofing por cabeza 3D impresa (Forbes/Android, 2018).
- **Motivo**: son dos amenazas de seguridad biométrica distintas
  (perturbación adversaria vs. spoofing físico) con defensas distintas.
  Mezclarlas introduce una inconsistencia técnica detectable por un jurado
  informado ("¿pero smoothing no resolvería esto?"). Se mantiene el caso
  de las gafas como bisagra hacia biometría, y se deja el caso de la
  cabeza 3D fuera del hilo principal de randomized smoothing.

## D9 — No atribuir la anécdota de las gafas a la persona real como "sospechoso"

- **Descartado**: usar la foto del investigador (Lujo Bauer, CMU) diciendo
  literalmente "podría ser un terrorista" señalando su imagen.
- **Motivo**: mezcla la imagen real de una persona identificable con una
  acusación hipotética. Se separa limpiamente: se cuenta el hecho real
  (fue identificado como Milla Jovovich) y LUEGO se extrapola de forma
  explícitamente hipotética a un escenario de control de acceso, sin
  volver a mencionar a la persona real de la foto en esa extrapolación.

## D10 — Puertas de un qubit con ángulo continuo aleatorio, no un set Clifford discreto

- **Descartado**: generar las puertas de un qubit del circuito RCS
  eligiendo entre un conjunto discreto de puertas Clifford (sx, x, y, z,
  h), combinado con `cx` para el entrelazamiento.
- **Motivo**: un circuito construido enteramente con puertas Clifford es
  un circuito estabilizador, simulable en tiempo polinómico clásico
  (teorema de Gottesman-Knill) — anula el propósito de RCS como fuente de
  dificultad clásica certificable. Se detectó al implementar porque el
  XEB score sobre simulador ideal daba valores erráticos (0 a 3.0) en vez
  de converger a 1.0. Solución: elegir el eje (rx/ry/rz) al azar pero con
  ángulo continuo uniforme en [0, 2π), lo que saca al circuito de la
  clase Clifford salvo por un conjunto de medida nula. Ver detalle y
  evidencia experimental en `docs/modules/rcs_xeb.md`.

## D11 — No añadir un chip QRNG comercial como fuente adicional

- **Descartado**: incorporar un generador cuántico de hardware dedicado
  (tipo ID Quantique u otro), distinto del QPU de IBM, como tercera
  fuente de entropía combinada en la semilla final.
- **Motivo**: un QRNG comercial es una caja negra — no hay forma de que
  un verificador externo confirme que sus bits provienen realmente de un
  proceso cuántico y no de ruido térmico disfrazado; solo se puede creer
  la palabra del fabricante. Es exactamente el tipo de fuente "hay que
  creer, no se puede demostrar" que la tesis del proyecto (D7) usa como
  problema a resolver — mezclarla como fuente "buena" en el pipeline de
  producción sería inconsistente con esa tesis, además de añadir una
  dependencia de hardware no garantizada por el hackathon. Si se quiere
  ilustrar el contraste en el pitch, mejor como punto de comparación
  explícito ("esto es lo que existe hoy, caja negra, vs. lo que nosotros
  verificamos matemáticamente"), nunca mezclado en la semilla real.

## D12 — HMAC-DRBG implementado directamente, no vía librería de terceros

- **Descartado**: depender de un paquete de PyPI para el DRBG NIST SP
  800-90A (Hash_DRBG / HMAC_DRBG / CTR_DRBG).
- **Motivo**: no hay una implementación madura y ampliamente usada en el
  ecosistema Python — la mayoría de librerías criptográficas (incluida
  `cryptography`, ya usada en el proyecto para el cifrado en reposo) no
  exponen un DRBG NIST configurable con semilla propia como primitiva
  pública. HMAC_DRBG (NIST SP 800-90A §10.1.2) es corto, está muy bien
  especificado y no tiene margen de ambigüedad de implementación, así
  que se implementó directamente en `seed_management/drbg.py` en vez de
  añadir una dependencia externa poco estándar para esto. Rango de
  aceptación XEB para validar una semilla (`[0.5, 1.5]` en
  `extraction.py`): un primer valor razonable dado lo observado
  empíricamente (converge a 1.0 con suficiente profundidad, ver D10),
  pendiente de validar contra literatura de umbrales XEB en producción.

## D13 — Bloque 3: solo randomized smoothing, DP-SGD queda como mención

- **Descartado**: implementar DP-SGD (Bloque 3a) con el mismo nivel de
  profundidad que randomized smoothing (Bloque 3b) para el hackathon.
- **Motivo**: dos razones independientes, cada una suficiente por sí
  sola.
  1. **Riesgo técnico**: las librerías estándar de DP-SGD (Opacus para
     PyTorch, TensorFlow Privacy) generan su propio ruido internamente
     con un CSPRNG normal. Para que la randomness auditable del
     proyecto cuente de verdad en el entrenamiento, hay que sustituir
     esa fuente interna por nuestro DRBG — una integración incierta con
     estructuras internas de PyTorch/TF, sin garantía de que sea viable
     de forma limpia en el tiempo disponible.
  2. **Coherencia de storytelling**: el pitch se centra en biometría y
     vectores de ataque sobre reconocimiento facial. DP (entrenamiento)
     y smoothing (inferencia) comparten el mismo vector de ataque de
     fondo, pero se aplican en momentos distintos del ciclo de vida del
     modelo — mezclar ambos con el mismo peso narrativo diluye el foco
     en vez de reforzarlo.
- **Qué se mantiene**: el diseño de DP-SGD sigue documentado en
  `docs/ARCHITECTURE.md` (Bloque 3a) como parte de la tesis completa, y se
  menciona en el pitch como extensión natural del mismo pipeline de
  randomness auditable — pero sin demo funcionando. El foco de
  implementación real es exclusivamente Bloque 3b.

## D14 — Framing de originalidad para el pitch: la fuente de ruido, no el modelo

- **Descartado**: apoyar el pitch en la afirmación "somos los primeros
  en ejecutar/verificar esto contra hardware real de IBM, demostrando
  que el esquema de Quantinuum/JPMorganChase (iones atrapados) funciona
  también en superconductores".
- **Motivo**: investigación web (septiembre 2026, no una revisión
  sistemática exhaustiva) muestra que XEB sobre hardware superconductor
  no es novedoso en absoluto — es el mismo método de Google Sycamore
  (2019), usado rutinariamente para caracterizar chips nuevos; hay un
  paper de 2026 dedicado a benchmarking de Heron vs. Eagle con estos
  protocolos, y es prácticamente seguro que IBM ya corre XEB
  internamente sobre sus propios procesadores. El campo de "certified
  randomness" está además muy activo ahora mismo (varios papers de
  finales de 2025 sobre extensiones del protocolo), lo que eleva el
  riesgo de que un jurado que conozca la literatura reciente desmonte
  la afirmación en vivo. Tampoco ayuda que el proyecto no ha verificado
  esto en hardware real todavía — solo en simulador.
- **Framing alternativo, más original y más defendible**: toda la
  literatura encontrada sobre "quantum + randomized smoothing" trata de
  **clasificadores que son ellos mismos cuánticos** (el modelo codifica
  el input en un estado cuántico y aplica smoothing dentro de ese
  modelo). No se encontró nada que combine específicamente una **fuente
  de entropía cuántica validada por XEB** (vía RCS+XEB) con **randomized
  smoothing clásico** (Cohen et al., sin modificar) sobre un
  **clasificador clásico**. Esa es la pieza real y menos transitada de
  la propuesta: no proponer un modelo cuántico, sino hacer auditable la
  fuente de ruido de una defensa clásica ya establecida — cerrando una
  asunción de confianza que ni el ML clásico ni el ML cuántico habían
  cuestionado hasta ahora. Coherente con la separación de los tres ejes
  (cuántica/IA/seguridad) que ya define `docs/SYSTEM_OVERVIEW.md`.
- **Frase defendible para el pitch** (evitar la versión "primera vez
  en el mundo"): *"no proponemos un modelo cuántico — proponemos que la
  fuente de ruido de una técnica de defensa ya existente sea auditable"*.
  Sobre hardware real de IBM: *"hasta donde hemos investigado, no
  encontramos una demo pública que aplique este patrón concreto a
  garantías de seguridad de ML"* — nunca "somos los primeros".
- **Ampliación (2026-09-28)**: búsqueda dirigida con referencias
  concretas (no una revisión sistemática) para `docs/project.md` — ver la
  sección "Literatura relacionada" de ese documento y el veredicto
  completo en `docs/historial/REVISION_EXTERNA.md`. Confirma la misma conclusión con
  papers identificables: la literatura de "quantum + randomized
  smoothing" encontrada trata de acelerar el cálculo de la certificación
  con computación cuántica (arXiv:2408.00895) o de proteger
  clasificadores que son ellos mismos cuánticos (arXiv:2211.00887); no
  se encontró ninguna publicación que combine una semilla de entropía
  validada por RCS+XEB con randomized smoothing clásico (Cohen et
  al., sin modificar) sobre un clasificador clásico. Hallazgo adicional
  relevante: Amer et al., "Applications of Certified Randomness", Nature
  Reviews Physics (2025, arXiv:2503.19759) — del mismo grupo de
  Quantinuum/JPMorganChase — señala explícitamente que no todas las
  aplicaciones de certified randomness se benefician de ella (algoritmos
  tipo Monte Carlo solo necesitan uniformidad, no impredecibilidad frente
  a un adversario). Es la misma distinción de D7, validada ahora desde la
  literatura original de certified randomness, no solo desde una
  revisión externa del proyecto.
- **Ampliación 2 (2026-09-28)**: verificado además que la literatura de
  "quantum + randomized smoothing" encontrada tiene una madurez
  tecnológica distinta a la del componente cuántico real de este
  proyecto. La aceleración vía estimación de amplitud cuántica
  (arXiv:2408.00895) es, por la naturaleza coherente del método, una
  construcción que hoy exige más profundidad de circuito de la que el
  hardware NISQ sostiene bien a escala útil, y no se confirmó ejecución
  en hardware real. El trabajo sobre clasificadores cuánticos robustos
  (arXiv:2211.00887) reporta resultados simulados con ruido calibrado de
  un dispositivo IBM de 7 qubits, no necesariamente ejecución directa.
  Hay debate activo en la comunidad en 2026 sobre la ventaja práctica
  real del ML cuántico en la era NISQ (arXiv:2607.07530, "The NISQ Trap:
  Eight Years of Demonstrations the Hardware Was Built to Lose"). Por
  contraste, el patrón de certified randomness que este proyecto adapta
  vía RCS+XEB no depende de tolerancia a fallos y ya tiene demostraciones
  reales en hardware NISQ actual (Google
  Sycamore 2019, Quantinuum H2-1 2025) — es precisamente el motivo por el
  que D4/D6 eligieron XEB y un backend intercambiable desde el primer
  commit. Conclusión para el pitch: la parte de la literatura que más de
  cerca toca "quantum + ML de seguridad" tiende a ser teórica o simulada;
  la parte de la que depende este proyecto ya es aplicable con el
  hardware de hoy — lo pendiente es ejecutarlo contra hardware real, no
  esperar a una generación de hardware futura. Añadido a `docs/project.md`
  junto al resto de la sección "Literatura relacionada".

## D15 — Nota técnica: viabilidad real hoy del acceso a hardware IBM (separada de la viabilidad regulatoria)

- **Pregunta que responde esta nota**: ¿el hardware/modelo de acceso de
  IBM de hoy permitiría desplegar este patrón (semillas validadas vía
  XEB + DRBG) en un caso de uso real de alta seguridad (banca, gobierno),
  a nivel puramente técnico — dejando fuera la cuestión regulatoria?
- **Conclusión**: sí, con matices. El patrón de "reserva de semillas
  resembrada con poca frecuencia" (D5) ya encaja con el modelo de acceso
  real de IBM en 2026 — el plan pay-as-you-go cobra solo el tiempo de
  ejecución en la QPU (la cola es gratis, ~$96/min de ejecución, bajando
  a $48/min en Premium), y ya existen despliegues on-premises de IBM
  Quantum System Two en manos de gobiernos (Gobierno Vasco, RIKEN, y un
  hub de defensa de armasuisse/ETH Zúrich en el CSCS de Lugano con
  procesador Nighthawk r2, previsto para finales de 2026). El escenario
  "una institución tiene su propia QPU físicamente aislada, sin
  compartir con terceros" ya no es hipotético hoy.
- **Lo que sigue siendo una limitación técnica real (no regulatoria)**:
  1. El XEB tal como lo usa el proyecto (D4) es evidencia de calidad de
     muestreo, no el protocolo completo de certified randomness con
     bound de min-entropía demostrado y verificación clásica rigurosa
     (Quantinuum/JPMorganChase, Nature 2025). Para un caso de uso
     bancario/gubernamental serio, ese es el salto técnico pendiente
     real — no un problema de hardware.
  2. Falta el cálculo formal del radio de robustez certificado
     (Cohen et al.) — hoy solo hay voto mayoritario empírico (ver
     `docs/historial/TASKS.md`, Bloque 3b).
  3. La verificación XEB escala mal clásicamente con el tamaño del
     circuito — autolimita el patrón a "validar semillas pequeñas",
     nunca a generar un volumen alto de ruido directo desde hardware
     (coherente con D5, no es una limitación nueva, solo se reafirma
     aquí en el contexto de producción real).
- **Qué NO afirmar en el pitch**: que el proyecto ya esté "listo para
  producción" en banca/gobierno. Lo que está demostrado es la viabilidad
  del acceso y del coste, no un sistema con las garantías matemáticas ni
  la certificación regulatoria que ese contexto exigiría.
- **Frase defendible para el pitch**: *"el acceso y el coste ya no son
  el obstáculo — hoy se puede desplegar este patrón sobre hardware
  aislado; lo que falta es cerrar el bound matemático riguroso y pasar
  la certificación regulatoria que un banco o gobierno exigirían"*.
- **Fuentes consultadas** (no exhaustivas, septiembre 2026): pricing
  pay-as-you-go/Flex/Premium de IBM Quantum Platform; despliegues
  on-premises de System Two (Gobierno Vasco 2025, RIKEN 2025,
  armasuisse/ETH Zúrich CSCS Lugano 2026).
- **Nota posterior (2026-11-28)**: el punto 2 de las limitaciones ya no
  aplica: `certify_radius` (Cohen et al.) está implementado e integrado
  en la interfaz (ver `docs/historial/TASKS.md`, Bloque 3b).

## D16 — Excepción puntual: imágenes originales de terceros en la pestaña Introducción

- **Contexto**: la norma general del proyecto (ver el comentario en
  `_attack_vectors_diagram_png`, `ui/app.py`) es no usar imágenes de
  terceros en la app — todo diagrama se genera con matplotlib. Para la
  nueva pestaña "Introducción" (muy visual, narrativa, pensada para
  causar impacto) se evaluó usar las fotos reales de los tres papers
  citados (panda/gibón de Goodfellow et al. 2014, señal de STOP de
  Eykholt et al. 2018, gafas adversarias + objetivo de Sharif et al.
  2016) en vez de los iconos genéricos ya generados.
- **Decisión**: sí, usarlas — con permiso explícito del usuario,
  incluida la foto real de Milla Jovovich (persona real, identificable,
  en la narrativa de "impersonación"). Extraídas directamente de los
  PDFs oficiales de cada paper (`pdfimages`, sin capturas de pantalla ni
  recompresión), con atribución completa en `ui/assets/ATTRIBUTIONS.md`.
- **Por qué es una excepción aceptable y no una reversión de la norma
  general**: las tres imágenes/pares son las figuras que los propios
  papers académicos ya publican y citan como ejemplo — reproducirlas
  aquí, citadas, es el mismo uso de comentario académico/educativo que
  hace el paper original. La foto de Milla Jovovich en concreto tiene
  licencia explícita verificable (CC BY-SA, Georges Biard) citada por el
  propio paper de Sharif et al.
- **Límite explícito**: el usuario aceptó esto para el contexto actual
  — "un espacio reducido y de investigación", "no se va a presentar esto
  más allá de una hackathon" — y dijo explícitamente que si el proyecto
  se oficializa más allá de eso, hay que revisar esta decisión (empezando
  por la foto de Milla Jovovich). Cualquier instancia futura de Claude
  que toque esta pestaña con el proyecto en un contexto distinto
  (producto real, repo público de una empresa, etc.) debe volver a
  preguntar antes de asumir que sigue vigente.
- **El resto de la app sigue la norma general sin cambios**: el
  diagrama de vectores de ataque (Resumen) y los diagramas nuevos de
  voto/insider de la propia Introducción siguen siendo 100% generados,
  sin imágenes de terceros — la excepción es solo para estos 3 pares de
  fotos concretos, con fuente y licencia verificadas.
- **Ampliación (2026-09-18)**: para el reveal interactivo (crossfade)
  del Caso 1 y el Caso 2, se pidió que la foto de destino fuera una
  imagen real reconocible (un gibón real, una señal de límite 45 real)
  en vez de la imagen del paper (que en ambos casos es *visualmente
  idéntica* a la original — ese es precisamente el punto científico,
  pero no funciona para un "reveal" dramático en vivo). Se añadieron
  `gibbon_target.jpg` (CC0, Zoosnow/Wikimedia Commons) y
  `speed_limit_45_target.png` (dominio público, señal oficial MUTCD
  R2-5b, Wikimedia Commons) — libres de terceros pero NO proceden de
  los papers citados, ver la nota en `ui/assets/ATTRIBUTIONS.md` para
  no confundirlas con evidencia académica original.

## D17 — Precisión de framing tras revisión externa + sección explícita de alcance real

- **Contexto**: `docs/project.md` (descripción objetiva del proyecto, creada
  para pasarla a otras IAs a modo de jurado técnico) se sometió a dos
  revisiones externas independientes. Ambas coincidieron en un mismo
  agujero conceptual y añadieron varias precisiones técnicas concretas.
  Registro completo de las dos revisiones y el veredicto punto por punto
  (incluida verificación contra el código real, no solo contra el
  texto) en `docs/historial/REVISION_EXTERNA.md`.
- **El hallazgo principal**: la frase "esta defensa depende de que el
  ruido sea impredecible" (versión anterior de `docs/project.md`) es
  demasiado fuerte y entra en tensión con D7. La demostración matemática
  de randomized smoothing (Cohen et al., 2019) se deriva de la
  distribución del ruido, no de que una semilla concreta sea secreta —
  el certificado sigue siendo válido aunque el atacante conozca el
  algoritmo, σ y el mecanismo de generación completos. La
  impredecibilidad importa para un modelo de amenaza distinto (un
  atacante adaptativo tratando de influir en el generador), no para la
  garantía matemática en sí. Hay además una tensión real de diseño que
  antes no estaba explicitada: que la semilla sea auditable (reconstruible
  por un tercero a partir de información pública) y que sea impredecible
  para un atacante son propiedades en tensión entre sí, no la misma cosa.
- **Verificación contra el código, no solo contra el texto de las
  revisiones**: se comprobó `dp_smoothing/dataset.py` (split
  train/test estratificado con scikit-learn, sin fuga — la crítica sobre
  posible fuga de datos no se sostiene) y `dp_smoothing/attack.py`
  (`pgd_targeted_attack` optimiza contra el modelo base sin ruido, no
  contra el clasificador suavizado — confirma que el ataque de la demo
  es no adaptativo respecto a la defensa, patrón de riesgo descrito en
  Athalye et al., "Obfuscated Gradients Give a False Sense of Security").
- **Cambios aplicados en `docs/project.md`**: reformulación de la frase de
  impredecibilidad; el hash de Bitcoin reformulado como compromiso
  público contra selección retrospectiva por el propio equipo, no como
  fuente incorruptible frente a cualquier adversario (un minero tiene
  margen real sobre el contenido del bloque); XEB aclarado como evidencia
  de fidelidad respecto al circuito ideal, no prueba de aleatoriedad
  criptográfica, con la nota de que el XEB calculado enteramente en
  simulador ideal es sobre todo una verificación de consistencia interna,
  no evidencia sobre hardware físico; "SHA-512 corrige sesgos" corregido
  a "condensa/acondiciona" (un condensador no puede sacar más entropía
  de la que entra); separación explícita entre "quantum aporta la
  semilla/entropía" y "el volumen de ruido que ve el modelo es clásico y
  determinista"; nota de que el ataque PGD no está adaptado al
  clasificador suavizado; precisión de qué significa el 99.9% de
  confianza del radio certificado (confianza en el procedimiento
  estadístico, no probabilidad de que una imagen concreta sea robusta).
- **Petición explícita del usuario que motivó ir más allá de las
  correcciones de redacción**: "quiero que sea muy honesto en la
  magnitud del aporte que es. Tanto a nivel conceptual como de los
  vectores de ataque que defiende (tanto en reconocimiento facial como
  en entrenamiento y otros derivados) esa humildad fruto de la profunda
  comprensión del modelo tiene que estar reflejada." Se añadió una
  sección nueva y prominente en `docs/project.md`, "Alcance real de la
  contribución", que declara sin ambigüedad: (1) a nivel conceptual, que
  ninguna garantía matemática mejora frente a un CSPRNG, solo se gana
  auditabilidad de la procedencia, sin comparación cuantitativa frente a
  alternativas no cuánticas de auditabilidad; (2) en reconocimiento
  facial, que el certificado formal no cubre el ataque de la propia
  demo, que no se ha probado ningún ataque adaptativo contra la defensa,
  que no se defiende spoofing físico, y que el modelo es un banco de
  pruebas de laboratorio sin evidencia de escalado; (3) en entrenamiento
  (DP-SGD), que el aporte es nulo, no parcial — no hay ninguna
  implementación, medición de ε, ni prueba de ataques de reconstrucción
  o membership inference; (4) que la extensión a "otros mecanismos
  estocásticos de ML" es una extrapolación arquitectónica razonable, no
  algo demostrado.
- **Qué NO se cambió y por qué**: no se añadió una sección de threat
  model completa ni una comparación simulador-ideal/simulador-con-ruido/
  hardware al flujo principal de la demo (sugeridas por una de las
  revisiones) — choca con la decisión ya tomada de priorizar simplicidad
  de la demo sobre profundidad técnica (ver `docs/historial/PROGRESS.md`, reversión
  previa de la integración del modelo robusto). No se bajó el perfil del
  caso de uso de reconocimiento facial a "mero proof-of-concept" — choca
  con D8/D9, que lo eligieron deliberadamente como bisagra narrativa. No
  se tocó la mención a DP-SGD como futuro trabajo — ya es consistente con
  D13, no hacía falta ir más lejos. La ejecución en hardware real de IBM
  sigue pendiente (ya estaba en `docs/historial/TASKS.md`); ambas revisiones externas
  confirman de forma independiente que es la brecha más importante entre
  lo que hay hoy y lo que sería más defendible ante un jurado técnico.

## D18 — Política de intentos fijos en la generación de semillas (no reintentar hasta conseguir N buenas)

- **Descartado**: la política original de `seed_pool/generate_pool.py`
  — reintentar automáticamente (hasta un límite `MAX_ATTEMPTS`) hasta
  conseguir `TARGET_POOL_SIZE` semillas válidas, descartando en silencio
  (solo por consola, sin registro permanente) los intentos que no
  validaban.
- **Motivo**: una revisión externa señaló, correctamente, que ese patrón
  — lanzar varias veces y quedarse con lo que convenga — es
  indistinguible de la selección retrospectiva favorable que el
  compromiso público del circuito vía Bitcoin (D11) pretendía evitar en
  primer lugar. No importa que nunca se haya usado con esa intención
  (de hecho, en la corrida original 10/10 intentos validaron a la
  primera, sin necesitar ningún reintento) — lo que importa es que el
  diseño lo permitía sin dejar rastro.
- **Solución**: número de intentos FIJO (`NUM_ATTEMPTS`), decidido y
  comprometido antes de lanzar la corrida — nunca se ajusta según
  cuántos intentos validen. Cada intento, acepte o no, queda registrado
  de forma permanente en `generation_log.json` (solo se añade, nunca se
  sobrescribe ni se recorta), con su XEB, su motivo de rechazo si lo
  hubo, y a partir de esta decisión también su `job_id` y marca de
  tiempo de envío (ver más abajo). Verificado con una corrida real: 5
  intentos fijos contra `ibm_kingston` dieron 0/5 validaciones, y los 5
  quedaron en el registro — comportamiento correcto bajo la primera
  situación real de rechazo que ha visto el proyecto.
- **Decisión relacionada, mismo motivo de fondo**: se amplió
  `rcs_xeb/experiment.py` para capturar `job_id` y marca de tiempo de
  envío en cada `CircuitScore` (antes se descartaban en cuanto se
  extraían los resultados). Sin esto, un XEB alto a la escala de
  circuito que usa este proyecto (8-12 qubits) es falsificable sin tocar
  hardware cuántico — calcular la distribución ideal para puntuarlo toma
  milisegundos, la misma capacidad que necesitaría un operador que
  quisiera fabricar el resultado. El identificador de trabajo y la
  marca de tiempo, más el compromiso del circuito vía Bitcoin, desplazan
  la raíz de confianza real a "IBM da fe de cuándo y contra qué backend
  se ejecutó un job concreto" — razonable y defendible, pero distinta de
  "esto es físicamente cuántico", y hay que declararlo así (ver
  "Límite más importante" en `docs/project.md`). No cierra el problema del
  todo: sigue dependiendo de que se pueda confiar en el registro de IBM.
  Solo el protocolo completo de Certified Randomness con ventana de
  reto-respuesta lo cerraría (D4, sigue fuera de alcance).

## D19 — Combinar la semilla con drand + Bitcoin (supuestos de seguridad independientes)

- **Contexto**: la tabla comparativa de D18/`docs/project.md` frente a drand
  y el beacon de NIST concluía que, usada sola, la fuente cuántica de
  este proyecto no demuestra aportar una propiedad de auditabilidad que
  drand no ofrezca ya, más barata y con confianza más distribuida. Una
  revisión externa propuso la tesis que faltaba: no competir con drand,
  complementarlo.
- **Decisión**: cada semilla se deriva ahora como
  `SHA-512(counts_cuánticos ‖ ronda_de_drand ‖ hash_de_bitcoin)`, no
  solo de los counts cuánticos. Implementado en
  `seed_management/drand_beacon.py` (fetch de la API pública de drand,
  mismo patrón que `rcs_xeb/public_seed.py` para Bitcoin — nunca cae en
  silencio a un valor arbitrario si drand no responde) y un parámetro
  nuevo `extra_entropy` en `extract_xeb_validated_seed()`
  (`seed_management/extraction.py`), con las etiquetas de las fuentes
  guardadas como metadata (`extra_entropy_sources` en
  `XebValidatedSeed`) — nunca los bytes de entropía en sí. Por defecto
  vacío: no cambia el comportamiento de ninguna llamada existente que
  no lo use explícitamente.
- **Motivo técnico**: drand depende de la dificultad del logaritmo
  discreto sobre curvas elípticas (firmas BLS por umbral) — un supuesto
  que un ordenador cuántico tolerante a fallos rompería (Shor). La
  medición cuántica de este proyecto depende de un supuesto distinto
  (dificultad de simular clásicamente el circuito, con los límites ya
  descritos en D18 a esta escala). Son supuestos independientes — no
  hay razón para esperar que fallen a la vez. Combinar fuentes
  independientes por hash es práctica estándar: la salida es al menos
  tan impredecible como la mejor de las fuentes que entran, y un
  atacante necesita comprometerlas todas, no solo una.
- **Verificado, no asumido**: la API de drand (`api.drand.sh/public/latest`)
  se probó contra una ronda real antes de integrarla (no se asumió el
  formato de memoria). Deliberadamente NO se verifica la firma BLS de
  la ronda contra la clave pública de drand — mismo nivel de confianza
  que ya acepta este proyecto para el hash de Bitcoin (se confía en el
  transporte HTTPS, no se reverifica criptográficamente el contenido).
  Sería una mejora natural, no implementada.
- **Aplicado a la reserva de semillas**: las diez semillas generadas
  bajo el proceso anterior a D18 (sin `job_id`/timestamp, con la
  política de reintentos descartada) se borraron de la reserva —no
  consumidas, eliminadas— y se regeneraron desde cero combinando drand
  y Bitcoin: 7 de 8 intentos fijos validaron contra `ibm_marrakesh`
  (XEB 0.50-0.72). Hallazgo no buscado: el mismo backend había dado XEB
  0.79-0.89 unas horas antes en la corrida original — la calibración de
  un dispositivo real cambia de una hora a otra, no solo entre
  backends distintos (ver D18).
- **Matización posterior (2026-11-28)**: el argumento de "supuestos
  independientes" solo vale frente a un atacante externo. A 8-12 qubits
  el circuito se simula en milisegundos, así que frente al operador el
  supuesto cuántico no se sostiene: puede fabricar los counts, y la
  garantía que queda es la de drand (D23 y D24 impiden que elija la
  semilla, no más). Ver "A quién protege la parte cuántica" en
  `docs/project.md`.

## D20 — Orden de revelado en la combinación con drand (D19 tenía un fallo real)

- **El fallo, encontrado por una revisión externa sobre el propio
  D19**: la propiedad de que "la semilla combinada es al menos tan
  impredecible como la mejor fuente" solo se cumple si ninguna entrada
  se fija después de conocer las demás. La primera implementación de
  D19 pedía la ronda de drand ANTES de ejecutar el circuito. En el
  modelo de amenaza de este proyecto, el operador controla de hecho los
  counts cuánticos a esta escala (puede fabricarlos, ver D18/"Límite
  más importante" en `docs/project.md`) — así que, con ese orden, un
  operador podría ver drand y Bitcoin primero, fabricar muchos
  conjuntos de counts con XEB válido, calcular el hash combinado de
  cada uno, y quedarse con el que más le convenga. La combinación no
  estorbaba nada frente a ese adversario concreto.
- **Verificado contra el código, no solo aceptado por argumento**: se
  confirmó el orden exacto en `generate_pool.py` antes de corregir —
  bitcoin → drand → ejecutar circuito. Exactamente el orden vulnerable
  descrito.
- **Corrección aplicada (parcial, no completa — hay que decirlo así)**:
  se reordenó el script para ejecutar el circuito ANTES de pedir drand
  — los counts quedan fijados cuando se pide la segunda fuente. Esto
  cierra la versión ingenua del ataque (cualquiera que use este mismo
  script tal cual no puede adaptar los counts a un drand que todavía no
  ha pedido). **No cierra el problema del todo**: no hay compromiso
  verificable por un tercero de que los counts se fijaran de verdad
  antes de conocer drand — mismo hueco de fondo que el de
  `job_id`/timestamp autorreportados (D18): depende de que el equipo
  reporte el orden con honestidad, no hay forma de que un auditor
  externo lo confirme de forma independiente.
- **Solución completa propuesta, no implementada**: publicar un
  compromiso (hash) de los counts, anclado externamente con marca de
  tiempo verificable (OpenTimestamps, que ancla hashes en Bitcoin y es
  gratuito) ANTES de que exista la ronda de drand elegida para
  combinar — solo entonces combinar con esa ronda ya publicada. Con ese
  orden, el operador tendría que comprometerse con los counts sin
  conocer todavía la entrada de drand, cerrando el hueco de verdad. No
  implementado: añade una dependencia externa nueva y una espera real
  (confirmación en Bitcoin, típicamente varios minutos, no controlable)
  que no encaja bien con el ritmo de una demo en vivo ni con el
  presupuesto de tiempo que queda del hackathon — decisión de alcance
  pendiente con el usuario, no una omisión.
  **Actualización: implementado en D23**, con sellos RFC 3161 de dos TSA
  en vez de OpenTimestamps (el recibo de OpenTimestamps no demuestra la
  hora hasta que se confirma en Bitcoin, ver D23).
- **Idea relacionada, tampoco implementada**: guardar junto al `job_id`
  las propiedades de calibración del backend en el momento del trabajo
  (error de puerta, error de lectura) y comparar el XEB observado
  contra el predicho por esa calibración (producto de fidelidades) —
  no es una prueba, pero un falsificador tendría que imitar también esa
  coherencia, y de paso explicaría con datos la deriva temporal ya
  observada (D18/D19) en vez de solo documentarla como hallazgo.

## D21 — Corrección de metodología: "cuota real" medía tiempo de cola, no tiempo facturado

- **El error**: todas las cifras de "cuota real consumida" citadas en
  este proyecto (en `docs/project.md`, `seed_pool/README.md`,
  `hardware_comparison/README.md`, `docs/historial/PROGRESS.md`) hasta este punto
  medían el tiempo transcurrido entre enviar un job a IBM y recibir su
  resultado (`time.perf_counter()` alrededor de la llamada bloqueante
  `job.result()`). Ese tiempo incluye la cola — IBM no descuenta el
  tiempo de cola del presupuesto de ejecución de la cuenta gratuita,
  solo el tiempo de ejecución real en el procesador.
- **Cómo se detectó**: al regenerar la reserva de semillas por tercera
  vez (D20), un job concreto tardó 2074.6s de reloj (~35 minutos, por
  una cola de `ibm_marrakesh` más cargada de lo normal en ese momento)
  según la medición del propio script — una cifra tan alta que motivó
  comprobarla contra la fuente real en vez de asumir que era correcta.
  `service.job(job_id).metrics()['usage']['qpu_charge_time_seconds']`
  dio **3 segundos** para ese mismo job.
- **Corrección aplicada**: se consultó la métrica de facturación real
  (`qpu_charge_time_seconds`) para los 25 trabajos que ya tenían
  `job_id` registrado (posteriores a D18) — suma exacta: **75.0
  segundos**, frente a las cifras de cientos/miles de segundos que se
  habían ido acumulando por el método anterior. Los 12 trabajos
  anteriores a la captura de `job_id` (las dos corridas de
  `hardware_comparison/` y el primer lote de diez semillas) no se
  pueden verificar con precisión — se estima el mismo orden de magnitud
  (~3s cada uno) por consistencia con los 25 sí medidos, dando un total
  aproximado de ~110s de los 600s disponibles (~18%), no las cifras que
  se venían citando (llegaron a acumularse más de 2800s de "cuota"
  medida por reloj, una cifra que de haber sido cierta habría agotado
  varias veces el presupuesto real).
- **Por qué importa, más allá del número en sí**: es el mismo tipo de
  error que este proyecto lleva toda la sesión corrigiendo en otros —
  medir/reportar algo sin verificarlo contra la fuente primaria. Se
  aplicó aquí el mismo criterio: al ver un valor que llamaba la
  atención (2074.6s para un circuito de 8 qubits, un tiempo de
  ejecución real físicamente implausible), se comprobó contra la API
  real en vez de aceptarlo. Corregido en todos los documentos que
  citaban la cifra antigua, sin reescribir las entradas ya cerradas de
  `docs/historial/PROGRESS.md` (quedan como registro de lo que se reportó en su
  momento, con una entrada nueva señalando la corrección).
- **Nota posterior (2026-11-28)**: tras los 40 intentos de D22, el total
  verificado con `qpu_charge_time_seconds` sobre los 65 trabajos con
  `job_id` es del orden de 230s de 600s (~38%), la cifra que citan
  `docs/project.md` y `seed_pool/README.md`. Los ~110s de arriba eran el total
  a fecha de D21.

## D22 — Selección de backend por calibración del layout físico, no por
   promedio de todo el chip — y su límite: la calibración publicada
   puede estar desactualizada frente al estado en vivo del dispositivo

- **El problema con la selección anterior (D18/D20)**: hasta ahora el
  backend se elegía por longitud de cola (D18) o a mano tras ver
  resultados de corridas anteriores (D20, "manual-select") — ninguna de
  las dos es una regla fijada de antemano y aplicada por código, y la
  segunda es exactamente el tipo de sesgo de selección post-hoc que un
  jurado técnico señalaría con razón.
- **Primer intento de regla objetiva, descartado antes de implementarlo**:
  "elegir el backend candidato con menor error medio de puerta de dos
  qubits en todo el chip" (`backend.properties()` promediado). Se
  comprobó con datos reales antes de codificarlo, no se asumió: el
  2026-09-28 `ibm_kingston` tenía **menor** error medio de todo el chip
  (0.031) que `ibm_marrakesh` (0.051), pese a que `ibm_kingston` había
  fallado 13/13 intentos ese mismo día frente a los éxitos repetidos de
  `ibm_marrakesh`. El promedio de todo el chip no predice el rendimiento
  real de un circuito concreto, porque el transpilador solo usa un
  puñado de qubits/acopladores físicos — pueden estar muy por encima o
  por debajo de la media del chip.
- **Regla implementada** (`rcs_xeb/backend.py:pick_backend_by_layout_calibration`):
  para cada backend candidato, transpila el circuito real que se va a
  ejecutar (`generate_preset_pass_manager`), identifica los pares de
  qubits físicos concretos que el transpilador asigna a puertas de dos
  qubits para ESE circuito en ESE backend, y compara el error medio
  (`gate_error`) de justo esos acopladores — no del chip entero. Se
  decide antes de enviar nada a ejecución real, con los tres candidatos
  siempre evaluados y registrados (`backend_selection_candidates`,
  `backend_selection_layout_errors` en cada entrada del log), no solo el
  ganador.
- **Resultado al aplicarla (dos lotes de 20 intentos fijos cada uno,
  2026-09-28 ~15:31–15:53 UTC)**: la regla eligió `ibm_marrakesh` las 40
  veces, en ambos lotes (error de layout más bajo de los tres
  candidatos: 0.00222 frente a 0.00272 de `ibm_kingston` y 0.00449 de
  `ibm_fez` — idéntico en las 40 entradas, porque el snapshot de
  calibración que sirve `backend.properties()` no cambió en esa ventana
  de ~22 minutos). El rendimiento real fue malo de forma sostenida:
  primer lote, XEB entre 0.15 y 0.27 en 19 de los 20 intentos, con un
  único éxito aislado (XEB=0.5717) — 1/20 validó. Segundo lote,
  lanzado inmediatamente después con las colas de los tres candidatos
  ya comprobadas como bajas (`ibm_fez`=2, `ibm_kingston`=6,
  `ibm_marrakesh`=1 en pending_jobs), mismo patrón: XEB entre 0.16 y
  0.32 en 17 de los 20 intentos, tres éxitos (XEB 0.607, 0.615, 0.688)
  — 3/20 validó. **Total combinado: 4/40 (10%)**, muy por debajo de
  cualquiera de las corridas previas de `ibm_marrakesh` en solitario
  (10/10, 7/8, 3/4). Cada uno de los 40 intentos tiene `job_id` y
  timestamp reales (separados ~20–30s en ejecución normal, con tramos
  más lentos por cola real — todo verificado contra
  `generation_log.json`, no un artefacto del script) — no hay indicio
  de que el código repitiera un resultado cacheado ni de que la
  identidad del job se reutilizara entre intentos.
- **Interpretación honesta**: la regla es estrictamente mejor que las
  dos anteriores (objetiva, específica del layout, fijada de antemano),
  pero sigue teniendo un límite que ninguna regla basada solo en
  calibración publicada puede resolver — el snapshot de calibración de
  IBM se actualiza de forma periódica, no continua, así que puede
  quedarse desfasado frente al estado real del dispositivo en un
  momento dado. Ese día concreto, `ibm_marrakesh` rindió muy por debajo
  de lo que su última calibración publicada indicaba, durante varios
  minutos seguidos, sin que la regla tuviera forma de saberlo de
  antemano. Esto es una extensión, con datos nuevos y más contundentes,
  del mismo hallazgo de deriva temporal ya documentado en D18/D19 — no
  una contradicción de la regla, sino la confirmación de que ninguna
  regla basada únicamente en calibración (sea del chip entero o del
  layout específico) puede anticipar una degradación que todavía no se
  ha reflejado en el snapshot publicado.
- **Verificación posterior (octava revisión externa)**: una revisión
  señaló, con razón, que la explicación anterior era una interpretación
  plausible pero no comprobada, con dos alternativas igual de válidas
  sin descartar: (a) que la regla de selección transpilara el circuito
  para elegir backend y el envío real volviera a transpilar por
  separado, sin `seed_transpiler` fijado, aterrizando en qubits físicos
  distintos de los evaluados; (b) que los propios cambios de código
  (D19/D20/D22) hubieran introducido una regresión que corrompiera los
  counts o el cálculo de XEB. Ambas se comprobaron sin gastar cuota:
  (a) transpilar el mismo circuito contra `ibm_marrakesh` tres veces
  seguidas, simulando por separado el paso de selección y el de
  ejecución, dio exactamente los mismos qubits físicos las tres veces
  — determinismo explicado por la conectividad fija en cadena lineal
  del propio circuito RCS (`rcs_xeb/circuits.py`: patrón brickwork
  siempre sobre los mismos pares lógicos adyacentes, solo cambian los
  ángulos con la semilla), no evidencia de nondeterminismo del
  transpilador para esta familia de circuitos — descarta (a); (b) se
  corrió el pipeline sin modificar, con el `AerSimulator` ideal, dando
  XEB≈1.12 (sin regresión en el cálculo), y se corrió contra un
  `AerSimulator.from_backend(ibm_marrakesh)` con la calibración vigente
  para los mismos circuitos exactos (mismo `circuit_seed`) que en
  hardware real dieron XEB 0.15-0.61 — el modelo de ruido dio **0.68 a
  0.94** para esos mismos circuitos, no ~0.2 — descarta (b): el código
  no está corrompiendo nada, y la propia calibración vigente predice
  buen rendimiento. La conclusión original queda verificada, no solo
  argumentada: el hardware real rindió peor de lo que su calibración
  publicada indicaba, en una ventana de varios minutos, sin que ningún
  bug de este proyecto lo explique.
- **No implementado, y por qué**: no se ha añadido un mecanismo híbrido
  que pondere también el rendimiento empírico reciente (p. ej., éxito/
  fallo de los últimos N intentos por backend) junto a la calibración
  publicada. Sería técnicamente razonable y seguiría siendo una regla
  fijada por código, no una elección manual, pero introduce una
  decisión de diseño (cómo ponderar, con qué ventana temporal) que no
  se ha evaluado con el rigor que merece dentro del tiempo restante —
  queda documentado como línea futura, no como omisión silenciosa.

## D23 — Compromiso de los counts con sello de tiempo RFC 3161 en dos TSA antes de drand

- **Problema que cierra**: el hueco que D20 dejó abierto. Con el orden de
  D20 (circuito antes que drand), nada demostraba a un tercero que los
  counts se fijaran de verdad antes de conocer la ronda de drand: dependía
  de que el equipo dijera la verdad. Como a 8-12 qubits el operador puede
  fabricar counts con XEB válido ("Límite más importante" en
  `docs/project.md`), un operador malicioso podía ver drand, probar counts
  falsos y quedarse con la semilla que le conviniera.
- **Decisión**: tras ejecutar el circuito, se calcula
  `SHA-256(JSON canónico de counts + job_id + semilla del circuito +
  hash del bloque + backend + parámetros + sal aleatoria)` y se sella en
  **dos autoridades de sellado de tiempo RFC 3161 independientes**
  (FreeTSA y DigiCert). La ronda de drand que se combina ya no es "la
  última", sino la **primera cuya hora programada es posterior al sello
  más tardío + 2 s**, calculada a partir de la génesis y el periodo de
  la cadena de drand. El resto no cambia:
  `semilla = SHA-512(counts ‖ ronda_drand ‖ hash_bitcoin)`.
- **Qué gana**: aunque los counts fueran falsos, el operador los fija sin
  saber qué ronda de drand saldrá, así que no puede elegir la semilla.
  Falsificar la parte cuántica deja de dar el control de la semilla: la
  semilla sigue siendo al menos tan impredecible como drand.
- **Por qué RFC 3161 y no OpenTimestamps (lo que proponía D20)**: el
  recibo de OpenTimestamps llega al instante pero no demuestra ninguna
  hora; la hora la da el bloque de Bitcoin en el que se ancla, que llega
  de minutos a horas después, cuando la ronda de drand ya existe. Para
  demostrar "antes de drand" habría que esperar esa confirmación en cada
  intento. Una TSA devuelve en menos de un segundo un token firmado con
  la hora, estándar (y con validez legal en la UE, eIDAS), verificable
  con `openssl ts -verify`. El precio es confiar en la TSA; por eso son
  dos de operadores independientes (tendrían que coludir para antedatar).
  Se verificó antes de implementar que ambas responden y que sus tokens
  verifican (FreeTSA con su raíz, fijada en
  `seed_management/tsa_certs/`; DigiCert con las raíces de `certifi`).
- **Commit-reveal (resuelve también la paradoja auditable/secreta de
  D17)**: la sal hace que el compromiso no revele nada de los counts. Los
  counts, la sal y los sellos se guardan solo en la reserva cifrada
  (`XebValidatedSeed.audit_record`) y `SeedStore.export_audit` solo
  exporta semillas ya consumidas. Secreta mientras se usa, auditable
  después. `seed_pool/verify_seed.py` recalcula compromiso, sellos,
  orden, ronda de drand, bloque de Bitcoin, semilla y XEB, y dice
  explícitamente lo que no puede comprobar.
- **Implementación**: `seed_management/timestamp_commit.py`,
  `seed_management/audit.py`, `first_round_after`/`wait_for_drand_round`
  en `seed_management/drand_beacon.py`, nuevo orden en
  `seed_pool/generate_pool.py` (`protocol_version`
  `D23-tsa-commit-before-drand`), y modo `--simulator` (AerSimulator
  ideal, reserva y registro aparte, D6). Tests en
  `tests/test_timestamp_commit.py`, contra las TSA y drand reales.
  Probado de punta a punta en simulador el 2026-11-28: 3/3 semillas, cada
  una con la primera ronda posterior a su sello; la auditoría de una
  semilla consumida pasa los 10 controles, y alterar un solo count hace
  fallar compromiso, semilla y XEB.
- **Lo que NO resuelve**:
  1. Confianza en las TSA (repartida entre dos).
  2. Quien selle en secreto k conjuntos de counts puede, al ver drand,
     publicar solo el que le convenga: hasta log2(k) bits de sesgo, no el
     control de la semilla. **Cerrado en D24** (publicación en Rekor y
     comprobación de completitud).
  3. La parte cuántica sigue siendo falsificable a esta escala. Lo que
     cambia es que falsificarla ya no da el control de la semilla.
  4. Las 4 semillas de hardware real que hay hoy en la reserva son
     anteriores a D23 y no tienen esta propiedad. Hace falta un lote
     nuevo con la cuenta nueva de IBM.

## D24 — Publicar cada compromiso en Rekor antes de drand (cierra el hueco de "abortar a conveniencia" de D23)

- **El hueco**: con D23, el operador podía sellar un intento en las TSA,
  ver la ronda de drand y, si la semilla no le convenía, no apuntarlo en
  `generation_log.json` (que escribe él). Es la selección retrospectiva
  de D18 volviendo por otra puerta: hasta log2(k) bits de sesgo con k
  intentos ocultos.
- **Decisión**: el proyecto firma cada compromiso con una clave ECDSA
  P-256 propia, cuya parte pública está fijada en el repo
  (`seed_management/rekor_public_key.pem`; la privada no se versiona), y
  lo publica en **Rekor**, el registro de transparencia público y de
  solo añadir de Sigstore, como entrada `hashedrekord`. La ronda de drand
  pasa a ser la primera posterior al más tardío de los tres sellos (las
  dos TSA y la hora de integración en Rekor). Cualquier decisión tomada
  viendo drand llega cuando el compromiso ya es público e imborrable.
- **Comprobación de completitud**: el auditor enumera todas las entradas
  de la clave del proyecto en Rekor y exige que cada una aparezca en el
  registro público de intentos, aceptada o rechazada
  (`seed_pool/verify_seed.py --completeness`). Un intento descartado en
  secreto queda a la vista. Un compromiso firmado con otra clave no vale
  para generar una semilla, así que esconderlo con otra clave no sirve.
- **Verificación sin fiarse de la API**: se comprueba que la entrada sella
  el hash, que la firma es de la clave fijada en el repo, y que Rekor
  firmó su hora de integración (*signed entry timestamp*) con la clave de
  esa instancia, también fijada en el repo
  (`seed_management/rekor_keys/`, su SHA-256 coincide con el `logID`).
  Antedatar la hora rompe esa firma (hay test).
- **Instancias**: producción (`rekor.sigstore.dev`) para hardware real;
  staging (`rekor.sigstage.dev`), la instancia de pruebas de Sigstore,
  para `--simulator` y los tests. Todo lo publicado es público y
  permanente; solo se publica un hash con sal, que no revela los counts.
- **Implementación**: `seed_management/rekor_log.py`;
  `audit.py` (`commitment_time`, control "publicado en Rekor",
  `audit_completeness`); nuevo paso en `generate_pool.py`
  (`protocol_version` `D24-tsa-rekor-commit-before-drand`,
  `--init-rekor-key`). Tests en `tests/test_rekor_log.py` (lógica con un
  Rekor falso, sin red, más una publicación real en staging). Probado de
  punta a punta en simulador el 2026-11-28: 3/3 semillas publicadas en
  Rekor staging antes de su ronda; auditoría superada (12 controles); al
  quitar un intento de una copia del registro, la completitud falla y
  señala la entrada de Rekor no declarada.
- **Lo que NO resuelve**:
  1. El índice de búsqueda por clave de Rekor no tiene garantía
     criptográfica de completitud; la garantía fuerte exige monitorizar el
     log entero. Se usa el índice y se dice así en el informe.
  2. Quien tenga la clave privada puede publicar en nombre del proyecto.
     Si se filtra, hay que rotarla y declararlo.
  3. Abortar antes de publicar en Rekor no da ventaja (aún no se conoce
     drand), así que no hace falta cubrirlo.
  4. Sigue sin ligar la semilla auditada con el ruido que se usó de verdad
     en cada inferencia (hueco 2, no abordado aquí).
- **Primer lote real con D23+D24 (2026-11-28, cuenta nueva de IBM)**:
  30/30 intentos validaron en `ibm_marrakesh` (XEB 0,585-0,843, mediana
  0,70), 30 `job_id` distintos, 90 s de cuota facturada, 30 compromisos en
  Rekor de producción y completitud verificada. Número de intentos subido
  de 20 a 30 antes de lanzar. El 100% contrasta con el 10% de D22 y
  confirma la deriva de calidad del chip de un día a otro. El circuito sale
  del bloque de Bitcoin, que cambia cada ~10 min: los 30 intentos usan 4
  circuitos distintos, cada uno con counts y ronda de drand propios.
  Ese mismo día se borraron de la reserva las 5 semillas sin consumir que
  no tenían traza en Rekor (4 de hardware de D22 y 1 de simulador); como
  en D19, sus entradas del registro se conservan, marcadas como
  invalidadas.

## D25 — El auditor ligaba mal dos cosas: la etiqueta de cada sello y la hora de envío

- **Hueco 1: etiqueta de la TSA sin ligar a quien firmó.** Cada sello se
  verificaba contra un conjunto de raíces de confianza (certifi + FreeTSA)
  y el control "dos TSA distintas" se creía la etiqueta del registro.
  Comprobado con una auditoría real manipulada: el mismo sello de FreeTSA,
  duplicado y etiquetado como "digicert", superaba la auditoría. "Dos TSA
  independientes" podía ser en realidad una.
- **Arreglo:** cada TSA se verifica SOLO contra su propia raíz, fijada en
  `seed_management/tsa_certs/` (FreeTSA; "DigiCert Trusted Root G4", la
  raíz de la cadena de timestamp.digicert.com). Se exige cada TSA de la
  lista exactamente una vez y sellos distintos. El sello duplicado ya no
  pasa (falla "dos TSA distintas" y "sello digicert").
- **Hueco 2: la hora de envío declarada a IBM no se comprobaba.** Un
  `submitted_at` de 2020 superaba la auditoría.
- **Arreglo, en dos niveles, porque no todo el mundo puede consultar IBM:**
  1. Para cualquiera: coherencia, el envío tiene que ser anterior al
     primer sello (1 s de margen por el truncado de la TSA).
  2. Con las credenciales de la cuenta que envió el job: se consulta el
     job y se confirman la hora de creación (tolerancia 10 s), el backend
     y que los counts son idénticos a los comprometidos. Sin credenciales
     sale como "no verificable desde fuera", no como fallo.
- **Verificado:** los tres ataques (sello duplicado, hora de 2020, hora
  posterior al sello) fallan ahora; las 10 auditorías publicadas en
  `seed_pool/auditorias/` siguen pasando, con la comprobación de IBM
  (diferencia de hora de 0,2 s en el ejemplo). Tests en
  `tests/test_timestamp_commit.py`.
- **Lo que sigue sin cerrar:** la hora de envío solo se confirma con
  acceso a la cuenta (o pidiéndoselo a IBM), y la confianza en cada TSA y
  en IBM sigue ahí. Lo que se ha cerrado es que el registro pudiera
  mentir sobre cuál de ellas firmó o sobre cuándo se envió el job sin que
  el auditor lo notara.

## D26 — Registro público de cada decisión de la defensa (cierra el "hueco 2")

- **El hueco**: D23-D25 demuestran de dónde salió una semilla, pero no que
  la defensa usara ESA semilla al clasificar una foto. Un insider podía usar
  otro ruido, otro modelo, o cambiar el resultado, y enseñar después una
  semilla impecable. Con el enfoque del pitch en la auditabilidad del
  origen del ruido (no en la defensa), este eslabón pasa a ser central.
- **Decisión**: cada defensa en modo Real deja, en el momento de decidir,
  un registro con la semilla (`seed_id` y su compromiso de D24), el hash de
  la foto de entrada, la huella de todos los pesos del modelo, sigma y nº
  de copias, el hash de los bytes exactos que generó el DRBG (`HashingDrbg`)
  y los votos. Se firma con la clave del proyecto y se publica en Rekor,
  como D24 (`seed_management/inference_log.py`). La semilla consumida se
  publica a la vez en `seed_pool/auditorias/`.
- **Verificación** (`seed_pool/verify_inference.py`,
  `seed_management/inference_audit.py`): registro íntegro; publicado en
  Rekor a la hora de la decisión (máx. 5 min después); la semilla supera
  D23-D25 y es la del registro; era la siguiente en orden; el modelo y la
  foto guardados dan las huellas registradas; y, regenerando el ruido
  desde la semilla revelada, el hash del ruido y los votos coinciden.
- **Orden fijo de consumo**: el modo Real ya no deja elegir semilla; usa
  siempre la siguiente en orden de generación (`next_seed_in_order`). Así
  el operador no puede escoger la semilla que deja pasar un ataque
  concreto. Las semillas consumidas fuera de una decisión (pruebas,
  ejemplos) tienen que estar publicadas en `seed_pool/auditorias/`; si no,
  el auditor las cuenta como saltadas.
- **Modelo reproducible**: la interfaz entrena ahora con
  `torch.manual_seed(0)`, para que la huella del modelo sea la misma en
  cada sesión. Efecto lateral buscado: el modelo de la demo es el mismo
  que el de `demo_examples/`.
- **Nunca bloquea la demo**: si Rekor no responde, la decisión se guarda en
  local marcada como no publicada y la interfaz avisa; el auditor la marca
  como fallo, porque sin publicación no prueba que se registrara al decidir.
- **Tests** (`tests/test_inference_log.py`, sin red y sin escribir en el
  repo): una decisión registrada con una semilla real ya publicada supera
  la auditoría; cambiar el resultado (aunque se recalcule el hash del
  registro), cambiar el ruido o saltarse una semilla se detectan. Un error
  durante el desarrollo (rutas fijadas al importar el módulo) hizo que el
  test de la interfaz escribiera en las rutas reales; se detectó, se
  borraron los ficheros generados y las rutas se resuelven ahora al llamar.
- **Lo que NO cierra**: quien tenga la clave de la reserva puede leer la
  siguiente semilla y pasársela a un atacante (con el orden fijo, además,
  sabe cuál toca). Eso lo cubren el cifrado y la custodia de claves (HSM en
  producción), no la auditoría. En producción, la foto es un dato
  biométrico: se publicaría su hash y la imagen se entregaría al auditor
  bajo acuerdo.
- **Probado en producción (2026-11-28)**: decisión #1 con la semilla real
  `182a77a2…` (la siguiente en orden), pareja #34 → #7, publicada en Rekor
  de producción (índice 4164931776). `verify_inference.py --last`: 9/9
  controles, con 3.276.800 bytes de ruido regenerados desde la semilla y
  la decisión recalculada idéntica (#34, 200/200). La huella del modelo
  coincide con la de otra ejecución: la semilla fija hace el modelo
  reproducible.
