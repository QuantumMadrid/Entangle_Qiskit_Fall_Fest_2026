# La presentación: `ui/pitch_app.py`

App de Streamlit que hace a la vez de diapositivas del pitch y de demo.
Sigue el guion de `docs/PITCH.md`.

```bash
streamlit run ui/pitch_app.py            # http://localhost:8501
python pitch_demo/precompute.py          # regenera el caso precalculado
```

## Principio: precalculado, pero real

Calcular el ataque y la defensa en directo cuesta minutos, así que el caso
de identidades va precalculado. No es un montaje: `pitch_demo/precompute.py`
reconstruye una **decisión real registrada** (la #2) a partir de lo
publicado (modelo, foto, semilla revelada), regenera el ruido y **comprueba
que su hash y los votos coinciden con lo registrado** antes de guardar
nada. Lo que se enseña en los actos 1 y 2 es exactamente lo que se audita
en directo en el acto 3. En pantalla se marca como "PRECALCULADO ·
decisión real #2"; el acto 3 como "EN DIRECTO".

## Diapositivas

| # | Contenido |
|---|---|
| 1 | Portada: "¿De quién te fías?" · Qiskit Fall Fest 2026 · 42 Madrid. |
| 2–4 | El juego: panda → gibón, stop → límite 45, investigador con gafas → Milla Jovovich. Primero la foto; al revelar, "lo que ve la IA" con animación de escaneo, y la cita del paper. |
| 5 | *Adversarial examples*: la foto de Alice y la cuadrícula de números que ve la IA. |
| 6 | *Randomized smoothing*: copias con ruido que votan. |
| 7 | El agujero: el caso Eddie Tipton (loterías de EE. UU.). |
| 8 | Por qué cuántica: clásico promete, cuántico puede llegar a demostrar. |
| 9 | Ya se ha hecho: CURBy frente a Quantinuum y JPMorganChase. |
| 10 | Lo que hemos construido: la cadena con datos reales y un extracto del JSON de auditoría. |
| 11 | Demo, acto 1: foto de Alice + patrón de ruido = foto infectada → la IA ve a Bob (98,4 %). |
| 12 | Demo, acto 2: 200 copias con ruido de la semilla cuántica; votos Alice 200, Bob 0. |
| 13 | Demo, acto 3, en directo: "Auditar esta decisión" (~15 s, verde) y "Simular insider malicioso" (rojo, con lo que lo delata). |
| 14 | Dónde estamos: curva de coste de falsificación y Nighthawk. |
| 15 | Cierre y fuentes. |

## Manejo
- Flechas del teclado, AvPág/RePág (mandos de presentación) o los botones
  de abajo. En las diapositivas con revelación (2–4, 11, 12), el primer
  "siguiente" revela y el segundo avanza.
- Panel lateral (oculto): saltar a una diapositiva, "Auditoría sin red
  (plan B)" y reiniciar la demo en directo.

## Detalles técnicos
- No carga PyTorch ni Qiskit al arrancar. La auditoría corre en un
  proceso aparte (`seed_pool/verify_inference.py --json`), porque Qiskit
  y PyTorch en el mismo proceso que Streamlit provocan un fallo de
  segmentación.
- El insider se simula alterando una copia del registro y recalculando su
  hash; se audita sin red. Tres trampas: cambiar el resultado (que gane
  Bob), usar otro azar, usar otra semilla.
- Datos precalculados en `pitch_demo/precomputed/` (`case.json` y PNGs).
- Imágenes de las diapositivas 2–4: `ui/assets/`, con su procedencia en
  `ui/assets/ATTRIBUTIONS.md` (D16).
- Tests: `tests/test_pitch_app.py` (recorre todas las diapositivas y
  comprueba que el caso precalculado coincide con la decisión registrada).

## La otra interfaz: `ui/app.py`
Interfaz completa por pestañas (Introducción, Demo, Visión general,
Bloques 1–3, Conclusión), con todo calculado en vivo y funcionando con
`AerSimulator`. Su pestaña "Demo" (`ui/demo_tab.py`) hace los tres actos
calculando en directo; con el interruptor "Usar semilla cuántica real"
encendido consume una semilla y publica la decisión en Rekor de
producción (irreversible), y apagado usa azar clásico de ensayo.
