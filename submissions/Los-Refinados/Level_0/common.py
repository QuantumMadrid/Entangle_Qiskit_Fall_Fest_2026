"""Utilidades comunes del Level 0 (y reutilizables en el Level 1).

- Importa `refinery.py` desde la carpeta padre.
- Define los tres tamaños del benchmark de escalado (N = 2^10, 2^12, 2^14),
  fijando variables al nivel 0 como pide el README.
- Construye bitstrings completos de 14 bits a partir de las variables libres.
"""

from __future__ import annotations

import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import refinery as R  # noqa: E402

RESULTS = Path(__file__).resolve().parent / "results"
RESULTS.mkdir(exist_ok=True)

INST = R.load_instance("easy")
VARIABLES = R.decision_variables(INST, "discrete")  # orden de los bits
VAR_NAMES = [v["name"] for v in VARIABLES]

# Tamaños del benchmark: variables fijadas a nivel 0 (bits "00")
SIZES = {
    "N=2^10": ["import", "hydrocracker_share"],
    "N=2^12": ["import"],
    "N=2^14": [],
}


def free_variables(fixed: list[str]) -> list[dict]:
    return [v for v in VARIABLES if v["name"] not in fixed]


def to_bitstring(levels: dict[str, int]) -> str:
    """Niveles enteros por variable -> bitstring completo (MSB primero)."""
    return "".join(format(levels.get(v["name"], 0), f"0{v['bits']}b") for v in VARIABLES)


def all_bitstrings(fixed: list[str]):
    """Genera todos los bitstrings del subespacio con `fixed` a nivel 0."""
    free = free_variables(fixed)
    for combo in product(*[range(2 ** v["bits"]) for v in free]):
        yield to_bitstring({v["name"]: k for v, k in zip(free, combo)})


class CountingEvaluator:
    """Evaluador que cuenta llamadas (la métrica 'consultas' del benchmark)."""

    def __init__(self, inst=INST):
        self.inst, self.calls = inst, 0

    def __call__(self, bits: str) -> R.Result:
        self.calls += 1
        return R.evaluate_bits(self.inst, bits)
