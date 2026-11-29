# Sellado, registro de decisiones y auditoría (D23–D26)

Cómo se garantiza que el azar no se eligió a conveniencia y que cada
decisión de la defensa se puede recalcular desde fuera. Complementa a
`docs/modules/drbg_seeds.md` (cómo se forma la semilla) y al diagrama de
`docs/FLUJO.md`.

## Ciclo de vida de una semilla

1. **Circuito.** El hash de un bloque de Bitcoin elige un circuito RCS de
   8 qubits y profundidad 16 (`rcs_xeb/public_seed.py`).
2. **Ejecución.** Se envía a un backend Heron de IBM elegido por la
   calibración de su layout (D22). Se guardan los counts y el `job_id`.
3. **Compromiso.** SHA-256 del JSON canónico con counts, `job_id` y una
   sal (`seed_management/timestamp_commit.py`: `commitment_payload`,
   `commitment_digest`).
4. **Sellado en dos TSA** (RFC 3161): FreeTSA y DigiCert. Cada token se
   verifica solo contra la raíz fijada de su TSA en `seed_management/tsa_certs/`
   (D23, D25).
5. **Publicación en Rekor** de producción (entrada `hashedrekord`, firmada
   con la clave ECDSA P-256 del proyecto; pública en
   `seed_management/rekor_public_key.pem`). Se verifica la marca de
   tiempo firmada de Rekor (D24).
6. **drand.** Se espera a la primera ronda cuya hora programada es
   posterior al sello más tardío + 2 s (`seed_management/drand_beacon.py`).
7. **Semilla** = SHA-512(counts ‖ drand ‖ hash de Bitcoin), guardada
   cifrada y secreta hasta su consumo (`seed_management/store.py`).
8. **Consumo.** Una sola vez, en orden de generación (FIFO). Solo entonces
   se puede exportar su auditoría (`SeedStore.export_audit`).

Como el compromiso queda sellado antes de que exista la ronda de drand,
ni siquiera quien fabricara los counts podría elegir la semilla final.
Como cada intento queda en Rekor, abortar un intento "malo" para
repetirlo también se ve (comprobación de completitud, D24).

## Registro de cada decisión (D26)

Cada vez que la defensa decide con una semilla real,
`seed_management/inference_log.py` (`build_record`, `log_inference`)
guarda en `seed_pool/inference_log.json`:

| Campo | Qué es |
|---|---|
| `sequence` | Número de decisión. |
| `seed_id`, `seed_commitment_sha256` | Semilla usada y su compromiso. |
| `model_sha256` | Huella de todos los pesos del modelo (cabeza en `seed_pool/inference_models/`). |
| `input_sha256` | Hash de la foto evaluada (guardada en `seed_pool/inference_inputs/`). |
| `sigma`, `num_samples` | Parámetros del smoothing. |
| `noise_sha256`, `noise_num_bytes` | Hash de exactamente los bytes del DRBG que se usaron (`HashingDrbg`). |
| `votes_per_label`, `winning_label` | Votos y ganador. |
| `decided_at` | Hora de la decisión. |

El hash del registro (`record_sha256`) se publica en Rekor en el momento.
Si Rekor no responde, la decisión no se bloquea: queda marcada como no
publicada (`publish_error`).

## Qué comprueba cada auditoría

### `seed_pool/verify_seed.py` (una semilla, `seed_management/audit.py`)
Compromiso recalculado; dos TSA distintas, cada una con su raíz; entrada
de Rekor y su firma; drand posterior a todos los sellos; valor de drand;
hash del bloque de Bitcoin; semilla recalculada; XEB recalculado desde el
circuito; y, con credenciales de IBM, que el job existe, en ese backend,
creado a la hora declarada y con esos counts.

### `seed_pool/verify_inference.py` (una decisión, `seed_management/inference_audit.py`)
| Comprobación | En lenguaje llano (como sale en la presentación) |
|---|---|
| registro íntegro | El registro es coherente consigo mismo |
| registro publicado en Rekor al decidir | Se publicó en un registro público en el momento de decidir |
| auditoría de la semilla | El azar salió del ordenador cuántico de IBM y se selló antes de usarse |
| semilla = la del registro | Se usó la semilla declarada |
| siguiente semilla en orden | Nadie eligió qué semilla usar |
| modelo = el registrado | Mismo modelo de IA |
| foto = la registrada | Misma foto |
| ruido = el derivado de la semilla | El azar usado sale de esa semilla |
| decisión recalculada = la publicada | Recalculándolo desde fuera, sale la misma decisión |

```bash
python seed_pool/verify_inference.py --sequence 2        # una decisión
python seed_pool/verify_inference.py --last --offline    # sin red
python seed_pool/verify_inference.py --json --entry-file X.json   # la usa la interfaz
python seed_pool/verify_seed.py seed_pool/auditorias/<seed_id>.json
python seed_pool/verify_seed.py --completeness seed_pool/generation_log.json
```

Ejemplo comentado de una auditoría real: `seed_pool/ejemplo_auditoria.md`.

## Qué detecta y qué no

**Detecta:** cambiar el resultado o los votos de una decisión (aunque se
recalcule el hash del registro), usar otro ruido distinto al de la
semilla, usar otra semilla o saltarse el orden, cambiar el modelo o la
foto, publicar tarde, fabricar o reetiquetar sellos de TSA, declarar una
hora de envío a IBM falsa, y abortar intentos de generación sin dejar
rastro. La presentación simula tres de estas trampas en directo.

**No detecta:** que quien tiene la clave de la reserva lea una semilla
aún no usada y prepare un ataque a medida antes de que se use. Se mitiga
separando funciones (quien opera la reserva no opera el modelo). A 8
qubits tampoco prueba que los counts no se simularan: eso requiere la
escala de `spoofing_cost/`.

## Tests
`tests/test_timestamp_commit.py`, `tests/test_rekor_log.py` (con un Rekor
falso de `tests/conftest.py`), `tests/test_inference_log.py`.
