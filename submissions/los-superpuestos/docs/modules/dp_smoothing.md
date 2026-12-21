# docs/modules/dp_smoothing.md

## Estado

En progreso. Foco de implementación exclusivo: **randomized smoothing**
(inferencia). DP-SGD (entrenamiento) queda como diseño documentado y
mención en el pitch, sin implementación — ver D13 en `docs/DECISIONS.md`
para el motivo completo. Ver Bloque 3b de `docs/ARCHITECTURE.md` para el
diseño y `docs/historial/TASKS.md` para el backlog.

Modelo base implementado y verificado: `dp_smoothing/dataset.py`,
`model.py`, `train.py`. Con 200 épocas (entrenamiento optimizado, ver
más abajo) **100% de precisión en test**, loss final ~0.02 — el
mismatch de dominio que se preveía como riesgo (fotos en blanco y negro
de los 90 vs. el dominio de entrenamiento del extractor) no resultó ser
un problema real.

Ataque PGD dirigido implementado y verificado: `dp_smoothing/attack.py`.
Con epsilon=0.05 (perturbación pequeña, acotada en norma L-infinito),
**100% de éxito sobre 20 pares aleatorios** (imagen, identidad objetivo),
confianza media 99.7% en la identidad objetivo. No es una anomalía: es
menos extremo que el caso panda→gibón de Goodfellow et al. (2014, ya
citado en el pitch), que logra 99.3% de confianza con epsilon=0.007 — 7
veces más pequeño. Tres factores hacen este modelo concreto
especialmente fácil de atacar: ataque de caja blanca con gradiente
completo, alta dimensionalidad de la imagen (4096 píxeles), y una cabeza
de clasificación de una sola capa lineal (frontera de decisión simple,
fácil de cruzar con gradiente). Integrado en la interfaz: seleccionar
foto → ver predicción → elegir identidad objetivo → atacar → ver que la
predicción cambia.

Randomized smoothing (la defensa) implementado y verificado:
`dp_smoothing/smoothing.py`. Consume el DRBG del Bloque 2 (una semilla
validada por XEB real, no un generador genérico) para producir ruido
Gaussiano vía Box-Muller, vota entre N copias ruidosas de la imagen
atacada, y recupera la identidad correcta — cierra el pipeline completo
del proyecto de punta a punta. Ver el hallazgo de calibración más abajo.

## Responsabilidad de este módulo

Un modelo de reconocimiento facial (clasificador de identidades sobre un
dataset pequeño y con consentimiento) al que se le aplica randomized
smoothing en inferencia, consumiendo ruido del módulo `seed_management`:
se generan N copias con ruido Gaussiano de cada imagen de entrada y se
vota entre las predicciones — si la predicción se mantiene estable bajo
el ruido, se certifica un radio de robustez frente a perturbaciones
adversarias.

**Objetivo de la demo**: mostrar un ataque dirigido (perturbación tipo
PGD, mismo mecanismo que las gafas adversarias de Sharif et al., sin la
parte física de imprimir nada) que hace que el clasificador confunda la
identidad de una persona con otra — y luego mostrar que, con randomized
smoothing activado, esa misma imagen atacada vuelve a clasificarse
correctamente.

## Decisión de dataset y modelo

- **Dataset**: AT&T/ORL Faces (40 identidades, 10 fotos cada una,
  recogido con consentimiento explícito en un entorno controlado,
  dominio público para investigación) — vía
  `sklearn.datasets.fetch_olivetti_faces()`, sin necesidad de descargar
  nada manualmente.
- **Modelo**: extractor de embeddings preentrenado
  (`facenet-pytorch`, `InceptionResnetV1(pretrained='vggface2')`) +
  fine-tuning de una capa de clasificación pequeña sobre las 40
  identidades — mucho más rápido que entrenar desde cero.
- **Riesgo conocido a vigilar**: AT&T Faces son fotos en blanco y negro,
  92×112, de los años 90 — muy distintas del dominio (color, alta
  resolución, "in the wild") en el que se entrenó el extractor. Hay que
  verificar empíricamente que la precisión del modelo base sea buena
  antes de construir el resto de la demo encima; si no lo es, cambiar a
  un dataset a color de tamaño similar y con la misma garantía de
  consentimiento.

## Instalación de las dependencias de ML

`torch`/`torchvision`/`facenet-pytorch` **no se instalan limpiamente con
`pip install -r requirements.txt`** — hay un conflicto real de versiones
de `numpy` entre este stack y Qiskit (Bloque 1/2 exige `numpy>=2.0`;
`facenet-pytorch` trae en su metadata un pin desactualizado
`numpy<2.0.0` que, si pip lo respeta instalando dependencias
normalmente, degrada numpy y rompe Qiskit con
`ValueError: NoneType copy mode not allowed`). En la práctica
`facenet-pytorch` funciona bien con numpy 2.x — el pin está anticuado.

Procedimiento verificado (en este orden, con el venv activado):

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install scikit-learn facenet-pytorch   # esto degrada numpy a 1.x
pip install "numpy>=2.0"                    # lo vuelve a subir...
# ...pero deja torch con un ABI de numpy roto (torch.from_numpy falla
# con "RuntimeError: Numpy is not available"), así que hay que
# reinstalar torch y torchvision limpios, en ese orden, DESPUÉS de
# tener numpy>=2.0 ya instalado:
pip install --force-reinstall --no-deps torch --index-url https://download.pytorch.org/whl/cpu
pip install --force-reinstall --no-deps torchvision --index-url https://download.pytorch.org/whl/cpu
```

Verificación rápida de que todo el stack convive bien:

```python
import numpy, qiskit, torch
from facenet_pytorch import InceptionResnetV1
torch.from_numpy(numpy.zeros(3, dtype=numpy.float32))  # no debe lanzar
InceptionResnetV1(pretrained='vggface2').eval()          # no debe lanzar
```

## Interfaz esperada (a definir al implementar)

- Smoothing: modelo entrenado + imagen de entrada + fuente de ruido (del
  DRBG, vía `seed_management`) → predicción + radio de robustez
  certificado. `randomized_smoothing_predict(model, image, drbg_generate,
  sigma, num_samples, num_examples)` en `dp_smoothing/smoothing.py` —
  toma `drbg_generate` como callable (`HmacDrbg.generate`) en vez de
  importar `seed_management` directamente, para no acoplar el módulo más
  de lo necesario.
- Ataque: modelo entrenado + imagen + identidad objetivo → imagen
  perturbada (PGD dirigido). `pgd_targeted_attack(model, image,
  target_label, epsilon, alpha, steps)` en `dp_smoothing/attack.py`.

## Límites que hay que respetar al implementar y comunicar

- Randomized smoothing certifica robustez frente a *perturbaciones*
  (ataques adversarios tipo Sharif/Eykholt), NO frente a *spoofing* físico
  (fotos, cabezas 3D impresas). No presentar esto como una defensa
  universal.
- El radio de smoothing no mejora numéricamente por usar randomness
  auditable frente a un buen CSPRNG (ver D7 en docs/DECISIONS.md) — lo que
  se gana es auditabilidad frente a manipulación del generador de ruido.
- No usar caras de personas públicas reales ni reproducir un caso real
  concreto (ver D9) — el dataset y el escenario son deliberadamente
  ilustrativos/hipotéticos.
- Trade-off honesto a comunicar en el pitch: más ruido de smoothing =
  más robustez certificada pero menor precisión en ejemplos limpios; hay
  que calibrar la magnitud del ataque y del ruido para que la demo se
  vea clara sin degradar el modelo base.
- La certificación formal (Cohen et al.) con garantías estadísticas
  fuertes pide muchas más muestras por predicción de las que es viable
  usar en una demo en vivo — documentar qué nivel de confianza se está
  usando realmente, no sobre-prometer el rigor del número.

## Hallazgo de implementación: BatchNorm del extractor en modo train por defecto

`FaceIdentityClassifier.train()` se sobrescribió para forzar
`self.embedder.eval()` siempre (el extractor está congelado, su
BatchNorm debe usar las estadísticas ya aprendidas, no las del batch
actual) — pero un `nn.Module` recién construido en PyTorch empieza en
modo `training=True` por defecto, y eso no pasa por ningún método
`.train()`/`.eval()` explícito. Como el override solo actúa cuando se
*llama* a `.train()`, el estado inicial del extractor seguía en modo
training. Con lotes de más de un ejemplo no se notaba, pero al pasar una
sola imagen (`batch_size=1`, justo el caso del ataque PGD, que ataca de
una en una) el `BatchNorm` interno fallaba con `ValueError: Expected
more than 1 value per channel when training`. Solución: llamar también a
`self.embedder.eval()` explícitamente dentro de `__init__`, no solo
dentro del `train()` sobrescrito. Cubierto por
`test_gradient_flows_to_input_image` en `tests/test_dp_smoothing.py`
(usa un batch de tamaño 1 a propósito).

## Hallazgo: entrenamiento 20x más rápido precalculando embeddings

`train_classifier` recalculaba el forward completo del extractor
(FaceNet) en cada época, aunque está congelado y sus embeddings no
cambian durante el entrenamiento — 30 épocas tardaban más de 2 minutos.
Precalcular los embeddings una sola vez antes del bucle (con
`torch.no_grad()`) y entrenar la cabeza lineal sobre esos embeddings
fijos da el mismo resultado matemático mucho más rápido: 200 épocas en
~5s. Importante para cachear el modelo con `st.cache_resource` en la
interfaz sin que el primer arranque del servidor tarde minutos.

## Hallazgo: epsilon=0.05 basta para un ataque con 100% de éxito

Verificado sobre 20 pares aleatorios (imagen, identidad objetivo):
100% de éxito, confianza media 99.7%, con una perturbación acotada a
epsilon=0.05 (norma L-infinito) — no es una anomalía ni un bug. Es
menos extremo que el caso panda→gibón de Goodfellow et al. (2014, ya
citado en el pitch), que logra 99.3% de confianza con epsilon=0.007.
Motivos: (1) ataque de caja blanca con gradiente completo, el escenario
más favorable para el atacante; (2) alta dimensionalidad de la imagen
(4096 píxeles) — el efecto conjunto de mover cada píxel un poco es
mayor de lo que la magnitud "por píxel" sugiere; (3) la cabeza de
clasificación es una sola capa lineal, con una frontera de decisión
simple y fácil de cruzar con gradiente. Que la perturbación nunca exceda
epsilon está cubierto por
`test_pgd_attack_perturbation_bounded_by_epsilon`.

Barrido posterior con 10 pares aleatorios distintos: epsilon=0.005 →
1/10 éxito; 0.01 → 5/10; 0.02 → 10/10 (confianza media 94.5%); 0.03 →
10/10 (99.0%); 0.05 → 10/10 (99.5%). El rango por defecto del slider en
la interfaz se bajó de [0.05, 0.30] (valor por defecto 0.15) a [0.01,
0.15] (valor por defecto 0.02) — a partir de ~0.02 el ataque ya es
prácticamente siempre exitoso y la perturbación es mucho más sutil
visualmente que con 0.05.

**La dificultad del ataque depende muchísimo del punto de partida
concreto, no solo de epsilon.** Con la Identidad #0 (primera foto), los
6 objetivos probados a epsilon=0.01 tuvieron éxito el 100% de las veces
(confianza 89.5%-99.4%), pese a que el barrido general con pares
aleatorios solo daba 50% de éxito a ese mismo epsilon. El ataque es
determinista (mismo punto de partida + mismo modelo → mismo resultado
exacto, verificado repitiendo 3 veces), así que la diferencia es real:
algunas fotos caen naturalmente muy cerca de fronteras de decisión hacia
casi cualquier otra identidad ("frágiles"), otras necesitan bastante más
perturbación ("robustas") — fenómeno documentado en la literatura de
ataques adversarios (distancia adversaria mínima variable por ejemplo),
no un artefacto de esta implementación.

## Hallazgo importante: la ventana de sigma útil para smoothing es muy estrecha

Primer intento con sigma=0.3 (valor típico en papers de smoothing sobre
ImageNet): la defensa NO recuperaba la identidad correcta — votaba por
una tercera identidad, ni la correcta ni el objetivo del atacante.
Diagnóstico con un barrido: **incluso la imagen sin atacar ya falla a
partir de sigma≈0.06** (100/100 votos por una identidad incorrecta en
sigma=0.1). Este modelo es mucho más frágil al ruido Gaussiano que un
modelo de ImageNet estándar — motivo probable: el extractor (FaceNet)
nunca vio ruido de este tipo en su entrenamiento (fotos a color, alta
resolución, "in the wild"), y sus capas de BatchNorm son sensibles a
ese shift de distribución; además la cabeza de clasificación es una
sola capa lineal sin ningún margen aprendido frente a ruido.

Barrido fino (100 muestras) sobre un par concreto (epsilon del ataque =
0.02): con sigma≤0.03 el ataque sigue funcionando al 100% pese al
ruido; sigma=0.04-0.05 es la ventana donde la defensa empieza a
recuperar la identidad correcta; sigma≥0.06 ya degrada también la
imagen limpia. Repetido con 300 muestras para más estabilidad:
sigma=0.045 recupera la identidad correcta tanto en la imagen limpia
(257/300) como en la atacada (148/300) de forma consistente;
sigma=0.055 ya falla en la atacada. **La ventana útil es de solo
~0.02 de ancho** (aprox. 0.04-0.05), y depende de la relación entre el
epsilon del ataque y el sigma de la defensa — no es un valor universal.
Slider de sigma en la interfaz acotado a [0.01, 0.10] con 0.045 de
valor por defecto, dejando explícito en el `help` que la ventana es
estrecha.

`randomized_smoothing_predict` se optimizó con batching (todas las N
copias en un solo forward pass) — 300 muestras bajó de 9.5s a 5.9s.

## Ataque adaptativo (EOT-PGD) implementado — la defensa cae con más claridad

Nuevo módulo `eot_attack.py` (deliberadamente separado de `attack.py`,
que sigue siendo el que usa la demo en vivo): PGD con Expectation over
Transformation (Athalye et al. 2018 — mismo mecanismo que SmoothAdv,
Salman et al. 2019), que en cada paso promedia el gradiente sobre varias
copias con ruido gaussiano de la misma σ que la defensa, en vez de un
único gradiente sobre la imagen limpia. El atacante no necesita los
bits del DRBG del defensor, solo σ (pública por diseño, D7).

Motivo: el ataque de la demo nunca tuvo en cuenta la defensa al
optimizar — un ataque no adaptativo, que demuestra menos de lo que
parece (Athalye et al.; ver "Alcance real de la contribución" en
`docs/project.md`). Sobre el mismo par (identidad #0→#5, ε=0.02, σ=0.045,
semilla real validada por XEB reconstruida de `../hardware_comparison/`,
sin gastar cuota): el ataque no adaptativo da un voto repartido sin
mayoría clara (123/300 hacia la identidad falsa, CERTIFY abstiene); el
EOT-PGD, con un 15% más de distancia L2 y 6× más cómputo (16 copias por
paso), derrota la defensa de forma mucho más limpia — 201/300 votos
(67%) hacia la identidad falsa, y CERTIFY deja de abstenerse: certifica
un radio de 0.0101 para la clase falsa (no cubre la distancia real del
ataque, 1.078). El certificado no está mal — certifica correctamente
que esa predicción (incorrecta) es estable en una bola pequeña; el
punto es que la predicción estable ya no es la correcta. Un solo caso,
no una caracterización general, pero confirma que evaluar solo el
ataque no adaptativo pinta un panorama más favorable a la defensa del
que se sostiene frente a un atacante que conoce el mecanismo. Tests en
`../tests/test_eot_attack.py`; script de comparación completo (ambos
ataques, misma semilla, mismo par) en
`../hardware_comparison/eot_attack_comparison.py`.

## Notas de implementación pendientes

- Comparar (documentar, no como resultado "mejor") ruido auditable vs.
  CSPRNG clásico en la misma tarea de defensa, para la nota honesta del
  pitch (D7).
- Pulir el guion de la demo en vivo con este pipeline completo
  (dataset → modelo → ataque → defensa).

## Radio de robustez certificado (Cohen et al., CERTIFY) implementado

`certify_radius` en `dp_smoothing/smoothing.py` — separado de
`randomized_smoothing_predict` (que sigue siendo el voto mayoritario
*empírico*, sin garantía formal, usado en el demo rápido en vivo).
Implementa el procedimiento CERTIFY exacto de Cohen et al. (2019):

1. `n0` muestras (independientes) para elegir la clase más votada
   `cAHat` — nunca se usa esta misma tanda para certificar, o se estaría
   "haciendo trampa" (inflar la confianza reutilizando la tanda que
   sirvió para elegir la hipótesis).
2. `n` muestras (independientes de las de arriba) para contar cuántas
   veces se predice `cAHat` y acotar esa proporción por debajo con el
   método exacto de Clopper-Pearson (`scipy.stats.beta.ppf`), al nivel
   de confianza `1 - alpha`.
3. Si esa cota (`pABar`) es > 1/2, el radio certificado es
   `sigma · Φ⁻¹(pABar)` (norma **L2**, mismo espacio de píxeles); si no,
   `ABSTAIN` — no hay garantía posible con esas `n` muestras, no
   significa que la defensa haya fallado.

Las dos tandas se sacan de la MISMA semilla validada por XEB, solo que
expandida más — coherente con D5 (una semilla se expande con el DRBG
tanto como haga falta, no hay que consumir una segunda semilla de la
reserva).

**Tiempos medidos** (modelo completo, 40 identidades, CPU, batched
forward pass, sigma=0.045 — el mismo sigma por defecto de la defensa
empírica):

| n0  | n    | alpha | tiempo | pABar  | radio L2 |
|-----|------|-------|--------|--------|----------|
| 50  | 500  | 0.01  | ~11s   | 0.974  | 0.087    |
| 100 | 1000 | 0.001 | ~23s   | 0.975  | 0.088    |
| 100 | 2000 | 0.001 | ~47s   | 0.975  | 0.088    |

Con estos números, más muestras no cambian mucho el radio (el modelo ya
es muy consistente bajo este sigma) — la ganancia de subir `n` es
confianza estadística más ajustada, no un radio mayor. Se eligió
n0=100/n=1000/alpha=0.001 (≈23s) como valor por defecto en la interfaz:
lo bastante riguroso (99.9% de confianza) para no sobre-prometer, lo
bastante rápido para no romper el ritmo de una demo en vivo si se corre
como paso aparte (botón separado del voto rápido, no bloquea la
interacción principal).

**Notas honestas que hay que repetir si se pregunta por esto en el
pitch**:

- El radio es en norma **L2** (ruido Gaussiano isótropo en todo el
  vector de píxeles). El ataque PGD de `attack.py` está acotado en
  norma **L∞** (perturbación por píxel). No son directamente
  comparables sin convertir entre normas — no se debe decir "el radio
  certificado cubre el ataque" sin esa conversión.
- Esta garantía es sobre el radio de smoothing en sí, no sobre si la
  clase certificada es la *correcta*: con sigma en el borde de la
  ventana útil (ver hallazgo de sigma más abajo), `certify_radius`
  puede certificar con alta confianza una clase que no es la identidad
  real de la foto — certifica estabilidad de la predicción bajo ruido,
  no corrección.
- El número (0.088, 99.9% de confianza) no mejora por usar randomness
  auditable frente a un buen CSPRNG (D7) — lo auditable es la
  procedencia del ruido con el que se calculó, no el radio en sí.

## Brecha entre el radio certificado y el ataque real, y cómo se cerró parcialmente

**El hallazgo que abrió esta línea de trabajo** (2026-09-17): el radio
certificado de arriba (0.088, sigma=0.045) es ~11 veces más pequeño que
la distancia L2 real del ataque PGD ya implementado con sus parámetros
por defecto (epsilon=0.02 en L∞): medido sobre 15 pares aleatorios
(imagen, identidad objetivo) con el modelo completo, la distancia L2
real es de **0.91 a 1.11, media ~1.02** — muy por encima de 0.088. El
radio certificado, tal como estaba, no cubría el ataque que la propia
demo enseña en vivo.

**Por qué "epsilon máximo del slider" (0.15) no es el objetivo correcto
a perseguir**: a epsilon=0.15 la distancia L2 sube a ~5.4 — un ataque ya
visiblemente degradado a simple vista, que rompe la premisa de un
ataque adversario (pasar desapercibido). El objetivo honesto es cerrar
la brecha para el ataque **mínimo que ya engaña al modelo de forma
fiable** (epsilon≈0.02, L2≈1.0), no para el máximo que el slider
permite — ningún método de certificación (randomized smoothing
incluido, en cualquier paper) certifica contra perturbaciones de
tamaño ilimitado; siempre se certifica para un radio relevante a una
amenaza concreta, nunca "para cualquier ataque".

### Intento 1 — entrenar solo la cabeza con ruido (fallido)

`train_classifier_noise_augmented` (`train.py`), extractor 100%
congelado, sigma de entrenamiento = sigma de certificación. Confirmado
empíricamente (CPU) que hay un techo de capacidad real, no falta de
épocas: 86.7% de precisión limpia a sigma=0.06, cae a 14.2% sin
converger a sigma=0.15. Con sigma=0.06 el radio máximo alcanzable es
`0.06 × Φ⁻¹(0.999) ≈ 0.19` — lejos de 1.0. Conclusión: la cabeza lineal
sobre el extractor congelado no tiene capacidad para tolerar tanto
ruido, sin importar cuánto se entrene.

### Intento 2 — descongelar `block8` + `last_linear` + `last_bn` (parcial)

`FaceIdentityClassifier(unfreeze_tail=True)` + `robust_training.py`.
Con buenos hiperparámetros (lr_extractor=1e-3, weight_decay=1e-4) sí
ayuda: sigma=0.06 llega a 98.3% de precisión en el mejor punto de
validación (mejor que el intento 1). Pero el barrido completo (GPU,
n0=100/n=1000/alpha=0.001, 5 imágenes de test) muestra un techo real
sobre las 224 fotos de entrenamiento disponibles:

| sigma | mejor época | precisión test | radio L2 | pA̅ | abstención |
|-------|-------------|-----------------|----------|------|------------|
| 0.06  | 34          | 91.7%           | 0.143    | 0.991| 0%         |
| 0.08  | 313         | 83.3%           | 0.158    | 0.941| 0%         |
| 0.10  | 294         | 70.8%           | 0.219    | 0.983| 0%         |
| 0.12  | 303         | 59.2%           | 0.260    | 0.976| 0%         |
| 0.15  | 482         | 29.2%           | 0.317    | 0.980| 0%         |
| 0.20  | 42          | 15.8%           | 0.075    | 0.485| 40% (inestable)|
| 0.25  | 263         | 11.7%           | 0.356    | 0.898| 0%         |

Máximo real ≈0.26 de radio con precisión útil (sigma=0.12); a partir de
ahí el radio crece pero la precisión se desploma — casos degenerados
(el modelo vota consistente pero equivocado, certificando un radio
grande alrededor de la respuesta incorrecta).

### Intento 3 — extractor completo + aumentación + micro-batches (el que funcionó)

La causa raíz identificada: solo 224 fotos de entrenamiento para 40
identidades (~5.6/identidad) no bastan para que el extractor descongelado
generalice bajo ruido fuerte — se sobreajusta. Solución con tres cambios
a la vez en `robust_training.py`:

1. **`unfreeze_full=True`** en `FaceIdentityClassifier` — descongela
   TODO el extractor, no solo la cola. Requiere acumulación de gradiente
   por micro-batches (`micro_batch_size`) porque retropropagar por toda
   la red con el batch completo agota la VRAM de una GPU de 6GB
   (verificado: OOM con batch=224 completo).
2. **`augment_copies` + `geometric_augment`** (`_augment_batch`): cada
   época, `copies` variantes del batch con flip/rotación/traslación/
   brillo aleatorios, cada una con su propia realización de ruido — más
   diversidad efectiva sin fotos nuevas, y menos varianza en el
   gradiente (ayuda a la estabilidad a sigma alto).
3. **Restauración del mejor checkpoint de validación** (ya existía en
   `train_robust_classifier`, crítico aquí): el modelo sigue
   sobreajustando después de su pico de validación si no se para ahí.

**Habilitación de GPU**: `torch`/`torchvision` se reinstalaron con build
CUDA (`--index-url https://download.pytorch.org/whl/cu132`, sin
`--no-deps` esta vez — sus dependencias `nvidia-*-cu13`/`cuda-toolkit`
no chocan con el pin de `numpy>=2.0`, a diferencia de `facenet-pytorch`)
para hacer viable en tiempo razonable el entrenamiento con el extractor
descongelado (0.35s/época en GPU vs. ~6s/época en CPU). El resto del
código (demo, tests) sigue funcionando en CPU sin cambios.

**Barrido final** (GPU, lr_head=1e-2, lr_extractor=1e-4, weight_decay=1e-3,
augment_copies=2, geometric_augment=True, micro_batch_size=32, 500 épocas):

| sigma | mejor época | precisión test | radio L2 |
|-------|-------------|-----------------|----------|
| 0.15  | 446         | 88.3%           | 0.37     |
| **0.25** | **364**  | **86.7%**       | **0.57** |
| 0.35  | 476         | 63.3%           | 0.45     |
| 0.45  | 73          | 7.5%            | 0.86 (degenerado)|
| 0.60  | 2           | 3.3%            | 1.48 (degenerado)|
| 0.80  | 1           | 5.8%            | 1.97 (degenerado)|

A sigma=0.60 y 0.80 el radio numérico supera 1.0, pero "mejor época" =
1-2 de 500 delata que el entrenamiento colapsó casi al instante — el
modelo vota lo mismo siempre (3-6% de precisión, casi aleatorio sobre 40
clases) y esa consistencia artificial infla el radio sin que signifique
nada. **sigma=0.25 es el mejor punto real: radio 0.57 con 86.7% de
precisión — una mejora de ~6.3× sobre el radio original (0.09), pero sin
llegar a cubrir el ataque real (~1.0-1.2 de distancia medida en varios
casos concretos)**.

**Conclusión honesta para el pitch**: con 224 fotos de entrenamiento,
este es el techo real de esta arquitectura — no es que faltara ajustar
hiperparámetros, el barrido final ya lo confirma en todo el rango
relevante. La literatura (Cohen et al. 2019; SmoothAdv, Salman et al.
2019; MACER, Zhai et al. 2020) demuestra que la técnica SÍ escala a
radios ≥1.0 con buena precisión — pero en CIFAR-10/ImageNet, con decenas
de miles a millones de fotos de entrenamiento, órdenes de magnitud más
que las 224 disponibles aquí. Esa afirmación general es citable sin
necesidad de reproducirla; lo que no es citable es que a *nuestro*
modelo concreto, con *nuestro* dataset, le pase lo mismo — cada
certificación es una propiedad de un modelo específico, no un teorema
que se hereda de otro paper.

### Por qué NO está conectado a la demo en vivo (decisión deliberada)

Se llegó a conectar el modelo robusto a `ui/app.py` como selector
"Versión del modelo" (`Rápido` / `Robusto`), pero se revirtió a
propósito antes del pitch. Dos motivos:

1. **Complejidad innecesaria para la presentación**: el voto mayoritario
   simple (atacar → defender → recupera la identidad) ya es un momento
   de demo suficientemente fuerte por sí solo. Añadir un segundo modelo
   seleccionable, radios certificados, y la distinción L2/L∞ es
   aparato técnico que cuesta mucho explicar y no aporta nada a la tesis
   central del proyecto (D7: la randomness auditable aporta
   auditabilidad, no un radio más grande).
2. **Riesgo real en vivo**: el modelo robusto tiene peor precisión en
   limpio (86.7% de media; 91% sobre el dataset completo) que el rápido
   (~99-100%) — con 36 de 400 fotos mal clasificadas *sin ningún
   ataque*, incluyendo la que la app abre por defecto (Identidad 0, foto
   1: predice #23 en vez de #0). Verificado con el jurado en mente: no
   es aceptable que el primer clic de una demo en vivo muestre un fallo
   sin explicación previa.

**Qué queda disponible, solo documentado (no en la UI)**: el módulo
`dp_smoothing/robust_training.py` (con sus tests en
`tests/test_robust_training.py`) y los checkpoints entrenados
(`dp_smoothing/checkpoints/robust_sigma_*.pt`, gitignored, ~112MB cada
uno, reproducibles volviendo a correr `sweep_sigmas`) — usables desde un
script si en algún momento hace falta responder a una pregunta técnica
en profundidad, pero fuera del flujo principal del pitch.
