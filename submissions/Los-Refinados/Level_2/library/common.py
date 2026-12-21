"""Rutas, evaluador oficial, ayudas para Classiq y caché de resultados."""

import json
import math
import sys
from pathlib import Path

LEVEL2 = Path(__file__).resolve().parent.parent
ROOT = LEVEL2.parent
RESULTS = LEVEL2 / "results"
CACHE = RESULTS / "cache"
RESULTS.mkdir(exist_ok=True)

sys.path.insert(0, str(ROOT))
import refinery as R  # noqa: E402  (evaluador oficial: evaluate, decode, complete_plan, hds_outlet)


def use_file_keyring():
    """Guarda las credenciales de Classiq en un archivo en lugar del administrador de credenciales de Windows.

    Solución documentada por Classiq para el error de Windows CredWrite 1783. No afecta en otros sistemas
    y no hace nada si `keyrings.alt` no está instalado.
    """
    try:
        import keyring
        from keyrings.alt.file import PlaintextKeyring
        keyring.set_keyring(PlaintextKeyring())
    except ImportError:
        pass


def circuit_metrics(qprog):
    """Anchura, profundidad y puertas de dos qubits de un programa sintetizado en Classiq."""
    from classiq import get_transpiled_circuit_metrics
    m = get_transpiled_circuit_metrics(qprog)
    ops = {k.lower(): v for k, v in m.count_ops.items()}
    return {"width": m.width, "depth": m.depth, "cx": ops.get("cx", ops.get("cz", 0))}


def shots_to_90(p):
    """Muestras necesarias para ver al menos una vez un resultado de probabilidad p, con un 90 % de seguridad."""
    if p <= 0:
        return math.inf
    return 1 if p >= 1 else math.ceil(math.log(0.1) / math.log(1 - p))


def save_json(name, obj):
    (RESULTS / name).write_text(json.dumps(obj, indent=1, default=str), encoding="utf-8")


def load_json(name, folder=None):
    return json.loads(((folder or RESULTS) / name).read_text(encoding="utf-8"))


def run_or_load(run, cache_name, fn):
    """Si `run`, ejecuta `fn()` (un trabajo de Classiq) y actualiza la caché; si no, carga el resultado guardado.

    La caché (results/cache/) contiene las ejecuciones de Classiq que se presentan en la memoria, de modo que
    los cuadernos reproducen todas las tablas en segundos sin volver a sintetizar circuitos.
    """
    if run:
        out = fn()
        (CACHE / cache_name).write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
        return out
    return load_json(cache_name, CACHE)
