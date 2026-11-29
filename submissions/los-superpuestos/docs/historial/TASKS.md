# docs/historial/TASKS.md

Backlog agrupado por bloque de docs/ARCHITECTURE.md. Sin estimar todavía —
priorizar orden top-to-bottom dentro de cada bloque.

## Prioridades para el cierre del hackathon (2026-11-28)

Resumen ordenado de lo que queda tras la Sesión 19. El detalle de cada
punto está en su bloque más abajo o en `docs/DECISIONS.md`.

**Bloqueante para la demo**
- [ ] Reconciliar D23+D24 (sellado en TSA + Rekor, commit-reveal) con la
      rama de commit-reveal que prepara otra persona del equipo cuando
      llegue su push.
- [x] Cuenta nueva de IBM y lote nuevo con D23+D24: 30 semillas reales
      con el protocolo completo (ver D24).
- [ ] Decidir si el Bloque 1 se ejecuta en directo contra hardware real o
      se enseña una corrida guardada con su `job_id` (`docs/PITCH.md`).

**Pitch y preguntas**
- [ ] Ampliar la chuleta de preguntas difíciles de `docs/PITCH.md` (hay 3,
      faltan ~12: ¿por qué no basta drand?, ¿qué defendéis si el radio no
      cubre el ataque?, ¿y la suplantación física?, ¿por qué no hay QPU
      en vivo?...).
- [ ] Preparar la lista de `job_id` de la reserva para ofrecérsela al
      jurado de IBM, que sí puede comprobarlos (límite: los `job_id` no
      son públicos).
- [x] Pestaña "Demo" en tres actos (`ui/demo_tab.py`), con la franja del
      recorrido siempre visible, auditoría y manipulación en directo
      dentro de la interfaz. Captura de respaldo en
      `demo_examples/demo_en_vivo.png`.
- [ ] Ensayar con el modo Ensayo de la interfaz (no gasta semillas reales).
      Elegir en Ensayo una foto y un objetivo con los que la defensa
      funcione: el modelo de la interfaz se entrena sin semilla fija y la
      defensa acierta entre la mitad y tres cuartas partes de las veces
      (`demo_examples/`).

**Límites que solo hay que declarar (ya están en los documentos)**
- El radio certificado no cubre el ataque de la demo y el ataque
  adaptativo (EOT) derrota la defensa: lo que funciona en directo es el
  voto empírico.
- Modelo de laboratorio (40 identidades), DP-SGD sin implementar (D13),
  suplantación física fuera de alcance.
- La auditabilidad no impide filtrar la semilla ni bajar sigma: lo cubren
  otras piezas (reserva cifrada) o nada (sigma es configuración).
- A 8-12 qubits el XEB sigue siendo falsificable: D23+D24 limitan el daño
  (falsificar ya no da el control de la semilla), no lo eliminan.
- Frente al operador, la parte cuántica no aporta a esta escala: la
  garantía que queda es la de drand. Frente a terceros sí aporta. Ya
  escrito en `docs/project.md`, `docs/SYSTEM_OVERVIEW.md`, `docs/PITCH.md` y nota en D19.
- La demo es la versión digital del ataque de las gafas, no las gafas
  físicas. Ya corregido en `docs/PITCH.md`, `docs/project.md` y la interfaz.
- La demo en vivo no enseña D23+D24: material de apoyo en
  `seed_pool/ejemplo_auditoria.md` (semilla de simulador, decirlo).

**Opcionales, si sobra tiempo**
- [x] Hueco 2 (D26): cada decisión en modo Real se registra (semilla, foto,
      modelo, ruido, votos) y se publica en Rekor; `verify_inference.py`
      la recalcula desde la semilla revelada. Orden fijo de consumo.
- [x] D26 probado de punta a punta en producción: decisión #1, 9/9
      controles (ver D26). Quedan 19 semillas.
- [ ] Comparar el XEB observado con el predicho por la calibración en los
      65 jobs reales ya registrados (idea de D20, sin gastar cuota).
- [ ] Experimento "semilla conocida": cuánto gana un atacante que conoce
      las copias exactas de ruido frente a EOT-PGD sobre la distribución.
- [x] Curva de coste de falsificación (`spoofing_cost/`): a 8 qubits se
      falsifica en 0,01 s; la cadena 1D no escala; en Heron el 2D no tiene
      punto útil; con rejilla nativa, ~50-64 qubits. Gráfico y salvedades
      en `spoofing_cost/README.md`.
- [ ] Ventana de reto-respuesta en el pipeline (circuito desde una ronda
      fresca de drand + plazo para sellar el resultado): deja la estructura
      lista para cuando el tamaño del circuito lo justifique.
- [ ] Medir latencia y coste de una predicción con smoothing (CPU/GPU)
      para el equipo de negocio: el escenario dice "menos de un segundo".
- [ ] Estimar la min-entropía de los counts guardados (cota con confianza,
      suponiendo tiradas independientes). NIST SP 800-90B no aplica con
      2000 tiradas por job.
- [ ] Cadena de confianza: hash de Bitcoin desde dos exploradores
      (Blockstream y mempool.space) y verificar la firma BLS de drand.
- [ ] Marcar los tests que dependen de servicios externos (drand, TSA,
      Rekor) para poder saltarlos sin conexión.

## Bloque 1 — RCS + XEB sobre hardware IBM

- [x] Elegir tamaño de circuito (qubits/profundidad) que sea simulable
      clásicamente para obtener la distribución ideal. Punto de partida
      para desarrollo: 16 qubits. Profundidad: ver nota en
      `docs/modules/rcs_xeb.md` — con 15-20 capas el XEB de un circuito ideal
      todavía no converge del todo a 1.0, conviene acercarse a 20+ para
      el experimento final.
- [x] Implementar generador de circuitos RCS (capas de puertas de un qubit
      aleatorias + entrelazamiento tipo ajedrez) en Qiskit.
- [x] Implementar cálculo de XEB fidelity (comparar distribución observada
      vs. ideal simulada).
- [ ] Validar el pipeline completo en `AerSimulator` con modelo de ruido
      (a partir de calibración de un backend real, sin gastar cola) —
      todavía no se ha hecho; se saltó directamente a hardware real (ver
      punto siguiente), que ya cubre la validación de facto pero no la
      variante "simulador con ruido calibrado" en sí.
- [x] Confirmar qué backend(s) de IBM da acceso el hackathon. Cuenta
      gratuita del usuario (10 min de ejecución): `ibm_fez`,
      `ibm_kingston`, `ibm_marrakesh`, los tres de 156 qubits
      (generación Heron). Ver `hardware_comparison/README.md`.
- [x] Hacer el backend intercambiable por parámetro (simulador ↔ real).
- [x] Derivar la semilla que decide qué circuito se ejecuta de una fuente
      pública auditable (hash del último bloque de Bitcoin), no de un
      valor elegido a mano — ver `rcs_xeb/public_seed.py` y D11 en
      `docs/DECISIONS.md`.
- [ ] Enviar job en modo batch (Qiskit Runtime Sampler) agrupando muchas
      instancias de circuito — la corrida real hecha hasta ahora usa una
      sola instancia por job (`num_instances=1`), suficiente para el
      resultado documentado, pendiente para un uso más intensivo de cola.
- [x] Capturar `job_id` y marca de tiempo de envío en cada ejecución
      real (`rcs_xeb/experiment.py::CircuitScore`) — sin esto, un XEB
      alto a esta escala de circuito es falsificable sin tocar hardware
      cuántico (D18 en `docs/DECISIONS.md`). Propagado a
      `hardware_comparison/`, `nist_sts_validation/` y `seed_pool/`.
- [x] Política de intentos fijos (no reintentar hasta conseguir N
      semillas buenas) + registro permanente de todos los intentos,
      válidos o no. `seed_pool/generate_pool.py`, D18. Verificado con
      una corrida real (5/5 intentos registrados, 0 validaron contra
      `ibm_kingston`).
- [x] Medir latencia entre fijar la semilla pública del circuito y
      enviar el job — evidencia parcial (no prueba criptográfica) contra
      la falsificación por simulación clásica. 2.96-5.47s medidos.
- [x] Combinar la semilla con una segunda fuente pública independiente
      (drand) — supuestos de seguridad distintos a los de la medición
      cuántica, no caen a la vez (D19 en `docs/DECISIONS.md`).
      `seed_management/drand_beacon.py` + `extra_entropy` en
      `extract_xeb_validated_seed`. Reserva regenerada con el mecanismo
      nuevo: 7/8 intentos fijos validaron (XEB 0.50-0.72).
- [x] Ejecutar corrida real sobre hardware de IBM y guardar resultados.
      Hecho el 2026-09-28: `ibm_marrakesh`, 8 qubits, profundidad 16,
      2000 shots, XEB=0.928, 13.5s de cuota real consumida (de 10 min
      disponibles). Llevada además por todo el pipeline completo
      (ataque + defensa) y comparada contra el mismo circuito exacto en
      `AerSimulator` — ver `hardware_comparison/README.md`, resultado y
      metadata completa en `hardware_comparison/output/`.
- [x] Corregir el orden de revelado en la combinación con drand (D20): D19
      tenía un fallo real, el orden se fijó de forma que drand no pueda
      elegirse tras ver el resultado cuántico. Ver `docs/DECISIONS.md` D20.
- [x] Corregir la metodología de "cuota real" (D21): las cifras citadas
      hasta la Sesión 15 medían tiempo de cola, no tiempo facturado. Ahora
      se lee `job.metrics()['usage']['qpu_charge_time_seconds']` — total
      verificado ~230s de los 600s disponibles (~38%). Ver D21.
- [x] Selección de backend por regla fijada de antemano y aplicada por
      código (D22): `pick_backend_by_layout_calibration()` en
      `rcs_xeb/backend.py` compara el error medio de los acopladores
      físicos que el transpilador asigna a ESE circuito, no el promedio
      del chip. Sustituye la cola más corta (D18) y la selección manual.
      Test en `tests/test_backend.py`.
- [x] Anclaje externo de los counts antes de combinar con drand (D23):
      sello RFC 3161 en dos TSA y ronda de drand fijada por regla
      (primera posterior al sello). Probado en simulador; auditoría con
      `seed_pool/verify_seed.py`.
- [x] D25: el auditor liga cada sello a la raíz de su TSA (un sello
      duplicado y reetiquetado pasaba) y comprueba la hora de envío
      (coherencia con el sello; confirmación en IBM con credenciales).
- [x] Publicar cada compromiso en Rekor antes de drand y comprobar la
      completitud del registro (D24): cierra "abortar a conveniencia".
- [x] Regenerar la reserva de hardware real con el protocolo D23+D24
      (2026-11-28, cuenta nueva): 30/30 validaron, ver D24. Las 5
      semillas sin traza en Rekor se borraron; el modo Real de la
      interfaz solo ofrece semillas de hardware de IBM.
- [ ] Hueco 2: ligar la semilla auditada con el ruido usado en cada
      inferencia (registrar seed_id + hash de la salida del DRBG).
- [ ] Limitación conocida, sin resolver: el snapshot de calibración de IBM
      puede quedar desfasado, así que D22 es la mejor política verificable
      pero no predice el rendimiento (lotes de 20+20: 4/40 validaron en
      `ibm_marrakesh`). Decidir si se investiga o se asume en el pitch.

## Bloque 2 — DRBG y gestión de semillas

- [x] Definir formato de "semilla validada por XEB" (bits + metadata: backend
      usado, XEB score, timestamp). Ver `seed_management/seed_record.py`.
- [x] Extraer la semilla validada por XEB a partir del resultado de `rcs_xeb`
      (filtro de umbral XEB + SHA-512 como extractor de entropía). Ver
      `seed_management/extraction.py`.
- [x] Implementar DRBG (NIST SP 800-90 o equivalente) sembrado con la
      semilla validada por XEB. HMAC_DRBG (SHA-256) en `seed_management/drbg.py`.
- [x] Implementar almacenamiento cifrado de la reserva de semillas. Ver
      `seed_management/store.py` (Fernet).
- [x] Implementar consumo de semilla única + marcado como gastada.
- [x] Tests: verificar que una semilla no se reutiliza nunca. Ver
      `tests/test_seed_management.py`.
- [x] Integrar con la interfaz: nuevo bloque en `ui/app.py` (validar
      semilla desde el resultado del Bloque 1, ver la reserva cifrada,
      consumir una semilla y generar ruido con el DRBG).
- [x] Tests estadísticos NIST STS completos sobre el output expandido del
      DRBG. Corrida real única con el software oficial de NIST (no una
      reimplementación), documentada en `nist_sts_validation/` — 15/15
      tests pasan sobre 100 secuencias de 10⁶ bits, semilla validada por XEB
      real (bloque de Bitcoin #967282). No es una demo en vivo en la
      app, a propósito (ver README de esa carpeta).
- [x] Política de reseed en producción. `seed_management/managed_drbg.py`:
      `ManagedDrbg` envuelve un `HmacDrbg` + `SeedStore` y reseedea
      automáticamente (FIFO por `created_at`) al superar
      `reseed_after_bytes` bytes generados desde la última siembra;
      lanza `SeedStoreExhaustedError` si la reserva se agota. Por bytes
      generados, no por tiempo — el uso real es a demanda y a ráfagas,
      ver justificación en el docstring del módulo. Tests en
      `tests/test_seed_management.py`. Sin enganchar todavía en
      `ui/app.py` a propósito (la interfaz no es definitiva).
- [x] Reserva real de semillas validadas por XEB para la demo en vivo (no
      depender de red/cola de IBM durante el pitch). 10/10 intentos
      validaron, `ibm_marrakesh`, 8 qubits/profundidad 16, XEB
      0.79-0.89, 77.5s de cuota real. Ver `seed_pool/README.md` y
      `seed_pool/generate_pool.py`. Nota: esa reserva se regeneró después
      (D20-D22); la actual tiene 4 semillas validadas (Sesión 17), no 10.
- [x] Conectar esa reserva a `ui/app.py`: la defensa consume de
      `SeedStore` (`defense_store`) en vez de generar sobre la marcha.
      `ManagedDrbg` sigue sin engancharse en la interfaz, a propósito.
- [ ] Reponer la reserva si hace falta más de 4 semillas para la demo
      (rendimiento actual ~10% de validación por lote, ver D22).

## Bloque 3a — DP-SGD (entrenamiento) — mención, no implementado (ver D13)

- [ ] (fuera de alcance activo para el hackathon) Sustituir el generador
      de ruido interno de una librería de DP-SGD (Opacus/TF Privacy) por
      el DRBG del Bloque 2 — integración incierta con el tiempo
      disponible, y diluiría el storytelling centrado en smoothing. Se
      documenta y se menciona en el pitch como extensión natural del
      mismo pipeline, sin demo funcionando.

## Bloque 3b — Randomized Smoothing (inferencia) — foco de implementación

- [x] Elegir dataset pequeño de rostros para la demo (revisar licencias/
      consentimiento antes de usar cualquier dataset facial). AT&T/ORL
      Faces — ver `docs/modules/dp_smoothing.md`.
- [x] Elegir/entrenar un modelo baseline de reconocimiento facial
      (entrenamiento normal, sin DP-SGD — ver D13, smoothing es una
      técnica de inferencia independiente del método de entrenamiento).
      `FaceIdentityClassifier` en `dp_smoothing/model.py`: extractor
      FaceNet preentrenado (congelado) + cabeza de clasificación
      entrenada. 99.17% de precisión en test.
- [x] Implementar randomized smoothing (Cohen et al.) sobre ese modelo,
      inyectando ruido desde el DRBG del Bloque 2 (en vez de un CSPRNG
      clásico) en cada copia ruidosa de la imagen.
      `dp_smoothing/smoothing.py`: `bytes_to_gaussian_noise` (Box-Muller,
      verificado estadísticamente) + `randomized_smoothing_predict`
      (voto mayoritario entre N copias, batched). Integrado en la
      interfaz: consume una semilla real de la reserva del Bloque 2,
      muestra qué semilla se usó y una copia ruidosa de ejemplo, vota, y
      compara con la predicción sin defensa. Verificado end-to-end:
      recupera la identidad correcta tras un ataque exitoso.
- [x] Reproducir a pequeña escala un ataque adversario dirigido (PGD) —
      mismo mecanismo que Sharif et al. (gafas adversarias), sin la
      parte física. Ver `dp_smoothing/attack.py`: perturba una foto para
      que el modelo la confunda con una identidad objetivo concreta,
      manteniendo la perturbación acotada (norma L-infinito). Integrado
      en la interfaz: seleccionar foto → ver predicción → elegir
      objetivo → atacar → ver que la predicción cambia.
- [x] Calcular el radio de robustez certificado con ruido del DRBG.
      `certify_radius` en `dp_smoothing/smoothing.py`: procedimiento
      CERTIFY de Cohen et al. (2019) — n0 muestras para elegir la clase,
      n muestras independientes para acotar su probabilidad con
      Clopper-Pearson, radio L2 = sigma·Φ⁻¹(pABar). Integrado en la
      interfaz como acción separada (botón "Calcular radio certificado")
      porque tarda ~20-25s con n0=100/n=1000/alpha=0.001 — no cabe en el
      voto rápido en vivo. Ver `docs/modules/dp_smoothing.md` para los
      tiempos medidos y las notas honestas sobre L2 vs. L∞.
- [x] Cerrar (parcialmente) la brecha entre el radio certificado y la
      distancia real del ataque (~11× de diferencia detectada: 0.09 vs
      ~1.0-1.2). `dp_smoothing/robust_training.py`: extractor completo
      descongelado + ruido en entrenamiento + aumentación geométrica +
      micro-batches (GPU). Mejor resultado real: sigma=0.25, radio=0.57
      (6.3× mejora), 86.7% de precisión — techo confirmado empíricamente
      con un barrido completo (más sigma degenera, no ayuda). Se probó a
      conectarlo a la interfaz como modelo "Robusto" seleccionable, pero
      se revirtió a propósito antes del pitch (peor precisión en limpio,
      91% sobre el dataset completo — 36/400 fotos falla sin ataque,
      incluida la que abre la app por defecto; y complejidad innecesaria
      para la demo, que ya es fuerte solo con el voto empírico). Se queda
      **solo documentado**, disponible vía script si hace falta responder
      a una pregunta técnica en profundidad — no en el flujo principal.
      Ver `docs/modules/dp_smoothing.md` para las tres iteraciones probadas,
      la tabla completa del barrido final, y por qué no se persigue
      llegar a radio=1.0 exacto (limitación real de dataset, no de
      ajuste de hiperparámetros — la literatura ya demuestra que la
      técnica escala más con más datos, no hace falta reproducirlo aquí).
- [x] Ataque adaptativo (EOT-PGD) que sí tiene en cuenta la defensa al
      optimizar — el ataque de la demo (`attack.py`) es no adaptativo
      (Athalye et al., ver "Alcance real de la contribución" en
      `docs/project.md`). Nuevo `dp_smoothing/eot_attack.py`. Resultado sobre
      un par (id#0→#5): derrota la defensa con mucha más claridad que el
      no adaptativo (67% de votos hacia la identidad falsa vs. sin
      mayoría clara; CERTIFY deja de abstenerse). Script de comparación
      en `hardware_comparison/eot_attack_comparison.py`, tests en
      `tests/test_eot_attack.py`. **No integrado en la demo en vivo**,
      mismo criterio que el modelo robusto — solo documentado.
- [x] Visual de comparación: predicción atacada sin defensa vs. predicción
      con smoothing activado — ya en `ui/app.py` (muestra la semilla usada,
      la copia ruidosa de ejemplo, el voto y la predicción sin defensa).
- [ ] Pulir ese visual para el pitch si el ensayo lo pide.

## Pitch / storytelling

- [ ] Preparar las 4 imágenes (bosque nublado/soleado, panda, señal de
      stop, gafas) con fuentes citables visibles en la diapositiva.
- [x] Redactar el guion con timing coherente con D13–D22: `docs/PITCH.md`.
- [ ] Ensayar el guion y decidir si el Bloque 1 va en directo contra
      hardware real o con una corrida guardada.
- [ ] Preparar el momento de demo en vivo (circuito corriendo, XEB score,
      ruido derivado, antes/después de smoothing).
- [ ] Preparar respuesta corta para la pregunta esperada "¿esto es
      apócrifo?" sobre la anécdota de los tanques.
- [ ] Preparar respuesta corta para la pregunta esperada "¿por qué no
      mejora el ε/radio numéricamente?" (ver docs/DECISIONS.md D7).

## Interfaz visual (Streamlit) — Bloque 3

- [x] Vista inicial del Bloque 3: contenedor propio, explicación del
      plan completo (dataset → modelo → ataque → defensa), y el dataset
      completo (grid de las 400 fotos, ancha, agrupada por identidad).
      Ver `dp_smoothing/dataset.py::build_identity_grid`.

## Interfaz visual (Streamlit)

- [x] Vista de Bloque 1: circuito generado, histograma de resultados, XEB
      score, barrido de profundidad. Ver `ui/app.py`.
- [x] Sección educativa de la esfera de Bloch (rotaciones interactivas
      rx/ry/rz sobre un qubit, encadenables). Ver `ui/app.py` y el nuevo
      modo `"bloch"` en `rcs_xeb/cli_worker.py`.
- [x] Filtros de color del diagrama del circuito (normal / resaltar solo
      CNOT / resaltar todo menos CNOT), redibujado sin re-simular. Ver
      modo `"circuit_image"` en `rcs_xeb/cli_worker.py`.
- [x] Vista de Bloque 2 (DRBG + semillas): validar semilla, ver reserva
      cifrada, consumir y generar ruido con el DRBG. Ver `ui/app.py`.
- [x] Vista de Bloque 3b (smoothing): dataset, ataque PGD, defensa y radio
      certificado. 3a (DP-SGD) no se implementa (D13).
- [ ] Evaluar si conviene una navegación multipágina (`st.navigation` /
      carpeta `pages/`) según crezca el número de vistas.

## Documentación / repo

- [x] Rellenar `docs/modules/rcs_xeb.md`, `docs/modules/drbg_seeds.md`,
      `docs/modules/dp_smoothing.md` (los tres existen y están rellenos).
- [ ] Revisar si `docs/modules/` refleja D20-D22 (orden con drand, cuota real,
      selección de backend).
- [ ] Mantener `docs/historial/PROGRESS.md` actualizado por sesión de trabajo (última:
      Sesión 19).
- [ ] Añadir nuevas decisiones a `docs/DECISIONS.md` si cambia el diseño
      (última: D22).
