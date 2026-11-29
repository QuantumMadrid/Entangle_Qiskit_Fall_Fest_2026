# Descripción del proyecto

## Resumen

Proyecto desarrollado para un hackathon de IBM sobre computación cuántica.
Utiliza aleatoriedad generada y verificada en un ordenador cuántico como
fuente de ruido para una técnica de defensa de modelos de inteligencia
artificial frente a ataques adversarios.

La aleatoriedad se obtiene ejecutando circuitos de Random Circuit Sampling
(RCS) y se verifica con cross-entropy benchmarking (XEB). De los
resultados se extrae una semilla corta, que se expande con un generador
determinista de bits aleatorios (DRBG) estandarizado. El ruido resultante
se aplica en randomized smoothing, una técnica que protege a un
clasificador de reconocimiento facial frente a imágenes manipuladas.

## Problema que aborda

Los modelos de visión artificial pueden ser engañados con perturbaciones
pequeñas, a menudo imperceptibles, sobre la imagen de entrada. Ejemplos
publicados:

- Una imagen de un panda con ruido añadido clasificada como gibón con un
  99.3% de confianza (Goodfellow et al., 2014).
- Una señal de stop con pegatinas clasificada como límite de velocidad
  en pruebas de campo (Eykholt et al., 2018).
- Una persona con unas gafas impresas identificada por un sistema de
  reconocimiento facial como otra persona (Sharif et al., 2016).

En un sistema de control de acceso biométrico, este tipo de ataque
permitiría a una persona hacerse pasar por otra.

Randomized smoothing es una defensa conocida: en lugar de clasificar la
imagen una vez, se clasifican muchas copias con ruido aleatorio añadido
y se elige la identidad más votada. Si la votación es suficientemente
estable, se puede calcular un radio de robustez certificado: una
garantía matemática de que ninguna perturbación menor que ese radio
cambia la predicción.

La garantía matemática de randomized smoothing (Cohen et al., 2019) se
deriva de la distribución del ruido, no del secreto de una semilla
concreta: el certificado sigue siendo válido aunque un atacante conozca
el algoritmo, la desviación típica y el mecanismo de generación
completos. La impredecibilidad de la semilla no es, por tanto, un
requisito de esa demostración matemática; es relevante en un modelo de
amenaza distinto, el de un atacante adaptativo que intenta influir o
predecir el generador de ruido para diseñar una perturbación a medida
del mecanismo de defensa concreto. Con un generador clásico, la calidad
y el origen de ese ruido se asumen; no hay forma de que un tercero
verifique que no fue predicho o manipulado por quien opera el sistema.

## Planteamiento

El proyecto sustituye la semilla de un generador de ruido clásico por una
que procede de un experimento cuántico verificable. La parte cuántica
aporta únicamente esa semilla, un volumen pequeño de bits; el ruido
gaussiano que efectivamente ve el modelo, en volumen, se produce de forma
determinista y clásica a partir de ella. La aportación de la parte
cuántica es la auditabilidad del origen de esa semilla, no una mejora de
las garantías matemáticas: el radio certificado de randomized smoothing
es el mismo con una semilla de origen cuántico que con un generador
clásico criptográficamente seguro.

Hay una tensión de diseño entre esos dos objetivos que conviene explicitar:
que la semilla sea auditable (reconstruible y verificable por un
tercero a partir de información pública) y que sea impredecible para un
atacante son propiedades en tensión. Una semilla suficientemente pública
como para ser auditada por un tercero después del hecho ya no es secreta
frente a un atacante en ese mismo momento. El objetivo del proyecto no es
el secreto frente a un atacante externo, sino la trazabilidad frente a la
manipulación del propio operador del sistema.

Esto último no es exclusivo de una fuente cuántica: un sistema clásico
también puede lograr distintos grados de auditabilidad con mecanismos ya
establecidos y con años de despliegue real — módulos de seguridad
hardware (HSM), remote attestation, registros append-only, esquemas de
compromiso criptográfico, randomness beacons públicos verificables, o
entornos de ejecución de confianza (TEE). Este proyecto no investiga si
el quantum es la única vía hacia la auditabilidad de una fuente de
ruido — no lo es —, sino si una fuente de entropía físicamente
fundamentada y externamente verificable aporta valor como mecanismo
adicional, no como sustituto necesario de esos mecanismos clásicos ni
como la única forma de conseguir ese resultado.

**Comparación concreta con dos randomness beacons clásicos ya
desplegados.** drand (League of Entropy) es un servicio distribuido
mantenido por varios operadores independientes (Cloudflare, EPFL,
Protocol Labs y otros): cada ronda, un umbral de esos operadores combina
firmas parciales (BLS por umbral) en un único valor aleatorio, publicado
cada pocos segundos y verificable por cualquiera contra una clave
pública, sin depender de un único operador. NIST mantiene (o ha
mantenido — su estado operativo exacto a día de hoy no se ha podido
verificar al escribir esto) un servicio de randomness beacon propio, con
los valores encadenados por hash para que no puedan alterarse
retroactivamente una vez publicados, firmado por NIST como operador
único.

| | drand | NIST Randomness Beacon | Este proyecto (RCS+XEB) |
|---|---|---|---|
| En qué confías | Que menos de un umbral de operadores independientes colude | Que NIST, como operador único, no manipula el valor antes de publicarlo | Que el equipo reporta con honestidad un identificador de trabajo y una marca de tiempo, más el compromiso público del circuito vía Bitcoin — ver la matización siguiente |
| Base de la seguridad | Criptográfica (firma umbral), no depende de que nada sea difícil de simular clásicamente | Cadena de hashes + confianza en un operador único | Dificultad de simulación clásica en el diseño teórico del protocolo completo; a la escala de circuito usada aquí (8-12 qubits), esa dificultad no se sostiene en la práctica (ver "Límite más importante" más abajo) |
| Coste de desplegar | Bajo — consumir un servicio ya público y gratuito | Bajo — consumir un servicio ya público, si sigue operativo | Alto — acceso a hardware cuántico, cuota de ejecución, cola compartida |

**Sobre "que el equipo reporta con honestidad" en la fila de arriba —
por qué no dice simplemente "que IBM da fe".** Los trabajos de IBM
Quantum Platform están ligados a la cuenta/instancia que los envía:
recuperar un trabajo (`service.job(job_id)`) requiere autenticación con
acceso a esa instancia concreta — no existe una consulta pública de un
`job_id` sin esas credenciales. Un auditor externo no puede, por su
cuenta, coger un `job_id` publicado y confirmar contra IBM que es real;
depende de que el equipo le conceda acceso delegado a la cuenta, o de
que IBM confirme el trabajo bajo petición expresa — ninguna de las dos
cosas es automática ni está montada todavía en este proyecto. Sin ese
paso adicional, la raíz de confianza real y actual es más estrecha que
"IBM da fe": es "confiar en que el equipo reporta el `job_id` con
honestidad", verificable por un tercero solo si el equipo coopera
activamente, no de forma independiente y unilateral.

**La pregunta honesta que deja esta comparación**: frente a drand en
concreto, que ya ofrece una fuente pública, verificable por cualquiera,
con distribución de confianza entre varios operadores independientes y
coste operativo prácticamente nulo, este proyecto no demuestra que la
fuente cuántica, usada sola, aporte una propiedad de auditabilidad que
drand no ofrezca ya, de forma más barata y con un modelo de confianza
más distribuido.

**La tesis que sí se sostiene: complementar, no competir.** drand
depende de la dificultad del logaritmo discreto sobre curvas elípticas
(firmas BLS) — un supuesto que un ordenador cuántico tolerante a fallos
rompería (algoritmo de Shor). La medición cuántica de este proyecto
depende de un supuesto distinto (dificultad de simular clásicamente un
circuito, con los límites ya descritos a esta escala). Son supuestos
independientes: no hay razón para esperar que fallen a la vez. Combinar
ambas fuentes por hash — práctica estándar en construcción de
generadores de aleatoriedad — no hace que ninguna de las dos sea más
fuerte por separado, pero sí hace que la semilla resultante sea al
menos tan impredecible como la mejor de las dos, y obliga a un atacante
a comprometer ambas, no solo una, para predecirla. Implementado: cada
semilla de la reserva de este proyecto se deriva ahora como
`SHA-512(counts_cuánticos ‖ ronda_de_drand ‖ hash_de_bitcoin)` — ver
"Validación en hardware real" más abajo para la corrida real que lo
demuestra. El mensaje honesto no es "somos mejores que drand" — es "no
competimos con drand, lo complementamos con una fuente cuyos supuestos
de seguridad no caen a la vez", coherente con "mecanismo adicional, no
sustituto" ya declarado más arriba.

**Matización importante, encontrada por una revisión externa después
de implementar lo anterior**: la propiedad "al menos tan impredecible
como la mejor de las dos" solo se sostiene si ninguna fuente se fija
después de conocer las demás. El operador de este proyecto controla de
hecho la medición cuántica a esta escala de circuito (puede fabricar
counts, ver "Límite más importante" más abajo) — así que si viera la
ronda de drand y el hash de Bitcoin antes de fijar los counts, podría
probar muchos conjuntos falsos hasta que el hash combinado le
conviniera, y la combinación no estorbaría nada. Se corrigió el orden
de ejecución (fijar los counts antes de pedir la ronda de drand, no
después) — cierra la versión más directa del problema, pero no del
todo: no hay compromiso de los counts verificable por un tercero, así
que sigue dependiendo de que el equipo reporte el orden con honestidad.
**Cerrado en el código por D23**: tras ejecutar el circuito, el hash de
los counts (con una sal) se sella en dos autoridades de sellado de
tiempo RFC 3161 independientes, y la ronda de drand que se combina es la
primera posterior al sello. Un tercero puede comprobar que los counts se
fijaron antes de que existiera esa ronda, así que, aunque fueran
falsos, el operador no pudo elegir la semilla; la semilla sigue siendo
al menos tan impredecible como drand. Además (D24), cada compromiso se
publica en Rekor, el registro de transparencia público de Sigstore,
firmado con la clave del proyecto y antes de la ronda de drand: un
intento descartado en secreto tras ver drand queda a la vista, porque
el auditor exige que toda entrada de esa clave esté en el registro de
intentos. Salvedades: hay que confiar en las TSA (por eso son dos), y
la búsqueda por clave de Rekor no garantiza criptográficamente que
devuelva todo. Primer lote real con este protocolo (2026-11-28): 30/30
semillas validadas en `ibm_marrakesh`, publicadas en el Rekor de
producción; ver D23 y D24 en `docs/DECISIONS.md`.

## Arquitectura

El sistema tiene tres bloques encadenados.

### Bloque 1 — Generación y verificación de aleatoriedad cuántica

1. **Elección del circuito.** La semilla que decide qué circuito
   aleatorio se construye se toma del hash del último bloque minado de
   Bitcoin, como compromiso público frente a que el equipo elija a
   posteriori, entre varias ejecuciones ya hechas, la que dé un
   resultado favorable; un tercero puede reconstruir y comprobar qué
   circuito correspondía a partir de ese mismo hash público. No es una
   fuente de aleatoriedad incorruptible frente a cualquier adversario:
   quien mina el bloque tiene cierto margen sobre su contenido (nonce,
   marca de tiempo, selección de transacciones), así que no elimina la
   posibilidad de manipulación por parte de un actor con capacidad de
   minado, solo por parte del propio equipo del proyecto.
2. **Random Circuit Sampling.** Se construye un circuito con capas de
   rotaciones de un qubit de ángulo continuo aleatorio y capas de
   entrelazamiento en patrón de ajedrez. Se usan ángulos continuos porque
   un circuito formado solo por puertas Clifford es simulable
   clásicamente de forma eficiente, lo que invalidaría el experimento.
3. **Ejecución.** El circuito se ejecuta en un simulador cuántico o en
   hardware superconductor de IBM; el backend es intercambiable.
4. **Verificación con XEB.** Se compara la distribución de resultados
   observada con la distribución ideal calculada clásicamente. Un valor
   cercano a 1 indica un muestreo consistente con el comportamiento
   cuántico esperado. Solo se aceptan resultados con XEB dentro del
   rango **[0.5, 1.5]**. El límite inferior descarta ruido sin
   correlación real con el circuito ideal; el superior descarta
   circuitos insuficientemente "mezclados" (ver la tabla de convergencia
   más abajo). Ninguno de los dos extremos está validado contra una
   derivación estadística rigurosa ni contra literatura de umbrales XEB
   en producción — son valores razonables dado lo observado
   empíricamente, no una cota calculada. Tampoco se acepta o rechaza
   hoy sobre una cota de confianza del XEB (análoga al intervalo de
   Clopper-Pearson que sí se usa en el Bloque 3, más abajo) — sobre el
   valor puntual observado con un número finito de shots, así que un
   resultado justo por debajo del umbral y otro justo por encima pueden
   no ser distinguibles con la incertidumbre real de la medición.

Se usa XEB en lugar del protocolo completo de Certified Randomness
(Quantinuum/JPMorganChase, Nature 2025) porque este último requiere
verificación con supercomputadores. XEB proporciona evidencia de la
fidelidad del muestreo respecto al circuito ideal, no una prueba de que
los bits resultantes sean criptográficamente aleatorios ni una
certificación criptográfica completa. El tamaño del circuito (del orden
de 12–25 qubits) está limitado por la necesidad de simular clásicamente
la distribución ideal.

En simulación ideal, el XEB converge a 1 al aumentar la profundidad del
circuito (3.84 con 8 capas, 1.12 con 20, 0.99 con 30, para 14 qubits).
Cuando tanto la ejecución como el cálculo de la distribución ideal se
hacen en el mismo simulador sin ruido, esta comparación es en gran parte
una verificación de la consistencia interna del propio proceso de
muestreo, no evidencia sobre el comportamiento de hardware físico; esa
evidencia solo se obtiene comparando una ejecución en hardware real con
la distribución ideal calculada clásicamente. Esa comparación se ha
hecho — ver "Validación en hardware real" más abajo.

### Bloque 2 — Expansión y gestión de semillas

Un experimento cuántico produce pocos bits verificados, mientras que
randomized smoothing necesita millones de valores aleatorios. Por ello:

1. **Extracción.** Los resultados aceptados se condensan con SHA-512 en
   una semilla de 512 bits. Esto acondiciona las muestras (una función
   de condensación en el sentido de NIST SP 800-90B) antes de usarlas
   como entrada del generador determinista; no crea entropía que no
   estuviera ya presente en los datos de entrada: si las muestras
   observadas tuvieran poca entropía real, la salida de 512 bits no
   tendría más entropía efectiva que esa, aunque su longitud en bits sea
   fija.
2. **Expansión.** La semilla alimenta un HMAC_DRBG (NIST SP 800-90A),
   que genera todo el volumen de bits necesario de forma determinista.
3. **Reserva de semillas.** Las semillas se almacenan cifradas y cada una
   se consume una sola vez. Quien obtuviera una semilla antes de su uso
   podría predecir todo el ruido derivado de ella.
4. **Resiembra.** El generador se vuelve a sembrar con una semilla nueva
   de la reserva tras generar un volumen de datos determinado.

Es el mismo esquema que usan los módulos de seguridad hardware: una
fuente de entropía lenta que alimenta un generador rápido.

**Validación estadística.** Se ejecutó la batería oficial NIST SP 800-22
sobre 100 secuencias de un millón de bits generadas a partir de una
semilla obtenida con un circuito de 12 qubits y profundidad 20 en
simulador (XEB 1.047). Los 15 tests quedaron dentro del rango de
aceptación. Superar estos tests indica que no se detectaron patrones
estadísticos, no que la secuencia sea perfectamente aleatoria.

### Bloque 3 — Aplicación a un modelo de reconocimiento facial

**Modelo.** Un extractor de características facial preentrenado
(FaceNet, entrenado en VGGFace2) con una capa de clasificación entrenada
sobre un conjunto de 40 identidades con 10 fotos cada una (AT&T/ORL
Faces, recogido con consentimiento para investigación). Alcanza un 100%
de precisión en test.

**Ataque.** Ataque PGD dirigido: se modifica la imagen de una persona,
con una perturbación limitada por píxel, para que el modelo la
identifique como otra identidad elegida. Con perturbaciones de 0.02–0.05
(en escala de píxel 0–1) el ataque tiene éxito en todos los casos
probados, con confianzas superiores al 94%. La versión usada en la
demostración optimiza la perturbación contra el clasificador base (sin
ruido); no está adaptada al clasificador suavizado que constituye la
defensa.

**Ataque adaptativo (EOT-PGD).** Existe además una segunda variante que
sí tiene en cuenta la defensa: en cada paso de optimización promedia el
gradiente sobre varias copias con ruido gaussiano de la misma desviación
típica que usará la defensa (Expectation over Transformation, Athalye et
al. 2018 — el mismo mecanismo que SmoothAdv, Salman et al. 2019). El
atacante no necesita conocer los bits del generador de ruido del
defensor, solo la distribución (σ), que es pública por diseño. Sobre el
mismo par de identidades usado en el resto de esta descripción, este
ataque necesita una perturbación algo mayor (distancia L2 15% superior)
y bastante más cómputo (6 veces más lento), pero derrota la defensa de
forma mucho más clara que la variante no adaptativa: el voto empírico se
concentra en la identidad falsa (67% de los votos, frente a una
votación repartida sin mayoría clara en el caso no adaptativo), y la
certificación formal deja de abstenerse — certifica, correctamente, que
la identidad falsa es estable bajo ruido en un radio pequeño (0.010,
muy por debajo de la distancia real del ataque). No es que el
certificado esté equivocado: certifica estabilidad de la predicción
bajo ruido en ese punto concreto, y esa predicción estable es la
incorrecta.

**Defensa.** Randomized smoothing con ruido gaussiano obtenido del
generador del Bloque 2. Se aplica de dos formas:

- **Voto mayoritario**: sobre la imagen atacada, recupera la identidad
  correcta. En este modelo el nivel de ruido útil es muy estrecho
  (desviación típica en torno a 0.04–0.05): por debajo el ataque sigue
  funcionando y por encima el modelo falla incluso con imágenes limpias.
- **Certificación formal** (procedimiento de Cohen et al., 2019): a
  partir de muestras de la imagen con ruido, calcula un radio de
  robustez con una cota estadística inferior sobre la probabilidad de
  la clase mayoritaria (intervalo de Clopper-Pearson) a un nivel de
  confianza del 99.9%. Esa cifra describe la confianza del
  procedimiento estadístico sobre el propio radio calculado, no la
  probabilidad de que una imagen concreta sea robusta ni de que la
  clase certificada sea la identidad correcta. Con el modelo base el
  radio es aproximadamente 0.09 (norma L2).

**Entrenamiento robusto.** Se reentrenó el modelo completo con ruido y
aumentación de datos para ampliar el radio certificado. El mejor
resultado fue un radio de 0.57 con un 86.7% de precisión. La
perturbación real del ataque equivale a una distancia L2 de
aproximadamente 1.0, por lo que el radio obtenido no la cubre. La
limitación se atribuye al tamaño del conjunto de entrenamiento (224
fotos); en la literatura se alcanzan radios mayores con conjuntos de
decenas de miles de imágenes. Este modelo robusto no forma parte de la
demostración principal por su menor precisión en imágenes limpias.

El radio certificado se mide en norma L2 y el ataque está limitado en
norma L∞; no son directamente comparables sin conversión. Además, la
certificación garantiza que la predicción es estable frente al ruido,
no que sea la identidad correcta. La interfaz calcula en el momento la
distancia L2 real del ataque concreto y la compara en vivo contra el
radio certificado, mostrando explícitamente si ese ataque queda cubierto
por la garantía formal o si la defensa solo lo recupera de forma
empírica sin garantía — la distinción entre "funciona en la demo" y "está
matemáticamente garantizado" es una comparación visible, no un matiz
que quede solo en la documentación.

### Extensión no implementada: privacidad diferencial en el entrenamiento

El mismo generador podría suministrar el ruido de DP-SGD (entrenamiento
con privacidad diferencial), que impide reconstruir o inferir datos
individuales del conjunto de entrenamiento a partir del modelo. Se
incluye como diseño, sin implementación.

## Alcance real de la contribución

Esta sección declara, con la mayor precisión posible, qué tamaño tiene
realmente el aporte del proyecto — a nivel conceptual y en cada vector de
ataque que toca — para no dejar que el pipeline técnico complejo se lea
como una garantía de seguridad más fuerte de lo que es.

**A nivel conceptual.** Lo que existe es un pipeline funcional que
sustituye la semilla de un generador de ruido clásico por una semilla
cuya procedencia puede auditarse mediante un experimento cuántico y su
verificación XEB. Eso es todo lo que se ha demostrado. No se ha
demostrado, ni se sostiene en ningún punto de este documento, que esto
mejore ninguna garantía matemática — ni el radio certificado de
randomized smoothing, ni (si llegara a implementarse) el ε de privacidad
diferencial de DP-SGD — frente a las que ya ofrece un generador clásico
criptográficamente seguro. Esas garantías dependen de la distribución
del ruido, no de su procedencia física. Lo único que se gana es una
propiedad de auditoría externa sobre el origen de la semilla, y esa
propiedad en sí misma no se ha comparado cuantitativamente frente a
alternativas no cuánticas que podrían ofrecer una auditabilidad similar
(por ejemplo, un randomness beacon público clásico o un esquema de
compromiso criptográfico). Prueba de esfuerzo resumida: si se sustituyera
el generador de semillas cuántico por un generador criptográfico
convencional del sistema operativo, ninguna garantía matemática de este
proyecto cambiaría; lo único que se perdería es la posibilidad de que un
tercero audite la procedencia de esa semilla concreta. Esta prueba de
esfuerzo se comprobó también de forma empírica, no solo como argumento
teórico — ver "Validación en hardware real" más abajo para el detalle
numérico de esa comparación.

**Límite más importante: a esta escala de circuito, la auditabilidad es
falsificable.** El cálculo del XEB exige computar clásicamente la
distribución ideal del circuito (Bloque 1) — es la misma capacidad de
cómputo que necesitaría un operador que quisiera falsificar el
resultado. Con 8-12 qubits, calcular esa distribución ideal y generar
muestras a partir de ella toma milisegundos en un ordenador normal. Un
operador — el adversario que este proyecto dice cubrir — podría producir
counts falsos con un XEB cercano a 1 (probablemente mejor que el de una
ejecución real, que arrastra ruido de hardware) sin haber ejecutado nada
en un ordenador cuántico. Un auditor externo que solo vea el XEB score y
los counts no tiene forma de distinguir esas muestras falsas de las de
una ejecución real. Esto no es un defecto de implementación: es
precisamente la razón por la que el protocolo completo de Certified
Randomness (que este proyecto no implementa, ver más arriba) exige un
reto con ventana temporal — la respuesta debe volver más rápido de lo
que cualquier simulación clásica podría producirla, para excluir este
ataque por construcción. Sin esa restricción temporal, a esta escala de
circuito, la raíz de confianza real no es "esto es físicamente
cuántico" — es, en el mejor de los casos, que un trabajo con un
identificador concreto se ejecutó en un momento concreto contra un
backend concreto, verificable contra la cuenta de IBM Quantum Platform
que lo envió, sumado al compromiso público del circuito vía Bitcoin.
Ni siquiera eso es una verificación abierta a cualquiera por defecto:
los trabajos de IBM Quantum Platform están ligados a la cuenta que los
envía, y un auditor externo no puede consultar un `job_id` publicado sin
que el equipo le conceda acceso o sin que IBM lo confirme bajo petición
expresa (ver la tabla comparativa más arriba para el detalle). Con esa
salvedad, es una raíz de confianza razonable y defendible, pero
bastante más estrecha que la que este documento ha venido dando por
sentada hasta este punto, y hay que declararla así. Hasta que se
corrigió (ver
"Validación en hardware real" más abajo), ese identificador de trabajo y
su marca de tiempo ni siquiera se capturaban: el código los descartaba
en cuanto extraía los resultados. Ya se capturan en toda ejecución
posterior a esa corrección — no en el primer lote de diez semillas,
generado antes de ella y ya borrado de la reserva actual sin haberse
consumido (ver "Reserva de semillas validadas por XEB" más abajo para
el detalle completo de por qué se borró).

Hay un segundo hueco relacionado: el hash de Bitcoin fija qué circuito
se ejecuta, pero no qué *ejecución* de ese circuito se usa — nada impide
correrlo varias veces y quedarse con la que dé mejor XEB. La primera
versión del proceso que genera la reserva de semillas de este proyecto
hacía exactamente eso: reintentaba automáticamente si un intento no
validaba, hasta conseguir un número objetivo — un patrón que, sin las
medidas de esta sección, es indistinguible de la selección retrospectiva
favorable que el compromiso de Bitcoin pretendía evitar en primer lugar.
En la práctica, las diez semillas de esa primera versión validaron a la
primera, sin necesitar ningún reintento — pero el propio diseño del
proceso permitía ese patrón, se hubiera ejercido o no. Se corrigió
(número de intentos fijo, decidido antes de empezar, con registro
permanente de cada intento, valide o no) — ver "Validación en hardware
real" más abajo para la corrida real que confirma el comportamiento
nuevo bajo un caso real de rechazo.

**Vector de ataque cubierto — reconocimiento facial / inferencia
(Bloque 3).** Lo defendido, de forma empírica y con un certificado
formal parcial, es un tipo concreto y estrecho de ataque: una
perturbación acotada en norma L∞ sobre una imagen de entrada, optimizada
contra el clasificador sin ruido, no contra el clasificador suavizado
que constituye la propia defensa (ver "Ataque" más arriba). El
certificado formal obtenido — radio ≈0.09 en el modelo base, ≈0.57 en el
modelo reentrenado con ruido — es, en ambos casos, menor que la
distancia L2 real del ataque que la demostración muestra (≈1.0): el
certificado no cubre el ataque de la propia demostración, solo lo hace
el voto mayoritario empírico, que no tiene garantía formal. Ese voto
tampoco acierta siempre: con los parámetros de la demostración recupera
la identidad correcta entre la mitad y tres cuartas partes de las veces
(4 de 9 parejas elegidas por regla en `demo_examples/`, 70-75% en 20
parejas aleatorias en `hardware_comparison/`). Un ataque
adaptativo diseñado específicamente contra la defensa (EOT-PGD, ver
"Ataque adaptativo" más arriba) sí se probó, sobre un único par de
identidades: derrota la defensa de forma más clara que el ataque no
adaptativo, a costa de más perturbación y bastante más cómputo. Es un
solo caso, no una caracterización general de cuánto aguanta la defensa
frente a un atacante adaptativo — pero confirma, con un ejemplo
concreto, que la versión no adaptativa de la demostración muestra un
escenario más favorable a la defensa del que se sostendría frente a un
atacante que conociera el mecanismo. Tampoco se defiende frente a
ataques de suplantación física
(fotografías, máscaras, cabezas impresas en 3D): es una amenaza
completamente distinta, sin relación con randomized smoothing. Por
último, el propio modelo evaluado es un banco de pruebas de laboratorio
(40 identidades, 400 imágenes en total, un extractor preentrenado con
una sola capa lineal de clasificación encima) — estos resultados no son
evidencia de que la técnica escale, con las mismas cifras, a un sistema
biométrico en producción con órdenes de magnitud más identidades y datos.

**Vector de ataque no cubierto — entrenamiento / privacidad (DP-SGD).**
Aquí el aporte real es nulo, no parcial: no hay ninguna defensa
implementada ni demostrada sobre el entrenamiento del modelo. La mención
a DP-SGD en este documento es puramente de diseño — no se ha entrenado
ningún modelo con privacidad diferencial, no se ha medido ningún ε, y no
se ha ejecutado ni evaluado ningún ataque de reconstrucción o de
inferencia de pertenencia (membership inference) contra el modelo de
reconocimiento facial de este proyecto. El modelo tal como existe hoy no
tiene ninguna protección de privacidad sobre sus datos de entrenamiento;
cualquier afirmación en sentido contrario no estaría respaldada por
ningún resultado de este proyecto.

**A quién protege la parte cuántica, a esta escala.** La combinación
con drand se justificó (D19) porque ambas fuentes descansan en
supuestos independientes: drand, en la dificultad del logaritmo
discreto (que Shor rompería); la medición cuántica, en la dificultad de
simular el circuito. Pero a 8-12 qubits el circuito se simula en
milisegundos, así que ese segundo supuesto no se sostiene frente a
quien ejecuta el sistema. Hay que separar dos adversarios:
- **Un atacante externo**, que no controla el pipeline: la medición
  cuántica sí es aleatoriedad genuina e independiente de drand. Aquí la
  combinación aporta lo que D19 dice.
- **El operador, o un insider con control del pipeline**: puede fabricar
  los counts. Con D23 y D24 no puede elegir la semilla, pero la garantía
  que queda es la de drand; la parte cuántica no añade nada frente a él.

Las dos salidas reales frente al operador quedan fuera de este proyecto:
escalar el circuito hasta que no se pueda simular dentro de una ventana
de tiempo (el protocolo completo de Certified Randomness, D4), o separar
funciones, de modo que el job cuántico lo lance una parte distinta de la
que opera el modelo y esta solo reciba la semilla.

**Medido, no supuesto** (`spoofing_cost/`, 2026-11-28): con el circuito
actual (cadena 1D, 8 qubits) falsificar cuesta 0,01 s en un portátil,
unas 2000 veces menos que la ventana de un job honesto en IBM (23,5 s de
mediana). Escalar la cadena 1D no lo arregla: con *matrix product states*
el coste crece de forma polinómica con los qubits. En una rejilla 2D sí
crece de forma exponencial, pero Heron (heavy-hex) necesita SWAP y el XEB
cae a ~0,025 con 25 qubits: no hay tamaño útil. Con conectividad nativa
en rejilla y las mismas tasas de error, 49-64 qubits a profundidad 16
darían un XEB de 0,13-0,06, en un tamaño comparable al de
Quantinuum/JPMorganChase. Es una estimación con un portátil como
adversario y solo métodos exactos de falsificación; las salvedades
completas están en `spoofing_cost/README.md`.

**El ataque de la demostración no son las gafas.** El ataque que se
muestra (PGD) es una perturbación digital pequeña repartida por toda la
foto: el mismo mecanismo que las gafas adversarias de Sharif et al.,
pero no un accesorio físico. Las gafas, y las pegatinas de la señal de
STOP, son perturbaciones grandes y concentradas; no se ha probado que
randomized smoothing, con el ruido de esta demostración, las neutralice,
y no se afirma.

**Otros mecanismos estocásticos de ML ("derivados").** La idea de que la
misma infraestructura de semillas validadas por XEB podría alimentar otros
mecanismos de aprendizaje automático que dependan de ruido aleatorio
(además de randomized smoothing) es una extrapolación arquitectónica
razonable, pero no se ha aplicado, implementado ni evaluado sobre ningún
mecanismo distinto del descrito en el Bloque 3. No debe presentarse como
algo demostrado.

## Literatura relacionada

Cada pieza del pipeline se apoya en un método ya publicado; no hay ningún
componente inventado desde cero.

**Muestreo aleatorio y su verificación (Bloque 1).** Arute et al.,
"Quantum supremacy using a programmable superconducting processor",
Nature 574 (2019) — el experimento original de random circuit sampling y
XEB sobre hardware superconductor (Google Sycamore), la misma familia de
arquitectura que el hardware de IBM usado aquí. Sobre los límites de XEB
como métrica: Aaronson & Gunn, "On the Classical Hardness of Spoofing
Linear Cross-Entropy Benchmarking" (arXiv:1910.12085), sobre el
fundamento teórico de su dificultad de falsificación y sus condiciones;
y demostraciones posteriores de falsificación clásica bajo condiciones
específicas (por ejemplo, arXiv:2405.00789) — motivo adicional, además
del razonamiento ya expuesto en el Bloque 1, por el que este proyecto no
presenta un XEB alto como prueba definitiva de origen cuántico, solo
como evidencia de fidelidad.

**Aleatoriedad certificada por medios cuánticos, ya desplegada.** CURBy
(NIST y CU Boulder, Nature, junio de 2025): faro público de aleatoriedad
certificada mediante un test de Bell sin lagunas con fotones
entrelazados, independiente del dispositivo, con trazabilidad mediante el
protocolo Twine de NIST y combinación con drand para la extracción, el
mismo patrón de combinar fuentes independientes que usa este proyecto
(D19). Es aleatoriedad pública: sirve para auditar, no como ruido secreto
de una defensa. Junto con el protocolo de RCS de abajo (aleatoriedad
privada certificada a distancia), muestra que certificar aleatoriedad sin
confiar en el dispositivo ni en quien lo opera solo es posible por medios
cuánticos, y ya se ha hecho. Ver "Dónde reside el valor" en
`docs/SYSTEM_OVERVIEW.md`.

**Certified randomness (el protocolo que XEB sustituye en este
proyecto, ver D4 en `docs/DECISIONS.md`).** "Certified randomness using a
trapped-ion quantum processor", Nature (2025) — Quantinuum/JPMorganChase,
realización experimental con verificación clásica en supercomputadores,
del orden de 71.000 bits de entropía certificada. Amer et al.,
"Applications of Certified Randomness", Nature Reviews Physics (2025,
arXiv:2503.19759), del mismo grupo: identifica criptografía, privacidad
diferencial y equidad en blockchain como áreas candidatas a beneficiarse
de la certified randomness, y señala explícitamente que no todas las
aplicaciones se benefician — algoritmos como Monte Carlo solo necesitan
que el ruido sea uniforme, no impredecible para un adversario. Es la
misma distinción que este documento aplica a randomized smoothing en
"Alcance real de la contribución": una validación, desde la literatura
original de certified randomness y no solo desde una revisión externa,
de que la impredecibilidad no siempre es la propiedad relevante.

**Randomized smoothing (Bloque 3).** Cohen, Rosenfeld & Kolter,
"Certified Adversarial Robustness via Randomized Smoothing", ICML (2019,
arXiv:1902.02918) — el procedimiento CERTIFY implementado aquí. Trabajo
posterior (Salman et al., SmoothAdv; Zhai et al., MACER) muestra que la
técnica alcanza radios certificados mayores con conjuntos de
entrenamiento muchos órdenes de magnitud más grandes que el usado en
este proyecto (miles a millones de imágenes, frente a 224 aquí).

**Ataques adversarios**, ya introducidos en la sección "Problema que
aborda": Goodfellow, Shlens & Szegedy (2014); Eykholt et al. (2018);
Sharif et al. (2016).

**Generadores deterministas de bits (Bloque 2).** NIST SP 800-90A Rev. 1
(HMAC_DRBG, el mecanismo implementado); NIST SP 800-90B (funciones de
condensación de entropía, el fundamento de por qué SHA-512 condensa sin
crear entropía nueva); NIST SP 800-22 Rev. 1a (la batería estadística
usada en la validación documentada).

**¿Es un campo que ya se explora en conjunto?** Búsqueda dirigida (no
una revisión sistemática exhaustiva) en septiembre de 2026: existen
publicaciones que combinan computación cuántica y randomized smoothing,
pero en un sentido distinto al de este proyecto — o bien usan computación
cuántica para acelerar el cálculo de la certificación sobre datos
discretos vía estimación de amplitud cuántica (arXiv:2408.00895), o bien
aplican randomized smoothing para proteger clasificadores que son ellos
mismos cuánticos (arXiv:2211.00887, y trabajo publicado sobre robustez
adversaria en quantum machine learning). No se encontró ninguna
publicación que use una semilla de entropía validada mediante RCS+XEB
como fuente del ruido de randomized smoothing clásico (Cohen et al., sin
modificar) sobre un clasificador clásico — la arquitectura de este
proyecto. La propia revisión de aplicaciones de certified randomness
citada arriba (Amer et al., 2025) tampoco menciona randomized smoothing
ni robustez adversaria entre las áreas de aplicación que identifica; sí
menciona privacidad diferencial, lo que respalda la extensión de diseño
(no implementada) hacia DP-SGD, pero no la parte de robustez adversaria
que sí está implementada en este proyecto. Esto no demuestra que nadie lo
haya hecho — es el resultado de una búsqueda puntual, no una revisión
sistemática — pero es, según lo verificado hasta ahora, la pieza menos
transitada de las que componen este proyecto.

Hay además una diferencia de madurez tecnológica entre esa literatura y
el componente cuántico real de este proyecto que conviene no perder de
vista. La combinación "quantum + randomized smoothing" encontrada se
apoya en construcciones que hoy son mayormente teóricas o solo
simuladas: la aceleración vía estimación de amplitud cuántica requiere,
por la naturaleza del método, circuitos coherentes más profundos de los
que el hardware NISQ actual sostiene bien para materializar la ventaja
cuadrática reclamada a escala útil, y no se encontró confirmación de que
se haya ejecutado en hardware real, solo la construcción algorítmica; el
trabajo sobre clasificadores cuánticos robustos reporta resultados
simulados con un modelo de ruido calibrado sobre un dispositivo real de
IBM de 7 qubits, no necesariamente ejecución directa sobre él. No es un
caso aislado — hay debate activo en la comunidad en 2026 sobre cuánta
ventaja práctica ofrece hoy el aprendizaje automático cuántico en la era
NISQ frente a una futura era de computación tolerante a fallos (ver, por
ejemplo, el título del propio arXiv:2607.07530, "The NISQ Trap: Eight
Years of Demonstrations the Hardware Was Built to Lose").

El componente cuántico real de este proyecto pertenece a una categoría
distinta y más madura: el patrón de certified randomness que este
proyecto adapta vía RCS+XEB no depende de tolerancia a fallos ni de un
computador cuántico universal — es, junto
con el propio experimento del que deriva (Arute et al., 2019), una de
las pocas aplicaciones cuánticas con demostraciones reales sobre
hardware actual no tolerante a fallos, tanto en arquitectura
superconductora (Google Sycamore, 2019) como en iones atrapados
(protocolo completo de certified randomness de Quantinuum, 2025). Es
precisamente el motivo por el que se eligió XEB, viable hoy, en vez del
protocolo completo, y un backend intercambiable entre simulador y
hardware real desde el primer commit: el objetivo explícito era no
depender de una generación de hardware que todavía no existe. Dicho de
otro modo: la parte de la literatura que más de cerca toca "quantum + ML
de seguridad" tiende a ser teórica o simulada; la parte de la que
realmente depende este proyecto (el patrón de certified randomness) ya es aplicable
con el hardware disponible hoy, y este proyecto ya se ha ejecutado
contra ese hardware real, no solo en simulador (ver "Validación en
hardware real" más abajo) — no hacía falta esperar a una generación de
hardware futura.

## Validación en hardware real

Además de la validación en simulador descrita arriba, se ejecutó el
pipeline completo contra hardware cuántico real de IBM: un procesador
superconductor de 156 qubits (generación Heron), a través de una cuenta
de acceso gratuito con un presupuesto acotado de tiempo de ejecución.

**Dos ejecuciones, dos puntos de la relación entre tamaño de circuito y
ruido real.** El rango de XEB aceptado para validar una semilla es
`[0.5, 1.5]` (ver Bloque 1 más arriba). Con parámetros conservadores (8
qubits, profundidad 16), el XEB observado en hardware real fue 0.928 —
dentro de ese rango y cercano al comportamiento ideal. Con un circuito
mayor (12 qubits, profundidad 20), el XEB cayó a 0.574 — todavía dentro
del rango, pero notablemente más cerca del límite inferior (0.5). La caída es evidencia directa, no solo
teórica, de que el error acumulado de un dispositivo real (decoherencia,
error de puerta, error de lectura) crece con el tamaño del circuito; es
el motivo por el que aumentar el número de qubits y la profundidad no es
una mejora automática en hardware real, al contrario de lo que ocurre
con el XEB calculado sobre un circuito ideal sin ruido, donde más
profundidad ayuda a que el valor converja a 1. En ambas ejecuciones se
generó el mismo circuito estructural (misma semilla pública del
circuito) para ejecutarlo también, sin cambio alguno salvo el backend,
en un simulador ideal — permitiendo comparar el resultado de hardware
real frente a simulador sobre un circuito idéntico.

**Comparación estadística del origen del ruido sobre el resto del
pipeline.** Las semillas validadas por XEB de ambas ramas (hardware real y
simulador, en las dos ejecuciones) se usaron para generar el ruido de
randomized smoothing sobre una muestra de 20 pares de ataque distintos
(identidad de origen, foto e identidad objetivo elegidos al azar). El
voto mayoritario de la defensa coincidió entre la semilla de hardware
real y la de simulador en los 20 casos, dentro de cada ejecución — la
única discrepancia observada en todo el experimento fue entre las dos
ejecuciones (tamaños de circuito distintos) en un único par, no entre
origen cuántico y origen de simulador. Es una confirmación empírica,
sobre una muestra y no solo como argumento teórico, de lo ya declarado
en "Alcance real de la contribución": el origen de la semilla no cambia
el comportamiento de la defensa. La misma muestra produjo además el
primer caso, dentro de este proyecto, en el que la certificación formal
de Cohen et al. no abstiene: un radio certificado pequeño (entre 0.011 y
0.016 en norma L2, sin cubrir la perturbación del ataque correspondiente)
obtenido de forma consistente en las cuatro semillas comparadas para ese
par concreto.

**Identificador de trabajo, marca de tiempo y política de intentos
fijos.** Un primer lote de diez semillas se generó con parámetros
conservadores (8 qubits, profundidad 16) — las diez validaron sin
rechazos, con XEB entre 0.79 y 0.89 — pero sin identificador de trabajo
ni marca de tiempo, y con una política que reintentaba hasta conseguir
un número objetivo de semillas. Una revisión externa señaló que, sin
identificador ni marca de tiempo, el XEB a esta escala de circuito es
falsificable (ver "Límite más importante" arriba), y que esa política de
reintentos es indistinguible de la selección retrospectiva favorable
que el compromiso de Bitcoin pretendía evitar. El proceso de generación
de semillas se amplió para registrar el identificador de trabajo de IBM
y el momento exacto del envío en cada ejecución, y para hacer un número
de intentos fijo y comprometido de antemano — nunca reintentar hasta
conseguir un número de semillas favorable, y dejar registrado
permanentemente cada intento, válido o no. Una corrida de cinco intentos
así diseñada, con los mismos parámetros conservadores, contra un segundo
backend (156 qubits, misma familia que el usado antes), dio 0 de 5
validaciones — el mismo circuito exacto, repetido cinco veces, dio un
XEB entre 0.36 y 0.46 las cinco veces, por debajo del límite inferior
del rango aceptado (0.5). No es mala suerte puntual: es evidencia de que
ese backend concreto tiene, en ese momento, peor fidelidad para este
tamaño de circuito que el usado en la ejecución anterior — un backend
de IBM no es intercambiable por otro sin más, incluso dentro de la
misma generación de hardware. Los cinco intentos, con su rechazo y su
motivo, quedan registrados de forma permanente, no solo los que hubieran
validado.

La misma corrida midió la latencia entre fijar la semilla pública del
circuito y enviar el trabajo a IBM: entre 3.0 y 5.5 segundos. Es
indicio de que no hubo una ventana cómoda para, tras ver el circuito,
simularlo clásicamente y fabricar una respuesta antes de
"comprometerse" — pero no es una prueba criptográfica de ello: a esta
escala de circuito, simular la distribución ideal toma milisegundos, así
que una latencia de varios segundos, dominada por red y transpilación,
no descarta que alguien con este mismo código pudiera haberlo hecho en
ese margen. Cierra parcialmente el límite descrito arriba, no del todo.

**Reserva de semillas validadas por XEB.** Con el proceso ya corregido,
y con la combinación con drand + Bitcoin ya implementada (ver "La tesis
que sí se sostiene" en "Planteamiento" más arriba), el primer lote de
diez semillas —generado antes de esas correcciones— se borró de la
reserva cifrada de consumo único ya descrita en el Bloque 2 (no
consumido, eliminado explícitamente). La regeneración pasó por varios
intentos antes de quedar en un estado operativo: un lote combinado con
drand (7 de 8 validaron, XEB 0.50-0.72) resultó tener el propio fallo de
orden de revelado descrito más arriba (en "La tesis que sí se sostiene"),
así que también se borró; un lote con el orden ya corregido, contra el
backend con más cola en ese momento, dio 0 de 8 (XEB 0.18-0.22 las ocho
veces); un lote dirigido a mano contra `ibm_marrakesh` dado su historial
mejor ese día dio 3 de 4 validaciones (XEB 0.62-0.69) — pero esa
selección manual, hecha después de ver el historial del propio día, es
justo el tipo de decisión post-hoc que una regla fijada de antemano
debería evitar (D22 en `docs/DECISIONS.md`). Se sustituyó por una regla
aplicada por código: transpilar el circuito contra cada backend
candidato y elegir el que tenga menor error medio en los acopladores
físicos concretos que el transpilador asignaría a ESE circuito — no el
promedio de todo el chip, que resultó ser un mal predictor (`ibm_kingston`
tenía menor error medio de chip que `ibm_marrakesh` pese a haber fallado
13/13 veces). Con esa regla ya en el código, se lanzaron dos lotes más
de 20 intentos fijos cada uno, de forma consecutiva: la regla eligió
`ibm_marrakesh` las 40 veces (mismo snapshot de calibración, sin
cambios en esa ventana de ~22 minutos), pero el rendimiento real fue
mucho peor que en cualquier corrida anterior de `ibm_marrakesh` en
solitario — primer lote, 1/20 (XEB 0.15-0.27, un único 0.57); segundo
lote, 3/20 (XEB 0.16-0.32, tres éxitos entre 0.61 y 0.69). Total
combinado: **4/40 (10%)**. La reserva final tiene 4 semillas nuevas de
hardware real, usables para la demostración. Existe para poder usarse
sin depender de una llamada de red a la plataforma cuántica ni del
tiempo de cola en el momento de presentar, pero todavía no está
conectada al flujo de la demostración interactiva descrita más abajo.

Varios datos adicionales de este proceso, ninguno buscado. Primero: el
mismo `ibm_marrakesh` que había dado XEB 0.79-0.89 por la mañana dio
0.50-0.72 por la tarde, 0.62-0.69 más tarde esa misma tarde, y volvió a
caer a 0.15-0.32 (con éxitos puntuales) poco después — la calibración de
un dispositivo real cambia de una hora a otra, incluso dentro de la
misma tarde, no solo entre backends distintos. Segundo: `ibm_kingston`,
elegido automáticamente por tener la cola más corta en dos momentos
distintos del día, falló las **13 de 13** veces que se intentó contra
él (XEB 0.18-0.46 en total) — elegir backend solo por cola más corta,
sin mirar su fidelidad reciente, no es necesariamente la mejor
política. Tercero, y el hallazgo más importante de esta última tanda:
ni siquiera una regla objetiva y fijada de antemano basada en la
calibración del layout físico específico del circuito garantiza buen
rendimiento, porque el snapshot de calibración que publica IBM no se
actualiza de forma continua — puede quedar desfasado frente al estado
real del dispositivo durante varios minutos seguidos. Esto se
verificó, no se dio por sentado: se descartaron primero dos
explicaciones alternativas señaladas en revisión externa — que el
layout evaluado para elegir backend no fuera el realmente ejecutado
(transpilador estocástico sin seed fijo), y que los propios cambios de
código hubieran introducido una regresión. Ninguna de las dos se
sostuvo al comprobarlas: el layout es determinista para esta familia
de circuitos (conectividad fija en cadena lineal), y simular estos
mismos circuitos con el modelo de ruido vigente de `ibm_marrakesh` da
XEB 0.68-0.94, no ~0.2 — la propia calibración predice buen
rendimiento, así que el código no está corrompiendo nada; el hardware
real, en ese momento, rindió peor de lo que su calibración indicaba
(detalle completo en D22, `docs/DECISIONS.md`). La regla sigue siendo mejor
que las alternativas descartadas (cola más corta, promedio de todo el
chip, selección manual post-hoc), pero no es una garantía; es la mejor
política verificable disponible, no una predicción fiable del
rendimiento en el momento exacto de ejecutar.

El tiempo de ejecución real total consumido por todo lo anterior —
medido con precisión, no estimado por el reloj de pared (ver la nota
siguiente sobre por qué esa distinción importa)— es de **195.0
segundos** verificados contra la API de facturación de IBM
(`qpu_charge_time_seconds`) sobre los 65 trabajos que ya tenían
`job_id` registrado, más una estimación de otros ~36s (mismo orden de
magnitud por trabajo, ~3s) para los 12 trabajos anteriores a esa
captura (los dos de `hardware_comparison/` y el primer lote de diez
semillas) — en total, del orden de **230s de los 600s** disponibles en
la cuenta gratuita (~38%), muy por debajo de cualquier cifra que se
citara antes en este documento con el método de medición equivocado.

**Por qué las cifras de cuota citadas antes en el desarrollo de esta
sección estaban mal, y cómo se corrigió**: el propio script de este
proyecto medía el tiempo transcurrido entre enviar un trabajo y recibir
su resultado (`time.perf_counter()` alrededor de la llamada
bloqueante), que incluye el tiempo de cola — IBM no cobra ni descuenta
del presupuesto de 10 minutos el tiempo de cola, solo el tiempo de
ejecución real en el procesador (`qpu_charge_time_seconds`, consultable
por `job_id` a través de `job.metrics()`). Un trabajo concreto de esta
misma corrida, medido por el script en 2074.6 segundos de "tiempo
transcurrido", facturó exactamente 3 segundos reales — el resto fue
cola. El error se detectó al revisar ese caso extremo, no se asumió
que las cifras anteriores fueran correctas sin comprobarlo.

## Demostración

Una aplicación web interactiva recorre el proyecto en orden:

1. Introducción con los casos de ataques adversarios publicados.
2. Resumen del pipeline completo.
3. Generación del circuito cuántico, resultados de la ejecución y XEB.
4. Obtención de la semilla, reserva cifrada, generación de ruido y
   resultados de la validación NIST.
5. Ataque a una foto para suplantar una identidad y recuperación de la
   identidad correcta con randomized smoothing.
6. Conclusión.

## Estado

- Circuitos, verificación XEB, generador, reserva de semillas, ataque
  (no adaptativo y adaptativo/EOT-PGD) y defensa están implementados y
  probados.
- Validado tanto en simulador ideal como contra hardware cuántico real
  de IBM: dos tamaños de circuito, cada uno comparado directamente
  contra el mismo circuito en simulador ideal, con el pipeline completo
  (incluyendo ataque y defensa) aplicado a ambos — ver "Validación en
  hardware real" más arriba. Por separado, la generación de la reserva
  de semillas se ha ejecutado contra tres backends reales distintos
  (`ibm_marrakesh`, `ibm_kingston`, `ibm_fez`), con rendimiento muy
  desigual entre ellos (ver D22 en `docs/DECISIONS.md`) — no los tres han
  recibido el pipeline de ataque/defensa completo, solo generación y
  validación de semillas. Cada semilla generada desde hardware real
  captura identificador de trabajo y marca de tiempo, y se combina por
  hash con una ronda de drand y con el hash de Bitcoin — no depende ya
  de un único supuesto de seguridad. El backend se elige por una regla
  fijada de antemano y aplicada por código (calibración del layout
  físico específico del circuito, D22), no por cola más corta ni por
  selección manual. Una reserva de semillas así generadas está
  almacenada para su uso en una demostración.
- Queda pendiente validar contra un modelo de ruido de hardware dentro
  del simulador (paso intermedio, ya no crítico dado que la ejecución
  directa en hardware real funcionó), el envío en modo batch de varias
  instancias de circuito en un mismo trabajo, conectar la reserva de
  semillas ya generada al flujo de la demostración interactiva, mostrar
  el ataque adaptativo dentro de esa misma demostración (hoy solo
  documentado, fuera del flujo principal), y regenerar la reserva de
  hardware real con el protocolo de D23 (compromiso de los counts
  sellado en dos TSA antes de drand): ya implementado y probado en
  simulador, pero las semillas reales actuales son anteriores.

## Fuera de alcance

- Reproducir el protocolo completo de Certified Randomness.
- Generar y almacenar grandes volúmenes de ruido cuántico; solo se
  validan semillas.
- Implementar DP-SGD.
- Defender frente a suplantación física (fotografías, máscaras o cabezas
  impresas en 3D). Randomized smoothing solo aborda perturbaciones sobre
  la imagen, que son una amenaza distinta con defensas distintas.
