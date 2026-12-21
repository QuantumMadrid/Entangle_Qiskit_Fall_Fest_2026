# Índice de la documentación

Mapa para encontrar rápido la respuesta a cualquier pregunta sobre el
proyecto, pensado tanto para personas como para agentes de IA.

**Convención de rutas:** en el texto de todos los documentos, las rutas
entre comillas invertidas (`docs/DECISIONS.md`, `seed_management/audit.py`)
son relativas a la **raíz del repositorio**. Las decisiones de diseño se
citan como D1…D26 y están todas en [`docs/DECISIONS.md`](DECISIONS.md).

## Por dónde empezar

| Si quieres… | Lee |
|---|---|
| Entender el proyecto en dos minutos | [`README.md`](../README.md) |
| Saber qué está hecho hoy, con cifras | [`docs/ESTADO.md`](ESTADO.md) |
| La narrativa completa, la tesis y lo que queda fuera | [`docs/SYSTEM_OVERVIEW.md`](SYSTEM_OVERVIEW.md) |
| Una descripción objetiva, sin opiniones | [`docs/project.md`](project.md) |
| Entender un término (XEB, TSA, Rekor, drand…) | [`docs/GLOSARIO.md`](GLOSARIO.md) |

## Preguntas frecuentes → documento

### Qué es y por qué
| Pregunta | Dónde está la respuesta |
|---|---|
| ¿Qué problema resuelve? | [`docs/SYSTEM_OVERVIEW.md`](SYSTEM_OVERVIEW.md) "La tesis"; [`docs/PITCH.md`](PITCH.md) guion, bloques 1:25–2:00 |
| ¿Por qué cuántica y no un buen generador clásico? | [`docs/PITCH.md`](PITCH.md) → "Fundamentos", pregunta 1; D7 |
| ¿Mejora la defensa? | No, la hace auditable: D7, D17; [`docs/PITCH.md`](PITCH.md) → "¿Por qué no mejora el radio ni el ε?" |
| ¿Por qué RCS + XEB y no otra fuente cuántica? | [`docs/PITCH.md`](PITCH.md) → "Fundamentos", pregunta 2; D4, D10, D11 |
| ¿En qué se diferencia de CURBy (NIST) y de Quantinuum/JPMorganChase? | [`docs/PITCH.md`](PITCH.md) → "Fundamentos", preguntas 3 y 4, y "¿Por qué no usáis CURBy?" |
| ¿Qué hace IBM en este campo? ¿Hay Nighthawk en la cuenta? | [`docs/PITCH.md`](PITCH.md) → "Fundamentos", preguntas 4 y 5 |
| ¿Por qué hace falta conectividad en rejilla? | [`docs/PITCH.md`](PITCH.md) → "Fundamentos", preguntas 6 y 7; `spoofing_cost/README.md` |
| ¿Por qué reconocimiento facial y no otro dominio? | D1, D2, D8 |
| ¿Por qué no DP-SGD? | D3, D13 |

### Cómo funciona
| Pregunta | Dónde está la respuesta |
|---|---|
| El pipeline de punta a punta | [`docs/ARCHITECTURE.md`](ARCHITECTURE.md); diagrama en [`docs/FLUJO.md`](FLUJO.md) |
| Cómo se generan los circuitos y se calcula el XEB | [`docs/modules/rcs_xeb.md`](modules/rcs_xeb.md) |
| Cómo se forma la semilla (counts ‖ drand ‖ Bitcoin) y por qué en ese orden | D19, D20; [`docs/modules/drbg_seeds.md`](modules/drbg_seeds.md) |
| Cómo se sella antes de usarse (TSA, Rekor) | D23, D24, D25; [`docs/modules/auditoria.md`](modules/auditoria.md) |
| Cómo se registra y se audita cada decisión de la defensa | D26; [`docs/modules/auditoria.md`](modules/auditoria.md) |
| Cómo se expande la semilla (HMAC-DRBG) | D5, D12; [`docs/modules/drbg_seeds.md`](modules/drbg_seeds.md) |
| Cómo funcionan el modelo, el ataque y el smoothing | [`docs/modules/dp_smoothing.md`](modules/dp_smoothing.md) |
| Por qué la defensa falla a veces | `demo_examples/README.md` → "Por qué falla la defensa" |
| Cómo se elige el backend de IBM | D22 |
| Cuántos intentos se hacen y por qué no se reintenta | D18 |

### Cómo se usa
| Pregunta | Dónde está la respuesta |
|---|---|
| Instalar y arrancar | [`README.md`](../README.md) → "Puesta en marcha" |
| La presentación (diapositivas + demo) | [`docs/modules/presentacion.md`](modules/presentacion.md) |
| Auditar una semilla o una decisión | [`docs/modules/auditoria.md`](modules/auditoria.md); `seed_pool/ejemplo_auditoria.md` |
| Generar semillas nuevas en IBM | `seed_pool/README.md`; `seed_pool/generate_pool.py` |
| Usar IBM real sin gastar cuota | D6, D15, D21 |

### Límites y honestidad
| Pregunta | Dónde está la respuesta |
|---|---|
| ¿Se puede falsificar el XEB a 8 qubits? | Sí: `spoofing_cost/README.md`; [`docs/PITCH.md`](PITCH.md) "A 8 qubits…" |
| ¿Puede un insider manipularlo sin que se note? | [`docs/modules/auditoria.md`](modules/auditoria.md) → "Qué detecta y qué no" |
| Límites conocidos y qué queda pendiente | [`docs/ESTADO.md`](ESTADO.md) → "Límites"; [`docs/historial/TASKS.md`](historial/TASKS.md) |
| Qué dijeron las revisiones externas | [`docs/historial/REVISION_EXTERNA.md`](historial/REVISION_EXTERNA.md) |
| Imágenes de terceros y sus licencias | D16; `ui/assets/ATTRIBUTIONS.md` |

## Todos los documentos

| Documento | Contenido |
|---|---|
| [`docs/ESTADO.md`](ESTADO.md) | Foto del estado a fecha de entrega: qué hay, cifras, identificadores públicos, límites. |
| [`docs/GLOSARIO.md`](GLOSARIO.md) | Definiciones de todos los términos técnicos y siglas. |
| [`docs/SYSTEM_OVERVIEW.md`](SYSTEM_OVERVIEW.md) | Narrativa, tesis, caso de uso, alcance y dónde reside el valor. |
| [`docs/project.md`](project.md) | Descripción objetiva y detallada del proyecto. |
| [`docs/ARCHITECTURE.md`](ARCHITECTURE.md) | Pipeline técnico y diseño de cada bloque. |
| [`docs/FLUJO.md`](FLUJO.md) | Diagrama mermaid del flujo completo (D18–D26). |
| [`docs/DECISIONS.md`](DECISIONS.md) | D1–D26: cada decisión, la alternativa descartada y el motivo. |
| [`docs/PITCH.md`](PITCH.md) | Guion del pitch, demo y banco de preguntas y respuestas ("Fundamentos"). |
| [`docs/modules/rcs_xeb.md`](modules/rcs_xeb.md) | Bloque 1: RCS, XEB, backends. |
| [`docs/modules/drbg_seeds.md`](modules/drbg_seeds.md) | Bloque 2: semilla, DRBG, reserva cifrada. |
| [`docs/modules/auditoria.md`](modules/auditoria.md) | Sellado, registro de decisiones y auditoría (D23–D26). |
| [`docs/modules/dp_smoothing.md`](modules/dp_smoothing.md) | Bloque 3b: modelo, ataques, randomized smoothing. |
| [`docs/modules/presentacion.md`](modules/presentacion.md) | La app de presentación y su precálculo. |
| [`docs/historial/PROGRESS.md`](historial/PROGRESS.md) | Log de sesiones de desarrollo (lo más reciente arriba). |
| [`docs/historial/TASKS.md`](historial/TASKS.md) | Backlog y tareas pendientes. |
| [`docs/historial/REVISION_EXTERNA.md`](historial/REVISION_EXTERNA.md) | Dos revisiones externas del proyecto y la respuesta a cada punto. |

READMEs de carpeta con detalle propio: `seed_pool/README.md`,
`seed_pool/ejemplo_auditoria.md`, `spoofing_cost/README.md`,
`demo_examples/README.md`, `hardware_comparison/README.md`,
`nist_sts_validation/README.md`, `pitch_demo/README.md`,
`ui/assets/ATTRIBUTIONS.md`.

`docs/historial/` es el registro interno del desarrollo: útil para saber
por qué algo es como es, pero puede contener planes ya superados. Ante
una contradicción, manda lo que diga `docs/DECISIONS.md` (la decisión más
reciente) y `ESTADO.md`.
