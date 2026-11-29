"""Referencias exactas (fuerza bruta) y utilidades sobre paneles."""
import numpy as np


def bits_a_panel(b):
    """Vector de bits -> tupla con los índices de las variables seleccionadas."""
    return tuple(int(i) for i in np.flatnonzero(b))


def bits_a_indice(b):
    b = np.asarray(b, int)
    return int((b << np.arange(len(b))).sum())


def referencia_exacta(E, bits, K):
    """Óptimo del problema con restricción (mínimo entre los paneles con K variables).

    `optimo_factible` indica si el mínimo global de H (sin restringir) también es factible:
    si no lo es, la penalización es demasiado débil.
    """
    factibles = bits.sum(1) == K
    E_fact = np.where(factibles, E, np.inf)
    E_min = E_fact.min()
    return dict(E_min=E_min,
                E_max_factible=E[factibles].max(),
                optimos=np.flatnonzero(np.isclose(E_fact, E_min)),
                optimo_factible=bool(factibles[np.argmin(E)]),
                factibles=factibles)


def estados_casi_optimos(E, ref, tol_relativa=0.02):
    """Paneles factibles a menos de `tol_relativa` del rango factible por encima del óptimo."""
    rango = ref["E_max_factible"] - ref["E_min"]
    return np.flatnonzero(ref["factibles"] & (E <= ref["E_min"] + tol_relativa * rango))
