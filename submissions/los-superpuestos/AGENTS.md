# AGENTS.md

Convenciones para cualquier agente autónomo (Claude Code u otro) que
implemente tareas de `docs/historial/TASKS.md` en este repositorio.

## Estructura de módulos esperada

Cada bloque de `docs/ARCHITECTURE.md` debe vivir en su propio módulo de código,
espejado por su documento correspondiente en `docs/modules/`:

| Bloque | Módulo de código (sugerido) | Documento |
|---|---|---|
| RCS + XEB sobre IBM | `rcs_xeb/` | `docs/modules/rcs_xeb.md` |
| DRBG + gestión de semillas | `seed_management/` | `docs/modules/drbg_seeds.md` |
| DP-SGD + randomized smoothing | `dp_smoothing/` | `docs/modules/dp_smoothing.md` |
| Sellado, registro y auditoría (D23-D26) | `seed_management/` | `docs/modules/auditoria.md` |
| Presentación y demo | `ui/`, `pitch_demo/` | `docs/modules/presentacion.md` |

No mezclar código de un bloque dentro del módulo de otro — el backend
(simulador/real) del Bloque 1 y el DRBG del Bloque 2 deben poder probarse
de forma completamente independiente de los experimentos de IA del
Bloque 3.

## Antes de escribir código en un bloque

1. Leer el documento correspondiente en `docs/modules/` si ya existe contenido
   (el índice de toda la documentación está en `docs/README.md`).
2. Leer la sección relevante de `docs/ARCHITECTURE.md`.
3. Comprobar `docs/DECISIONS.md` por si el enfoque que se va a implementar ya
   fue evaluado y descartado.
4. Marcar la tarea correspondiente en `docs/historial/TASKS.md` como en progreso.

## Después de completar una tarea

1. Actualizar `docs/modules/<bloque>.md` con lo que realmente se implementó
   (no lo que se planeó — si hubo un cambio de enfoque, anotarlo).
2. Marcar la tarea en `docs/historial/TASKS.md` como hecha.
3. Añadir una entrada nueva al principio de `docs/historial/PROGRESS.md` con lo que se
   cerró en la sesión.
4. Si se tomó una decisión de diseño no trivial (cambio de librería,
   cambio de arquitectura, trade-off nuevo), añadirla a `docs/DECISIONS.md`
   con el mismo formato que las entradas existentes (decisión →
   alternativa descartada → motivo).

## Reglas de seguridad no negociables (no proponer excepciones)

- Cualquier semilla validada por XEB en reposo debe estar cifrada. No
  implementar almacenamiento en claro "para la demo, ya lo arreglamos
  después".
- Una semilla se consume una sola vez. No implementar reutilización de
  semillas aunque simplifique el código de la demo.
- No hardcodear credenciales de IBM Quantum Platform en el código — usar
  variables de entorno o el mecanismo de configuración de Qiskit Runtime.

## Estilo de comunicación en comentarios/commits orientados al pitch

No escribir comentarios ni mensajes de commit que sugieran que la
randomness auditable "mejora" numéricamente las garantías de DP o
smoothing. El framing correcto (ver CLAUDE.md) es: auditabilidad frente a
manipulación del generador, no mejora del bound matemático.
