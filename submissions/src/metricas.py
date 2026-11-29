"""Métricas de calidad de una distribución QAOA y lectura tipo paper (importancias)."""
import numpy as np

from . import config
from .referencia import bits_a_panel


def metricas(probs, E, ref, tol_relativa=config.TOL_CASI):
    """Métricas sobre la distribución exacta `probs` (2^n), con energías `E` y referencia `ref`.

    - P_optimo: probabilidad de medir el óptimo con restricción; mejora_vs_azar = P * 2^n.
    - P_casi_optimo: probabilidad de un panel factible a menos de `tol_relativa` del rango.
    - P_factible: probabilidad de un panel con K variables.
    - r_factible: razón de aproximación entre los factibles (1 = siempre el óptimo).
    """
    n = int(np.log2(len(probs)))
    fact = ref["factibles"]
    p_fact = probs[fact].sum()
    E_fact_media = (probs[fact] @ E[fact]) / p_fact if p_fact > 0 else np.nan
    rango = ref["E_max_factible"] - ref["E_min"]
    p_opt = probs[ref["optimos"]].sum()
    casi = fact & (E <= ref["E_min"] + tol_relativa * rango)
    return dict(P_optimo=p_opt, mejora_vs_azar=p_opt * 2**n, P_casi_optimo=probs[casi].sum(),
                n_casi_optimos=int(casi.sum()), P_factible=p_fact,
                r_factible=(ref["E_max_factible"] - E_fact_media) / rango,
                E_esperada=float(probs @ E))


def leer_resultado(cuentas, E, K, rho=config.RHO, delta=config.DELTA):
    """Lectura a partir de muestras {índice: cuentas}.

    - mejor_panel: el factible de menor energía entre los medidos.
    - importancias (paper): frecuencia de cada variable en la fracción `rho` de muestras de
      menor energía; panel_importancias: variables con importancia >= `delta`.
    """
    n = int(np.log2(len(E)))
    idx = np.array(list(cuentas.keys()))
    c = np.array(list(cuentas.values()))
    bits = (idx[:, None] >> np.arange(n)) & 1
    fact = bits.sum(1) == K
    mejor = idx[fact][np.argmin(E[idx[fact]])] if fact.any() else None

    orden = np.argsort(E[idx])
    acumulado = np.cumsum(c[orden])
    corte = np.searchsorted(acumulado, rho * c.sum()) + 1
    sel = orden[:corte]
    pesos = c[sel].astype(float)
    pesos[-1] -= acumulado[corte - 1] - rho * c.sum()  # usar exactamente la fracción rho
    importancias = (pesos[:, None] * bits[sel]).sum(0) / pesos.sum()
    return dict(mejor_panel=bits_a_panel(bits[idx == mejor][0]) if mejor is not None else None,
                E_mejor=E[mejor] if mejor is not None else np.nan,
                importancias=importancias,
                panel_importancias=tuple(int(i) for i in np.flatnonzero(importancias >= delta)))
