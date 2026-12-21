# docs/modules/drbg_seeds.md

## Estado

Implementación en `../seed_management/` (seed_record.py, extraction.py,
drbg.py, store.py), con tests en `../tests/test_seed_management.py`.
Integrado en la interfaz (Bloque 2 de `../ui/app.py`). Validado además
con una corrida real y completa de la suite NIST SP 800-22 (STS) —
15/15 tests, documentada en `../nist_sts_validation/` (no es una demo
en vivo en la app, ver el README de esa carpeta). Ver Bloque 2 de
`docs/ARCHITECTURE.md` para el diseño completo y `docs/historial/TASKS.md` para el
backlog.

`SeedStore` validada además con datos reales, no solo con tests: la
reserva local (`seed_management/.seed_store/`) tiene ahora mismo 10
semillas validadas por XEB desde hardware real de IBM (`ibm_marrakesh`, 8
qubits, profundidad 16, XEB 0.79-0.89, 10/10 intentos validaron),
generadas y guardadas por `../seed_pool/generate_pool.py` para
consumirse durante ensayos o la demo en vivo sin depender de red/cola de
IBM en el momento del pitch — ver `../seed_pool/README.md`. Sin conectar
todavía a `ui/app.py` (ver más abajo).

## Responsabilidad de este módulo

Recibir semillas validadas por XEB del módulo `rcs_xeb`, almacenarlas de forma
segura, y exponer un DRBG (generador determinista de bits aleatorios)
sembrado con ellas que expande esa entropía al volumen que necesitan los
módulos de IA (`dp_smoothing`).

**Deliberadamente independiente de Qiskit y de `rcs_xeb`** (ver
AGENTS.md: "el DRBG del Bloque 2 debe poder probarse de forma
completamente independiente de los experimentos... del Bloque 1"): toda
la interfaz de entrada de `extraction.py` son datos planos (`dict` de
counts, floats, strings), nunca un objeto `QuantumCircuit`.

## Interfaz real (implementada)

- `seed_record.XebValidatedSeed`: dataclass con `id`, `bits` (512 bits,
  `bytes`), `xeb_score`, `num_qubits`, `depth`, `backend_name`,
  `circuit_seed_source` ("manual"/"public" — la fuente de la *semilla del
  circuito* del Bloque 1, no confundir con esto), `created_at`,
  `consumed`, `consumed_at`, `extra_entropy_sources` (lista de etiquetas
  como `"drand:round=123"` — vacía si la semilla no combina otras
  fuentes, ver D19 en `docs/DECISIONS.md`).
- `extraction.extract_xeb_validated_seed(counts, xeb_score, num_qubits,
  depth, backend_name, circuit_seed_source, min_xeb=0.5, max_xeb=1.5,
  extra_entropy=b"", extra_entropy_sources=None) -> XebValidatedSeed`:
  rechaza (`SeedExtractionError`) si el XEB score queda fuera de rango.
  Si pasa, serializa todos los `(bitstring, nº de veces observado)` de
  forma determinista, le concatena `extra_entropy` (vacío por defecto),
  y aplica SHA-512 — un extractor de entropía tipo "conditioning
  function" (NIST SP 800-90B): los bitstrings crudos no son
  perfectamente uniformes (más aún con ruido de hardware real), así que
  no se usan directamente como semilla. `extra_entropy` permite combinar
  la medición cuántica con otras fuentes independientes (D19) — nunca
  cambia el comportamiento de una llamada que no lo use.
- `drand_beacon.fetch_latest_drand_round(timeout=10.0) -> DrandRound`:
  ronda pública de drand (League of Entropy), vía su API HTTP pública —
  mismo patrón que `public_seed.get_public_seed` para Bitcoin (nunca
  cae en silencio a un valor arbitrario si falla). No verifica la firma
  BLS de la ronda contra la clave pública de drand — mismo nivel de
  confianza que ya acepta este proyecto para el hash de Bitcoin.
- `drbg.HmacDrbg(entropy, personalization=b"")`: HMAC_DRBG con SHA-256
  (NIST SP 800-90A §10.1.2). `.generate(num_bytes)` devuelve bits
  pseudoaleatorios, avanzando el estado interno en cada llamada (nunca
  repite salida); `.reseed(entropy)` re-siembra.
- `store.SeedStore(storage_dir, fernet_key)`: reserva cifrada
  (`cryptography.fernet`) en disco. `.save(seed)`, `.consume(seed_id) ->
  bytes` (falla con `SeedAlreadyConsumedError` si ya se consumió — nunca
  se reutiliza), `.list_metadata()` (sin los bits, para mostrar en la
  interfaz).
- `store.load_master_key()`: clave desde `SEED_STORE_KEY` (env var,
  producción) o un archivo local `.seed_store_key` auto-generado (solo
  desarrollo — en `.gitignore`).
- `managed_drbg.ManagedDrbg(drbg, store, reseed_after_bytes=10_000_000)`:
  política de reseed en producción. Envuelve un `HmacDrbg` ya sembrado +
  la `SeedStore`, y reseedea automáticamente con la semilla validada por XEB
  sin consumir más antigua de la reserva (FIFO por `created_at`) cada
  vez que `.generate()` acumula `reseed_after_bytes` bytes desde la
  última siembra — el chequeo es perezoso (se evalúa al principio de
  `generate()`, así que el reseed real ocurre en la primera llamada
  *después* de cruzar el umbral, no a mitad de la que lo cruza). Lanza
  `SeedStoreExhaustedError` si no queda ninguna semilla sin consumir
  cuando toca reseedar. El umbral es un valor elegido a mano (10 MB por
  defecto), no derivado del tamaño de imagen de ningún modelo concreto —
  deliberadamente independiente de `dp_smoothing`, mismo criterio que el
  resto de este módulo. Tests en `../tests/test_seed_management.py`.

## Reglas no negociables (ver AGENTS.md)

- Cifrado en reposo de la reserva de semillas. ✅ implementado.
- Consumo de una sola vez por semilla, con marcado explícito de "gastada". ✅ implementado.
- Reseed periódico del DRBG (no usar una única semilla indefinidamente). ✅ implementado — `ManagedDrbg` (`managed_drbg.py`) reseedea automáticamente tras `reseed_after_bytes` bytes generados, consumiendo una nueva semilla de la reserva.

## Decisiones de diseño relevantes

- D5: se reservan semillas validadas por XEB (cientos de bits), no ruido
  masivo — la randomness por RCS es demasiado cara por bit para el
  volumen que necesita un experimento de DP-SGD/smoothing.
- D12 (ver docs/DECISIONS.md): HMAC-DRBG implementado directamente en vez de
  depender de una librería de terceros — no hay una implementación NIST
  SP 800-90A madura y ampliamente usada en PyPI, y el algoritmo es corto
  y muy bien especificado.

## Compromiso sellado antes de drand y auditoría (D23)

- `timestamp_commit.py`: compromiso canónico de los counts (con sal) y
  sellado/verificación RFC 3161 en dos TSA, vía `openssl ts`.
- `drand_beacon.py`: `first_round_after` (ronda fijada por regla a partir
  de la hora del sello) y `wait_for_drand_round`.
- `audit.py`: `build_audit_record` y `verify_audit_record`.
- `rekor_log.py` (D24): firma y publica cada compromiso en Rekor antes de
  drand, verifica entradas y lista las de la clave del proyecto;
  `audit.audit_completeness` exige que todas estén en el registro.
- `XebValidatedSeed.audit_record` guarda lo necesario para auditar;
  `SeedStore.export_audit` solo lo exporta si la semilla ya se consumió.

## Notas de implementación pendientes

- `ManagedDrbg` todavía no está enganchado en `ui/app.py` (que hoy crea
  un `HmacDrbg` nuevo por acción, consumiendo una semilla distinta cada
  vez — suficiente para la demo interactiva, pero no representa el
  patrón de una `ManagedDrbg` de larga vida en un servicio real).
  Deliberadamente no se ha tocado la interfaz para esto: no es
  definitiva todavía.
- El rango de aceptación XEB `[0.5, 1.5]` (en `extraction.py`) es un
  primer valor razonable dado lo observado empíricamente en `rcs_xeb`
  (converge a 1.0 con suficiente profundidad) — no está validado contra
  literatura de umbrales XEB en producción.
