# QK-Dream-Team · Comunicación segura con QKD de extremo a extremo

**Entangle · Qiskit Fall Fest 2026 · UPM**

Construimos un **nodo QKD de tres capas**. Envía un mensaje de Alice (Nodo A) a Bob (Nodo B) cifrado con claves generadas mediante **BB84**, entregadas a través del estándar **ETSI GS QKD 014** y usadas con **AES-256-GCM**. El ataque del espía se modela y valida con **Qiskit**, y el canal se ejecuta en **hardware real de IBM Quantum**.

> La idea central: si alguien escucha el canal cuántico, el QBER se dispara, el protocolo **aborta** y no se envía nada. La clave nunca viaja por la red; solo su identificador (`key_ID`).

Todo el código está en [`code/QuantumMadrid-Hackathon-Qiskit-Fall-Fest-2026-QKD/`](code/QuantumMadrid-Hackathon-Qiskit-Fall-Fest-2026-QKD/) (en adelante, `<code>`).

---

## Equipo

| Nombre | Rol |
|---|---|
| _(rellenar)_ | Capa 1 · Aplicación (MPC, réplica) |
| _(rellenar)_ | Capa 2 · Integración (ETSI 014, AES-GCM, mTLS) |
| _(rellenar)_ | Capa 3 · Física (BB84, Qiskit / IBM) |

---

## Arquitectura

Cada capa la desarrolla un equipo distinto. Las capas solo se comunican mediante contratos definidos en `qnode/contracts/`, y `import-linter` lo verifica.

```mermaid
flowchart LR
    subgraph A["Nodo A · Alice"]
        A1["Capa 1 · Aplicación<br/>MPC · réplica"] --> A2["Capa 2 · Integración<br/>ETSI 014 · AES-256-GCM"]
        A2 --> KA["KME A"]
    end
    subgraph B["Nodo B · Bob"]
        KB["KME B"] --> B2["Capa 2 · Integración<br/>ETSI 014 · AES-256-GCM"]
        B2 --> B1["Capa 1 · Aplicación"]
    end
    Q["Capa 3 · Física<br/>BB84 (Qiskit / IBM)"] -- "misma clave + key_ID" --> KA
    Q -- "misma clave + key_ID" --> KB
    A2 == "Canal clásico: key_ID + nonce + criptograma" ==> B2
```

| Capa | Qué hace | Tecnología |
|---|---|---|
| **1 · Aplicación** | Prepara y recibe los datos de negocio: réplica de copias de seguridad entre CPD y co-firma MPC 2-de-2 (secret sharing aditivo y de Shamir). Nunca ve claves | Python |
| **2 · Integración** | Pide claves al KME con **ETSI GS QKD 014** (`enc_keys` / `dec_keys`) y cifra con **AES-256-GCM**, autenticando la cabecera. Anti-replay y canal entre nodos con **mTLS (TLS 1.3)** y revocación de certificados | FastAPI, httpx, cryptography |
| **3 · Física** | **BB84**: QRNG, canal cuántico con espía opcional, sifting, QBER con cotas de clave finita, reconciliación (Cascade o Hamming) y amplificación de privacidad (Toeplitz). Valida el ataque de Eve con **Qiskit** y lo ejecuta en un **QPU de IBM** | NumPy, SciPy, Qiskit, qiskit-ibm-runtime |

Detalle completo (contratos, diagramas de secuencia y riesgos): [`<code>/docs/architecture/README.md`](code/QuantumMadrid-Hackathon-Qiskit-Fall-Fest-2026-QKD/docs/architecture/README.md)

---

## Flujo de ejecución

Lo que ocurre al ejecutar la demo (`python -m qnode.main --mode bb84`):

| # | Capa | Paso | Canal |
|---|---|---|---|
| 1 | Física | Alice y Bob obtienen bits y bases aleatorios del **QRNG** | — |
| 2 | Física | Alice envía los qubits y Bob los mide en su base. Si se activa el espía, Eve intercepta y reenvía | Cuántico |
| 3 | Física | Comparan bases (**sifting**) y revelan una muestra para estimar el **QBER** de cada base. **Si la cota superior supera el 8 %, se aborta** | Clásico |
| 4 | Física | **Reconciliación** de errores y **amplificación de privacidad** (hash de Toeplitz). Resultado: unas 25-35 claves idénticas de 256 bits por lote | Clásico |
| 5 | Física → KME | Las claves se depositan en el KME de Alice y en el de Bob con el **mismo `key_ID`** | — |
| 6 | Aplicación → Integración (A) | Alice entrega su mensaje | — |
| 7 | Integración (A) | `GET /api/v1/keys/{SAE_B}/enc_keys` (**ETSI 014**): el KME devuelve una clave y su `key_ID` | HTTP |
| 8 | Integración (A) | Cifra con **AES-256-GCM** (el `key_ID` va autenticado) | — |
| 9 | Integración A → B | Envía `{key_ID, nonce, ciphertext}`. **La clave nunca viaja** | Clásico |
| 10 | Integración (B) | `GET /api/v1/keys/{SAE_A}/dec_keys?key_ID=…` (**ETSI 014**): recupera la misma clave, que no se puede volver a pedir | HTTP |
| 11 | Integración (B) | Descifra y verifica la integridad (el tag de GCM falla si algo se manipuló) | — |
| 12 | Integración → Aplicación (B) | Bob recibe exactamente el mensaje de Alice ✅ | — |

---

## Cómo ejecutarlo

Requisitos: **Python ≥ 3.10**.

```bash
cd code/QuantumMadrid-Hackathon-Qiskit-Fall-Fest-2026-QKD
python3 -m venv venv && source venv/bin/activate
pip install -e . -e "./qnode[physical,dev]"
```

| Qué | Comando |
|---|---|
| **Interfaz web para la demo** (escenarios en un clic) | `python -m qnode.ui` → http://127.0.0.1:8000 |
| Demo en terminal: BB84 → KMEs → ETSI 014 → AES-GCM | `python -m qnode.main --mode bb84` |
| Con espía: el protocolo aborta | `python -m qnode.main --mode bb84 --eve` |
| Seguridad de las capas 1-2: mTLS y 7 ataques bloqueados | `python -m qnode.node.demo_capas12` |
| Estudio BB84 + validación Qiskit | `python -m qnode.physical.experiments.bb84_study --qiskit` |
| Ejecución en un **QPU real de IBM** (consume cuota) | `python -m qnode.physical.experiments.bb84_study --qiskit --hardware` |
| Colab con IBM Quantum | [`<code>/qnode/notebooks/BB84_IBM_Colab.ipynb`](code/QuantumMadrid-Hackathon-Qiskit-Fall-Fest-2026-QKD/qnode/notebooks/BB84_IBM_Colab.ipynb) |
| Tests | `cd qnode && python -m pytest -q tests` |

Guía completa, con opciones, credenciales de IBM, salida esperada y problemas frecuentes: [`<code>/qnode/README.md`](code/QuantumMadrid-Hackathon-Qiskit-Fall-Fest-2026-QKD/qnode/README.md)

---

## Resultados

| Prueba | Resultado |
|---|---|
| BB84 con 32 768 qubits y 2 % de ruido | QBER ≈ 2 %; unas 25-35 claves de 256 bits por lote; **claves de Alice y Bob idénticas** |
| BB84 con espía (intercept-resend) | QBER ≈ 25 % → **aborto**; no se genera ninguna clave |
| Ataque óptimo de Eve con un 8 % de QBER | Holevo del circuito Qiskit = **0,402** bits, igual al valor analítico h(0,08) |
| Hardware de IBM (modelo de ruido de `ibm_fez`) | QBER medido ≈ 14,6 % frente al 8 % teórico: el ruido físico se suma al ataque de Eve, y el protocolo abortaría |
| Capa 2 frente a ataques | Bloqueados: cabecera manipulada, reenvío, conexión sin certificado, certificado de otra CA, suplantación, certificado revocado y cliente sin CA |
| Controlador adaptativo de bits de test | 0 bloques inseguros aceptados en 5 simulaciones de 48 bloques |
| Tests automáticos | 56 pasan · 10 pendientes (KME del Equipo 3 por HTTP) |

### Limitaciones
- Es un **modelo de demostración** (`DEMO_ONLY`): fotones individuales ideales y ataque colectivo de Pauli. No es una implementación certificada.
- En la demo principal, el canal cuántico se simula con NumPy, y Alice y Bob se ejecutan en el mismo proceso. El canal mTLS entre nodos reales está en `demo_capas12`. IBM Quantum se usa para caracterizar el canal con el ataque de Eve, no para generar la clave.
- Aún no se ha implementado el despliegue con Docker ni los protocolos OT y ledger.

---

## Estructura

```
code/QuantumMadrid-Hackathon-Qiskit-Fall-Fest-2026-QKD/
├── src/                     # Simulador ETSI GS QKD 014 + QRNG (QuantumMadrid-UPM, reutilizado)
├── qnode/
│   ├── src/qnode/
│   │   ├── contracts/       # Contratos entre capas
│   │   ├── application/     # Capa 1
│   │   ├── integration/     # Capa 2
│   │   ├── physical/        # Capa 3: bb84/, kme/, optimization/, experiments/
│   │   ├── ui/              # Interfaz web de la demo
│   │   └── main.py          # Demo de extremo a extremo
│   ├── notebooks/           # Colab con IBM Quantum
│   ├── tests/
│   └── README.md            # Guía de ejecución
└── docs/architecture/       # Arquitectura, contratos y riesgos
```

---

## Código reutilizado y uso de IA

Lo declaramos, como piden las bases:

- **Código de terceros:** `<code>/src/` es el **simulador ETSI GS QKD 014 y QRNG** proporcionado por QuantumMadrid-UPM ([repositorio original](https://github.com/RafaelJVicente/QuantumMadrid-UPM-Hackathon-Qiskit-Fall-Fest-2025-QKD)). Lo usamos sin modificar: como KME en el modo `sim` y como fuente aleatoria.
- **Bibliotecas:** Qiskit, qiskit-ibm-runtime, NumPy, SciPy, FastAPI, httpx, cryptography, pydantic y uvicorn.
- **Herramientas de IA:** hemos usado **Claude Code (Anthropic)** como asistente para diseñar la arquitectura, escribir y revisar código, hacer tests y redactar la documentación. El análisis de seguridad BB84 de la Capa 3 (ataque de Pauli, cotas de clave finita y controlador adaptativo) parte del código del equipo y se integró y revisó con ayuda de la IA.

## Licencia

Según las bases del evento, el proyecto se publica con licencia abierta **Apache-2.0**. El simulador de `<code>/src/` conserva la licencia y la autoría de sus autores originales.

---

## Agradecimientos

Gracias al grupo **QuantumMadrid-UPM** por el simulador ETSI GS QKD 014 y QRNG sobre el que se ha construido este proyecto, y por la organización del hackathon:

- **Rafael J. Vicente** · rafaelj.vicente@upm.es · Universidad Politécnica de Madrid (UPM)
- **Alberto Sebastian** · aj.sebastian@upm.es · Universidad Politécnica de Madrid (UPM)

Gracias también a **IBM Quantum** por el acceso a sus ordenadores cuánticos, y a la comunidad **Qiskit**.
