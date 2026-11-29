"""Entropía de Shannon e información mutua (en bits) para variables discretas."""
from itertools import combinations

import numpy as np


def entropia(array, miller_madow=False):
    """Entropía de Shannon (bits) del vector o de las filas de la matriz `array`.

    miller_madow=True suma (m - 1)/(2 N ln 2), con m el nº de estados observados: corrige el
    sesgo negativo del estimador por frecuencias, importante con pocas muestras y muchas celdas.
    """
    array = np.asarray(array)
    if array.ndim == 1:
        array = array[:, None]
    _, counts = np.unique(array, axis=0, return_counts=True)
    p = counts / counts.sum()
    h = -np.sum(p * np.log2(p))
    if miller_madow:
        h += (len(counts) - 1) / (2 * counts.sum() * np.log(2))
    return h


def informacion_mutua(A, B, correccion=None):
    """I(A;B) = H(A) + H(B) - H(A,B). A y B pueden ser vectores o matrices (variables conjuntas).

    correccion="miller-madow" aplica la corrección a las tres entropías.
    """
    mm = correccion == "miller-madow"
    return (entropia(A, mm) + entropia(B, mm)
            - entropia(np.column_stack((A, B)), mm))


def calcular_mi(X, y, ordenes=(1, 2, 3), correccion=None):
    """Información mutua con el diagnóstico de todas las combinaciones de los órdenes dados.

    Devuelve un dict {(i,), (i, j), (i, j, k), ...: bits}.
    """
    n = X.shape[1]
    return {idx: informacion_mutua(X[:, idx], y, correccion)
            for orden in ordenes for idx in combinations(range(n), orden)}


def mejores_combinaciones(MI, orden, k=5):
    claves = sorted((c for c in MI if len(c) == orden), key=MI.get, reverse=True)
    return [(c, MI[c]) for c in claves[:k]]


def sesgo_miller_madow(n_muestras, orden):
    """Sesgo positivo aproximado (bits) de I(X_S; Y) con |S| = orden variables binarias e Y
    binaria: (2^orden - 1)(2 - 1) / (2 N ln 2). Referencia para elegir el umbral de ruido."""
    return (2**orden - 1) / (2 * n_muestras * np.log(2))
