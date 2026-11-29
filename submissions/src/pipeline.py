"""Preparación completa del problema en una llamada: datos -> MI -> HUBO -> Hamiltonianos.

Los notebooks 02-04 empiezan con `prob = preparar_problema()`; el 01 recorre los mismos pasos
uno a uno para explicarlos.
"""
from types import SimpleNamespace

from . import config
from .datos import cargar_dataset
from .hamiltoniano import construir_polinomio, energias_todas, polinomio_a_pauli
from .informacion import calcular_mi
from .referencia import referencia_exacta


def preparar_problema(K=config.K, lam=config.LAMBDA, umbral=config.UMBRAL_BITS,
                      normalizar=config.NORMALIZAR, version=config.VERSION_H,
                      pesos_paper=config.PESOS_PAPER, ruta_csv=None, semilla=config.SEMILLA):
    """Devuelve un espacio de nombres con todo lo necesario para los experimentos.

    Atributos: X, y, origen, N, K, lam, MI, poli_datos (sin penalización), poli (con
    penalización), H (con penalización, para el mixer X), H_datos (sin penalización, para el
    mixer XY), E_todas / E_datos (energías de los 2^N estados), BITS, REF / REF_XY (óptimos con
    restricción para cada Hamiltoniano).
    """
    X, y, origen = cargar_dataset(ruta_csv, semilla=semilla)
    N = X.shape[1]
    MI = calcular_mi(X, y)
    poli_datos, poli = construir_polinomio(MI, N, K, lam, version=version, umbral=umbral,
                                           normalizar=normalizar, X=X, y=y,
                                           pesos_paper=pesos_paper)
    E_todas, BITS = energias_todas(poli, N)
    E_datos, _ = energias_todas(poli_datos, N)
    return SimpleNamespace(
        X=X, y=y, origen=origen, N=N, K=K, lam=lam, MI=MI,
        poli_datos=poli_datos, poli=poli,
        H=polinomio_a_pauli(poli, N), H_datos=polinomio_a_pauli(poli_datos, N),
        E_todas=E_todas, E_datos=E_datos, BITS=BITS,
        REF=referencia_exacta(E_todas, BITS, K), REF_XY=referencia_exacta(E_datos, BITS, K),
        parametros=dict(K=K, lam=lam, umbral=umbral, normalizar=normalizar, version=version))
