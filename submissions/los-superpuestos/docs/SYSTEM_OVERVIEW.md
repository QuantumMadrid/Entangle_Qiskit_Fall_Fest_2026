# docs/SYSTEM_OVERVIEW.md

## Qué es esto

Proyecto de hackathon de IBM (quantum computing) que genera **randomness
auditable** con Random Circuit Sampling + XEB sobre hardware
**superconductor de IBM** (Heron) y la usa como fuente de ruido de una
defensa clásica ya establecida (randomized smoothing) en la
**inferencia** de un modelo de IA de reconocimiento facial. La aportación
no es el modelo ni el XEB, que es rutinario en hardware superconductor
desde Google Sycamore (ver D14), sino hacer auditable la fuente de ruido
de esa defensa. Aplicarlo también al **entrenamiento** (DP-SGD) queda
como extensión documentada, sin implementar (D13).

## La tesis, en una frase

> Reforzamos la seguridad de los sistemas de IA frente a ataques
> malintencionados usando una fuente de aleatoriedad cuya procedencia puede
> auditar un tercero, en vez de simplemente asumir que un generador de
> software es honesto.

## Dónde reside el valor

La mecánica cuántica es la única tecnología capaz de **certificar**
aleatoriedad sin confiar en el dispositivo ni en quien lo opera: un
ordenador clásico es determinista y nunca puede demostrar que su salida
no estaba decidida de antemano. En 2025 se demostró de dos formas:
CURBy (NIST y CU Boulder, test de Bell con fotones entrelazados) para
aleatoriedad pública, y Random Circuit Sampling (Quantinuum y
JPMorganChase, 56 qubits) para aleatoriedad privada certificada a
distancia. Esta segunda es la que necesita una defensa de IA (ruido
secreto mientras se usa) y la que encaja con un ordenador cuántico en la
nube.

El proyecto construye la infraestructura que lleva esa propiedad a la IA
y la hace funcionar hoy sobre hardware real de IBM (compromiso público de
cada semilla antes de conocer el resultado, registro y recálculo de cada
decisión). Hoy, a 8 qubits, la parte cuántica todavía se puede
falsificar; está medido dónde deja de poder hacerse (`spoofing_cost/`:
conectividad en rejilla, ~50-64 qubits), y cuando el hardware llegue ahí
cambia un parámetro, no el sistema. La garantía, incluso entonces, es
computacional (como la de la criptografía), no absoluta.

## Los tres ejes (no son piezas pegadas, son la misma tesis vista desde tres ángulos)

- **Cuántica**: la pieza que genera la aleatoriedad y la hace auditable
  (circuitos RCS + verificación XEB en hardware de IBM).
- **IA**: randomized smoothing en inferencia, sobre un modelo de
  reconocimiento facial, alimentado con esa aleatoriedad. Lo que frena el
  ataque en la demo es el voto empírico; el radio certificado (Cohen et
  al.) se calcula, pero no cubre la distancia del ataque de la demo (ver
  "Alcance real de la contribución" en `docs/project.md`). DP-SGD en
  entrenamiento usaría la misma fuente, pero no está implementado (D13).
- **Seguridad**: el adversario es explícito y malintencionado, no un fallo
  accidental del modelo: alguien que perturba una foto para suplantar una
  identidad (el ataque de la demo), o un insider que manipula o filtra el
  ruido de la defensa.

## Por qué la cuántica aporta algo real (y qué NO aporta)

- **NO** hace que el ε de privacidad diferencial o el radio de robustez
  certificado sean numéricamente "mejores" — si el generador clásico ya es
  un CSPRNG criptográficamente seguro, es indistinguible de aleatoriedad
  real para la garantía matemática en sí.
- **SÍ** aporta un registro auditable de dónde salió cada semilla: el
  circuito lo fija un bloque de Bitcoin, el job de IBM queda con su marca
  de tiempo, se guarda el XEB y la semilla se combina con drand. Un
  generador de software no deja ese rastro.
- **Límite**: a 8–12 qubits el XEB se puede falsificar por simulación
  clásica, así que ese registro descansa en último término en el de IBM,
  no en una prueba física. Ver "Límite más importante" en `docs/project.md`.
- **A quién protege**: frente a un atacante externo, la medición cuántica
  es una fuente independiente de drand. Frente al operador del sistema,
  a esta escala no: puede fabricar los counts. D23 y D24 impiden que con
  ello elija la semilla, pero la garantía que queda es la de drand. Ver
  "A quién protege la parte cuántica" en `docs/project.md`.

## Caso de uso elegido

**Reconocimiento facial en control de acceso biométrico** (aeropuerto /
control fronterizo como escenario ilustrativo, no un despliegue real).
Se descartó el ejemplo inicial de coche autónomo y de tokenización de
royalties musicales (fuera de alcance para este proyecto) por ser menos
directos y por diluir la narrativa.

## Storytelling del pitch (ver docs/historial/PROGRESS.md / pitch script completo en el repo)

Cuatro imágenes con el patrón "pregunta → respuesta obvia → revelación":

1. Bosque nublado/soleado → mito de los tanques (probablemente apócrifo,
   pero ilustra shortcut learning real). Rompehielos.
2. Panda + ruido imperceptible → clasificado como gibón con 99.3% confianza
   (Goodfellow et al. 2014, ICLR 2015). Primer caso real y verificado.
3. Señal de stop + pegatinas adversarias → clasificada como límite de
   velocidad de 45 en 84.8% de los fotogramas en pruebas de campo reales
   (Eykholt et al., CVPR 2018). Mundo físico, impacto de seguridad vial.
4. Investigador con gafas impresas → identificado por el sistema como la
   actriz Milla Jovovich (Sharif et al., CCS 2016). Bisagra hacia el caso de
   uso de biometría — se extrapola de forma hipotética a un escenario de
   control de acceso, SIN acusar a la persona real de la foto de nada.

Guion completo del pitch (timing 0:00–3:30) en `docs/PITCH.md`. Sustituye a la
versión de la Sesión 0 en `docs/historial/PROGRESS.md`, que es anterior a D13–D22.

## Fuera de alcance (explícitamente descartado)

- Minimización de AFDs para regex vía QUBO (se exploró primero, se descartó
  por ser polinómico clásicamente — sin argumento de ventaja cuántica
  defendible).
- DP aplicado a estadísticas agregadas de telemetría (coche autónomo) —
  descartado por no tocar realmente un modelo de IA.
- Cualquier vínculo con MusicStocks / tokenización de royalties — descartado
  explícitamente a petición del usuario.
- Replicar el protocolo completo de Certified Randomness de
  Quantinuum/JPMorganChase (Nature 2025) tal cual — inviable en el tiempo de
  un hackathon porque requiere verificación con supercomputadores. Se usa
  cross-entropy benchmarking (XEB) como sustituto honesto y factible.
