"""Preparación de una instancia QAOA para hardware IBM (Heron) y su postprocesado.

Estrategia ("ángulos preoptimizados"): los ángulos se optimizan en el simulador y en el
hardware solo se MUESTREA el circuito con esos ángulos. Así cada ejecución real es un único
trabajo de Sampler, sin bucle variacional sobre la cola de IBM.
"""
import json
from pathlib import Path

import numpy as np
from qiskit import qpy
from qiskit.transpiler import generate_preset_pass_manager

from . import config

DIR_HW = config.RESULTS_DIR / "hardware"


# ---------------------------------------------------------------------------
# Instancia
# ---------------------------------------------------------------------------
def podar_poli(poli, max_terminos):
    """Conserva la constante, todos los términos lineales y los `max_terminos` términos de orden
    >= 2 de mayor |coeficiente|. Menos términos = menos puertas de dos qubits en el hardware."""
    lineales = {k: v for k, v in poli.items() if len(k) <= 1}
    altos = sorted(((k, v) for k, v in poli.items() if len(k) >= 2), key=lambda kv: -abs(kv[1]))
    return {**lineales, **dict(altos[:max_terminos])}


def circuito_medible(problema, theta):
    """Circuito de `ProblemaQAOA` con los ángulos fijados y medida de todos los qubits."""
    circ = problema.ansatz.assign_parameters(theta)
    circ.measure_all()
    return circ


def guardar_instancia(nombre, circuito, metadatos):
    """Guarda el circuito lógico (QPY) y los metadatos (JSON) en results/hardware/."""
    DIR_HW.mkdir(parents=True, exist_ok=True)
    with open(DIR_HW / f"{nombre}.qpy", "wb") as fh:
        qpy.dump(circuito, fh)
    with open(DIR_HW / f"{nombre}.json", "w") as fh:
        json.dump(metadatos, fh, indent=1, ensure_ascii=False, default=float)
    return DIR_HW / f"{nombre}.qpy", DIR_HW / f"{nombre}.json"


def cargar_instancia(nombre):
    with open(DIR_HW / f"{nombre}.qpy", "rb") as fh:
        circ = qpy.load(fh)[0]
    return circ, json.load(open(DIR_HW / f"{nombre}.json"))


# ---------------------------------------------------------------------------
# Recursos en un backend
# ---------------------------------------------------------------------------
def backend_simulado(nombre="FakeKingston"):
    """Réplica de un procesador Heron de 156 qubits (topología, puertas y errores calibrados)."""
    from qiskit_ibm_runtime import fake_provider

    return getattr(fake_provider, nombre)()


def transpilar(circuito, backend, nivel=3, semilla=config.SEMILLA):
    pm = generate_preset_pass_manager(optimization_level=nivel, backend=backend,
                                      seed_transpiler=semilla)
    return pm.run(circuito)


def errores_medianos(backend):
    """Errores medianos de puertas de 1 y 2 qubits y de lectura, del Target del backend."""
    t = backend.target

    def mediana(op):
        if op not in t.operation_names:
            return np.nan
        vals = [p.error for p in t[op].values() if p is not None and p.error is not None]
        return float(np.median(vals)) if vals else np.nan

    dos = [op for op in ("cz", "ecr", "cx") if op in t.operation_names][0]
    return dict(puerta_2q=dos, e_2q=mediana(dos), e_1q=mediana("sx"), e_lectura=mediana("measure"))


def recursos(circ_isa, backend):
    """Puertas, profundidad y una estimación grosera de la probabilidad de que no ocurra
    ningún error: (1-e2)^N2 (1-e1)^N1 (1-er)^Nmed. Es una cota orientativa, no una predicción."""
    err = errores_medianos(backend)
    ops = circ_isa.count_ops()
    n2 = ops.get(err["puerta_2q"], 0)
    n1 = sum(v for k, v in ops.items() if k in ("sx", "x"))
    nm = ops.get("measure", 0)
    activos = {circ_isa.find_bit(q).index for inst in circ_isa.data for q in inst.qubits
               if inst.operation.name not in ("barrier", "delay")}
    prof2 = circ_isa.depth(lambda inst: inst.operation.num_qubits == 2)
    fid = (1 - err["e_2q"]) ** n2 * (1 - err["e_1q"]) ** n1 * (1 - err["e_lectura"]) ** nm
    return dict(puertas_2q=n2, puertas_1q=n1, profundidad=circ_isa.depth(),
                profundidad_2q=prof2, qubits_fisicos=len(activos), fidelidad_estimada=fid, **err)


# ---------------------------------------------------------------------------
# Ejecución en IBM (requiere cuenta) y postprocesado
# ---------------------------------------------------------------------------
def ejecutar_en_ibm(circuito, nombre_backend="ibm_basquecountry", shots=4096, instancia=None):
    """Envía el circuito a un backend real con SamplerV2, con supresión de errores básica.

    Requiere haber guardado antes la cuenta: QiskitRuntimeService.save_account(token=..., ...).
    Devuelve el job; job.result()[0].data.meas.get_counts() da las cuentas.
    """
    from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2

    servicio = QiskitRuntimeService(instance=instancia) if instancia else QiskitRuntimeService()
    backend = servicio.backend(nombre_backend)
    isa = transpilar(circuito, backend)
    sampler = SamplerV2(mode=backend)
    sampler.options.default_shots = shots
    sampler.options.dynamical_decoupling.enable = True
    sampler.options.dynamical_decoupling.sequence_type = "XpXm"
    sampler.options.twirling.enable_gates = True
    sampler.options.twirling.enable_measure = True
    return sampler.run([isa])


def cuentas_a_indices(cuentas):
    """{'0101…': c} (qubit 0 a la derecha) -> {índice entero: c}."""
    return {int(k, 2): v for k, v in cuentas.items()}


def postseleccionar(cuentas_idx, K):
    """Descarta los resultados que no tienen exactamente K unos (los produce el ruido: el
    circuito ideal conserva el número de unidades)."""
    buenas = {b: c for b, c in cuentas_idx.items() if bin(b).count("1") == K}
    total = sum(cuentas_idx.values())
    return buenas, (sum(buenas.values()) / total if total else 0.0)


# ---------------------------------------------------------------------------
# Conexión a IBM con alternativa local (para que los notebooks corran sin cuenta)
# ---------------------------------------------------------------------------
def servicio_ibm():
    """QiskitRuntimeService con la cuenta guardada en el ordenador, o None si no hay ninguna.

    La cuenta se guarda una vez con QiskitRuntimeService.save_account(...) y queda en
    ~/.qiskit/qiskit-ibm.json, fuera del repositorio. La clave nunca va en el código."""
    try:
        from qiskit_ibm_runtime import QiskitRuntimeService
        return QiskitRuntimeService()
    except Exception as e:                       # sin cuenta guardada, sin red, etc.
        print(f"Sin acceso a IBM Quantum ({type(e).__name__}): se usa el backend simulado.")
        return None


def backend_ibm_o_simulado(nombre=None, min_qubits=1, servicio=None, simulado="FakeKingston"):
    """Backend real de IBM si hay cuenta (el pedido o el menos ocupado); si no, un backend
    simulado con las calibraciones de un Heron (FakeKingston), suficiente para transpilar y
    estimar recursos. Devuelve (backend, es_real)."""
    servicio = servicio_ibm() if servicio is None else servicio
    if servicio is not None:
        try:
            be = (servicio.backend(nombre) if nombre
                  else servicio.least_busy(operational=True, simulator=False, min_num_qubits=min_qubits))
            return be, True
        except Exception as e:
            print(f"No se pudo obtener el backend real ({type(e).__name__}): se usa {simulado}.")
    return backend_simulado(simulado), False


def guardar_clave_ibm():
    """Pide la API key con getpass (no se muestra ni queda en el notebook) y la guarda en el
    usuario del ordenador (~/.qiskit/qiskit-ibm.json)."""
    from getpass import getpass
    from qiskit_ibm_runtime import QiskitRuntimeService
    clave = getpass("Pega aquí tu API key de IBM Quantum y pulsa Enter: ").strip()
    if not clave:
        raise ValueError("No se ha introducido ninguna clave.")
    QiskitRuntimeService.save_account(token=clave, channel="ibm_quantum_platform", set_as_default=True, overwrite=True)
    del clave
    print("Cuenta guardada. Chips disponibles:", [b.name for b in QiskitRuntimeService().backends()][:6])
