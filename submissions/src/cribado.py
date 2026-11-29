"""Cribado: de la distribución del QAOA al panel, con evaluación exacta y refinamiento local."""
import numpy as np

from .hamiltoniano import energia_paneles
from .referencia import bits_a_panel


def cribado_top_m(distribucion, poli, K, M, n):
    """Top-M bitstrings por peso (probabilidad o cuentas) -> mejor factible por energía exacta.

    La energía se calcula evaluando el polinomio sobre cada candidato: O(M · nº de términos),
    sin recorrer los 2^n estados. `distribucion`: dict {índice del bitstring: peso}.
    """
    top = sorted(distribucion.items(), key=lambda kv: -kv[1])[:M]
    idx = np.array([b for b, _ in top])
    bits = (idx[:, None] >> np.arange(n)) & 1
    E = energia_paneles(poli, bits)
    fact = bits.sum(1) == K
    if not fact.any():
        return dict(mejor_bits=None, mejor_panel=None, E_mejor=np.nan, n_factibles=0, M=M)
    j = np.flatnonzero(fact)[np.argmin(E[fact])]
    return dict(mejor_bits=bits[j], mejor_panel=bits_a_panel(bits[j]), E_mejor=E[j],
                n_factibles=int(fact.sum()), M=M)


def refinamiento_local(bits0, poli):
    """Búsqueda local por intercambios (una variable fuera, otra dentro; conserva K).

    Se mueve al mejor vecino mientras mejore. Al terminar, ningún intercambio mejora el panel:
    es un certificado de optimalidad LOCAL (la global exige fuerza bruta o un solver exacto).
    """
    s = np.array(bits0, int)
    E_act = energia_paneles(poli, s)[0]
    n_eval, pasos = 0, 0
    while True:
        dentro, fuera = np.flatnonzero(s == 1), np.flatnonzero(s == 0)
        vecinos = []
        for i in dentro:
            for j in fuera:
                v = s.copy()
                v[i], v[j] = 0, 1
                vecinos.append(v)
        vecinos = np.array(vecinos)
        Ev = energia_paneles(poli, vecinos)
        n_eval += len(vecinos)
        k = int(np.argmin(Ev))
        if Ev[k] >= E_act - 1e-12:
            return dict(bits=s, panel=bits_a_panel(s), E=E_act, pasos=pasos, n_eval=n_eval,
                        certificado=f"ninguno de los {len(vecinos)} intercambios mejora el panel")
        s, E_act, pasos = vecinos[k], Ev[k], pasos + 1


def M_minimo(distribucion, objetivo):
    """Menor M tal que el top-M de la distribución contiene algún estado de `objetivo`."""
    orden = [b for b, _ in sorted(distribucion.items(), key=lambda kv: -kv[1])]
    objetivo = set(int(o) for o in objetivo)
    for m, b in enumerate(orden, start=1):
        if b in objetivo:
            return m
    return np.inf
