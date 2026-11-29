"""Validación clínica del panel elegido por el HUBO (notebook 08).

El panel se elige **solo con los datos de entrenamiento** de cada reparto (información mutua y
coeficientes del HUBO calculados sobre ellos), y el modelo se evalúa en los de prueba. El modelo
es una regresión logística sobre los valores **originales** (sin discretizar) de las variables
del panel.
"""
import itertools
from itertools import combinations

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .gallstone import coeficientes_basics, energias_paneles, informacion_por_orden, matrices


def coeficientes_hubo(X_disc, y):
    """(A, B, C) como vector, matriz y tensor, calculados con estos pacientes."""
    a, b, c = coeficientes_basics(informacion_por_orden(X_disc, y))
    return matrices(a, b, c, X_disc.shape[1])


def panel_optimo(A, B, C, K, bloque=300_000):
    """Panel de K variables de mínima energía de datos, por fuerza bruta (por bloques)."""
    it = combinations(range(len(A)), K)
    mejor, Emin = None, np.inf
    while True:
        blk = np.array(list(itertools.islice(it, bloque)))
        if len(blk) == 0:
            return mejor
        E = energias_paneles(blk, A, B, C)
        i = E.argmin()
        if E[i] < Emin:
            Emin, mejor = E[i], tuple(int(x) for x in blk[i])


def modelo():
    """Regresión logística con estandarización."""
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))
