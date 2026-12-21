# La idea: separar la refinería por el estado del tanque

## En una frase
> **Todo lo que pasa después del tanque de diésel depende solo de tres números del tanque (masa, azufre total y cetano
> total) más la severidad del HDS. Ese valor tiene fórmula exacta. Así, el problema se parte en dos: una etapa
> combinatoria pequeña (qué crudos y cómo operar), que va a qubits, y otra que es una fórmula, que no necesita ni qubits ni solver.**

---

## 1. En qué consiste, paso a paso

### El problema original
Hay que decidir a la vez **qué crudos comprar, a qué temperatura cortarlos, en qué CDU va cada uno, cómo de fuerte opera
el HDS, cómo se reparte el diésel** entre Premium, Standard e hidrocraqueador, y **cuánto se importa**. Todo junto
es un problema no lineal y no convexo: el tanque compartido mezcla calidades y el HDS es una ecuación no lineal.

### La observación clave: el tanque es un "cuello de botella" de información
Las decisiones de **arriba** (crudos, temperaturas, CDU) solo influyen en las de **abajo** (HDS, reparto, importación)
a través de lo que entra al tanque. Y lo que entra al tanque se resume en **tres números**:

| Número | Qué es | Cómo se calcula |
|---|---|---|
| **M** | masa del tanque (kt) | suma de lo que aporta cada crudo |
| **S** | azufre total (kt × %) | suma de lo que aporta cada crudo |
| **C** | cetano total (kt × cetano) | suma de lo que aporta cada crudo |

Dos planes que llenen el tanque con los mismos (M, S, C) son **idénticos** para todo lo que pasa después.

```
  ETAPA 1 · OPERACIÓN                           ETAPA 2 · TANQUE → PRODUCTOS
  crudos, temperaturas, CDU  ──►  (M, S, C)  ──►  HDS (z) ──► reparto + importación ──►  €
  [combinatoria: va a qubits]    3 números        [fórmula exacta W(M, S, C, z)]
```

### La fórmula de la etapa 2
Con el tanque fijado, el mejor reparto se razona sin solver:
1. **Importación al tope** (50 kt): deja +5 €/t y, como es muy limpia, solo ayuda al Premium.
2. **HDS**: con la severidad z, transforma el azufre y la masa del tanque (la ecuación no lineal del enunciado).
3. **Premium**, que es el producto que más paga, se llena hasta el **primer límite** que se alcance: ventas, masa, azufre o cetano.
4. **Standard** se lleva el resto, si cumple 0,25 % de azufre y cetano 49. Si no, se pierde entero.
5. **Hidrocraqueador**: lo que sobre.

$$\text{margen(plan)} = \text{parte de los crudos} + W(M, S, C, z)$$

**Validado:** coincide con el LP del evaluador oficial en los 2.048 modos (error de $10^{-11}$ kEUR).

### El reparto de las variables (la segunda mitad de la idea)
Una vez separada la refinería, cada variable va donde corresponde a su naturaleza:

| Variable | Naturaleza | Dónde va |
|---|---|---|
| Importación | se decide sola (dominancia) | regla fija |
| Reparto del tanque | continua y lineal | **fórmula** W |
| Severidad del HDS | continua, con un óptimo suave | **búsqueda clásica de 1 dimensión** por modo |
| Crudos, temperaturas, CDU | discretas y combinatorias | **qubits** (9) |

### Por qué funciona (la parte matemática)
- Con el tanque fijado, el reparto es un **programa lineal con coeficientes constantes**. Sus soluciones están en
  "esquinas", y aquí la estructura es tan simple (dos productos ordenados por precio, un recurso compartido) que la
  esquina óptima se calcula con un **mínimo de límites**. No hace falta solver.
- El HDS solo depende del azufre de entrada (S/M), de la carga (M/90) y de z. Por eso cabe dentro de W.
- Todas las cantidades del tanque son **lineales en los niveles de decisión**, así que son sumas por crudo. Eso es lo que permite calcularlas en un circuito cuántico sin tablas gigantes.

---

## 2. Qué hemos conseguido con ella

| | Codificación del reto | Con la idea |
|---|---|---|
| Qubits de la etapa 1 | 11 | **9** |
| Mejor plan | 20.612 kEUR | **22.226 kEUR (+7,8 %)** |
| Pérdida frente al óptimo continuo | 8,7 % | **1,6 %** |
| Tiempo clásico de la etapa 1 | 29,4 s (con LP) | **0,30 s** (98×) |
| Plan verificado con `refinery` | ✔ | ✔ |

Y un hallazgo operativo: **el HDS rinde mejor con una severidad intermedia (z ≈ 0,68)**, que la codificación oficial
{0; 0,5; 1} no podía representar. De ahí venía casi toda la pérdida.

---

## 3. ¿Es un enfoque nuevo? (respuesta honesta)

**No es nuevo en optimización clásica.** Descomponer un problema en "decisiones de arriba" y el "valor de lo de abajo"
como función de unas pocas variables de enlace es una idea conocida. Tiene varios nombres: descomposición de Benders,
funciones de valor, LP paramétrico, y es la base de cómo se modelan los problemas de *pooling* en refinerías. Un solver
industrial con el modelo continuo completo llega al mismo óptimo.

**Lo que sí aporta de nuevo en este contexto:**
1. **Un criterio para decidir qué va a qubits.** En lugar de pasar a bits todas las variables por igual, como propone
   el reto, se pasan **solo las combinatorias**. El enlace entre etapas (3 números por tanque) marca la frontera. Es
   una receta reutilizable para llevar problemas industriales a un ordenador cuántico.
2. **La función de valor en forma cerrada y validada.** No es una aproximación: es exacta en todos los modos.
3. **El diagnóstico de dónde se pierde el valor al discretizar.** No eran los crudos sino la severidad del HDS. Eso
   cambia el diseño: 2 qubits menos y una pérdida 5 veces menor.
4. **Un argumento de escalado.** El enlace tiene 3 números por tanque, tenga la refinería 2 crudos o 50. Lo que crece
   con los crudos son solo las sumas, que en el circuito son baratas (verificado en Classiq).
5. **Un resultado negativo útil.** Llevar W dentro del circuito como tabla densa exige ~10 bits por registro, porque W
   da un salto justo en el límite de azufre donde está el óptimo. Eso identifica el verdadero cuello de botella para
   la computación cuántica en este tipo de problemas: **representar con pocos qubits funciones que saltan en los límites de calidad**.

---

## 4. Para qué sirve fuera del hackathon

**En planificación de refinerías (hoy, en clásico):**
- **Análisis de escenarios rápido.** Evaluar un plan es entre 30 y 100 veces más rápido que con un LP por paso. Permite
  barrer miles de escenarios de precios o disponibilidad de crudos en segundos, o hacer análisis de riesgo con
  simulación de Monte Carlo.
- **Valorar un crudo antes de comprarlo.** Cuánto vale un cargamento de crudo depende de cómo cambia el estado del
  tanque (M, S, C). Con W ese valor se calcula al instante para cada candidato.
- **Explicar el plan.** La fórmula dice **qué límite manda** (azufre del Standard, cetano del Premium, ventas…) y por
  qué el óptimo está donde está. Por ejemplo, por qué conviene llevar el tanque justo al 0,249 % de azufre. Eso ayuda
  a los planificadores a confiar en la decisión.
- **Revisar cómo se opera el HDS.** Si en la práctica se trabaja con modos fijos de severidad, el análisis indica que
  una severidad intermedia puede valer varios puntos de margen.

**En otros sectores con mezclas en tanques compartidos (problemas de *pooling*):** mezcla de gasolinas, petroquímica,
alimentación (mezcla de materias primas con especificaciones), minería (mezcla de mineral por ley), tratamiento de
agua. En todos ellos, lo que pasa después del tanque depende solo de su composición agregada.

**En computación cuántica aplicada:** como **receta de diseño** para cualquier problema industrial:
1. Buscar las variables de enlace (los "tanques") que separan el problema.
2. Resolver en clásico, o con fórmula, todo lo continuo y lineal.
3. Dejar a los qubits solo lo combinatorio.
4. Medir siempre por separado el error de discretización y el de optimización.

## 5. Límites (para decirlos antes que nadie)
- La **forma cerrada** existe porque la etapa 2 es sencilla (dos diésels, una importación). En el caso completo de
  Moeve (3 tanques, 9 productos), la etapa 2 vuelve a ser un LP. La idea de separar por el estado de los tanques sigue
  valiendo (9 números de enlace), pero sin fórmula cerrada.
- La **importación al tope** depende de que el Premium no llegue a su máximo de ventas. Hay que comprobarlo en cada caso.
- **La parte cuántica no es más rápida hoy.** A este tamaño, lo clásico gana. El aporte cuántico es cómo formular el
  problema para que, cuando el hardware lo permita, los qubits se usen solo donde aportan.
