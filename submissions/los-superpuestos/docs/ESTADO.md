# Estado del proyecto (entrega, 29 nov 2026)

Foto del proyecto el día de la entrega en el Qiskit Fall Fest 2026
(42 Madrid). Si algo de `docs/historial/` contradice este documento,
manda este.

## En una frase

Azar generado en hardware cuántico real de IBM, sellado en público antes
de usarse y combinado con drand y Bitcoin, que alimenta una defensa de IA
(randomized smoothing) cuyas decisiones quedan registradas y se pueden
recalcular desde fuera. Hoy es **auditable**; con hardware en rejilla de
unos 50–60 qubits sería **certificable**.

## Qué funciona, con datos reales

### Semillas (protocolo D24: TSA + Rekor antes de drand)
- **30 semillas** aceptadas en hardware real de IBM, en el lote del
  28 nov 2026, sobre `ibm_marrakesh`, `ibm_kingston` e `ibm_fez`
  (procesadores Heron r2 de 156 qubits). Circuitos RCS de 8 qubits,
  profundidad 16, 2000 shots.
- Cada compromiso está sellado en **dos autoridades de sellado de tiempo**
  (FreeTSA y DigiCert) y publicado en el **Rekor de producción** de
  Sigstore antes de que exista la ronda de drand con la que se combina.
- **12 consumidas** y con su auditoría publicada en `seed_pool/auditorias/`
  (pruebas, ejemplos y las dos decisiones). **18 sin consumir**, secretas
  en la reserva cifrada local (no versionada).
- Registro completo de todos los intentos, aceptados y rechazados, desde
  D18: `seed_pool/generation_log.json` (95 intentos de todos los
  protocolos; 30 aceptados con D24).

### Decisiones de la defensa registradas (D26)
| # | Fecha (UTC) | Caso | Semilla | Resultado | Rekor de producción |
|---|---|---|---|---|---|
| 1 | 2026-11-28 18:27 | identidad #34 atacada para pasar por #7 | `182a77a2…` | gana #34, 200/200 | índice 4164931776 |
| 2 | 2026-11-29 09:32 | Alice (#34) atacada para pasar por Bob (#36) | `30e9e54b…` | gana #34, 200/200 | índice 4174860999 |

Ambas pasan las 9 comprobaciones de `seed_pool/verify_inference.py`.
La decisión #2 es la que enseña y audita la presentación.

### Software
- `ui/pitch_app.py`: presentación de 15 diapositivas con la demo; caso
  precalculado desde la decisión #2, auditoría e insider en directo.
- `ui/app.py`: interfaz completa por bloques y demo en tres actos con
  cálculo en vivo.
- Auditor independiente de semillas (`seed_pool/verify_seed.py`) y de
  decisiones (`seed_pool/verify_inference.py`).
- Curva de coste de falsificación (`spoofing_cost/`).
- Tests con pytest en `tests/`.

## Parámetros de la defensa en la demo
- Modelo: FaceNet (`vggface2`, preentrenado) + cabeza lineal entrenada con
  `torch.manual_seed(0)` sobre AT&T/ORL Faces (40 identidades). Huella del
  modelo registrado: `eb5a80b009cca416…`.
- Ataque: PGD dirigido, ε = 0,02.
- Smoothing: σ = 0,045, 200 copias, ruido de HMAC-DRBG (NIST SP 800-90A)
  con Box-Muller.

## Límites conocidos (decirlos siempre)
1. **A 8 qubits el XEB se falsifica** en milisegundos con un portátil. La
   parte cuántica es hoy un indicio auditable, no una prueba. Por eso la
   semilla se sella antes y se mezcla con drand y Bitcoin (D23–D24).
   Umbral medido: unos 50–60 qubits con conectividad en rejilla
   (`spoofing_cost/`). Heron (heavy-hex) no llega por los SWAP.
2. **Quien tiene la clave de la reserva puede leer semillas antes de
   usarlas** y preparar un ataque a medida. La auditoría no lo detecta;
   se mitiga separando funciones. Por eso se dice "cualquier trampa se
   detecta", nunca "es imposible manipularlo".
3. **La defensa no protege siempre**: con estos parámetros, entre la mitad
   y tres cuartas partes de las veces (`demo_examples/`). El ataque es
   unas diez veces mayor que el radio certificado.
4. **No mejora numéricamente** la defensa frente a un buen CSPRNG; aporta
   auditabilidad (D7, D17).
5. DP-SGD está diseñado pero **no implementado** (D13).

## Contexto externo verificado (29 nov 2026)
- Quantinuum y JPMorganChase certificaron 71.313 bits con 56 qubits de
  iones atrapados (Nature 640, 343–348, 2025). Detalle y cifras en
  `docs/PITCH.md` → "Fundamentos".
- La cuenta de IBM del proyecto (plan "open") ve solo tres Heron r2; no
  tiene acceso a Nighthawk (rejilla, 120 qubits).

## Qué haría falta para pasar de auditable a certificable
- Hardware con conectividad en rejilla y mejor fidelidad (Nighthawk o
  similar), circuitos de ~50–60 qubits.
- Un reto con plazo de respuesta corto y verificación con supercomputador,
  como en el protocolo de Quantinuum (fuera de alcance, D4).
- El resto de la cadena (sellado, registro, auditoría) ya está construido.
