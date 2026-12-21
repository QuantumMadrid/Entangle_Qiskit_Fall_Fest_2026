# CLAUDE.md

Contexto raíz para cualquier instancia de Claude (Code/Cowork) que trabaje
en este repositorio. Léeme primero.

## Qué es este proyecto

Ver `docs/SYSTEM_OVERVIEW.md` para el resumen narrativo completo. En una frase:
proyecto de hackathon de IBM que usa randomness auditable (RCS + XEB en
hardware superconductor de IBM) como fuente de ruido para DP-SGD
(entrenamiento) y randomized smoothing (inferencia) sobre un modelo de
reconocimiento facial, con la tesis de que la aleatoriedad auditable
cierra una asunción de confianza (predictibilidad/manipulación del
generador) que un generador clásico no puede demostrar por sí mismo.

## Documentos y en qué orden leerlos

Toda la documentación está en `docs/`. Su índice, `docs/README.md`, mapea
preguntas frecuentes al documento que las responde: empieza por ahí si
buscas algo concreto.

0. `README.md` — qué es, puesta en marcha, presentación, auditoría y mapa
   del repo; qué no está en el repo a propósito.
1. `docs/ESTADO.md` — estado actual con cifras, identificadores públicos y
   límites. Si algo del historial lo contradice, manda este.
2. `docs/SYSTEM_OVERVIEW.md` — narrativa completa, tesis, caso de uso, qué
   está explícitamente fuera de alcance.
3. `docs/ARCHITECTURE.md` — pipeline técnico completo, los 3 bloques.
   `docs/FLUJO.md` — diagrama mermaid del flujo de punta a punta (D18-D26).
4. `docs/DECISIONS.md` — por qué se descartaron las alternativas (leer antes
   de proponer un cambio de dirección — puede que ya se haya evaluado y
   descartado con un motivo concreto).
5. `docs/modules/` — un fichero por componente técnico: `rcs_xeb.md`,
   `drbg_seeds.md`, `auditoria.md` (D23-D26), `dp_smoothing.md`,
   `presentacion.md`.
6. `docs/PITCH.md` — guion del pitch y banco de preguntas ("Fundamentos").
7. `docs/GLOSARIO.md` — términos y siglas.
8. `docs/historial/` — `docs/historial/TASKS.md` (backlog), `docs/historial/PROGRESS.md` (log de
   sesiones) y `docs/historial/REVISION_EXTERNA.md`. Registro interno: puede contener
   planes superados.

Convención: en el texto, las rutas son relativas a la raíz del repo.

## Restricciones a respetar siempre

Plazo real: el proyecto se ha desarrollado durante varias semanas antes
del hackathon (Qiskit Fall Fest 2026, 42 Madrid, 27–29 nov 2026), no en 24–48h. Por eso no
hay que descartar trabajo solo por "no cabe en un hackathon"; lo que sí
sigue vigente son las restricciones de diseño y de acceso a hardware.
Toda propuesta de implementación debe respetar:

- El acceso a hardware real de IBM es limitado y compartido con otros
  equipos — cualquier código nuevo debe poder ejecutarse contra
  `AerSimulator` con modelo de ruido sin tocar la cola real (ver D6 en
  docs/DECISIONS.md).
- No proponer replicar el protocolo completo de Certified Randomness
  (Nature 2025) — es inviable sin verificación por supercomputador. Usar
  XEB (ver D4).
- No proponer generar/almacenar grandes volúmenes de ruido cuántico en
  bruto — validar semillas por XEB, expandir con DRBG (ver D5).
- No implementar DP-SGD (Bloque 3a) — se queda como diseño/mención en el
  pitch, sin demo. El foco de implementación de IA es exclusivamente
  randomized smoothing (Bloque 3b), ver D13.

## Cosas que NO hay que reintroducir (ya evaluadas y descartadas)

Ver `docs/DECISIONS.md` completo, pero en resumen: nada de minimización de AFDs/
regex, nada de coche autónomo, nada de MusicStocks, nada de DP aplicado
solo a estadísticas agregadas post-hoc (tiene que tocar el modelo de IA
directamente vía DP-SGD).

## Framing que hay que mantener en cualquier texto/código orientado a pitch

La randomness auditable NO mejora numéricamente las garantías de DP o
smoothing frente a un buen CSPRNG. Aporta auditabilidad frente a
manipulación del generador. No sobre-prometer esto en comentarios, READMEs
ni mensajes de commit orientados a la demo.
