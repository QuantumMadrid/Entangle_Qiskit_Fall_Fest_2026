"""Carga y generación de datasets binarios (indicadores médicos + diagnóstico).

Formato del CSV (el del notebook Basics): primera columna identificador del paciente,
columnas intermedias indicadores binarios, última columna diagnóstico binario, con cabecera.
"""
import numpy as np

from . import config


def generar_dataset_xor3(n_pacientes=1000, n_vars=10, ruido=0.04, semilla=0):
    """Diagnóstico = XOR de los indicadores 0, 1 y 2, con una fracción `ruido` de etiquetas
    invertidas. Interacción pura de orden 3: ninguna variable ni pareja informa por sí sola."""
    rng = np.random.default_rng(semilla)
    X = rng.integers(0, 2, size=(n_pacientes, n_vars))
    y = X[:, 0] ^ X[:, 1] ^ X[:, 2]
    y = np.where(rng.random(n_pacientes) < ruido, 1 - y, y)
    return X, y


def guardar_csv(X, y, ruta):
    n_vars = X.shape[1]
    cabecera = ",".join(["paciente"] + [f"ind_{i}" for i in range(n_vars)] + ["diagnostico"])
    tabla = np.column_stack([np.arange(len(y)), X, y])
    np.savetxt(ruta, tabla, delimiter=",", fmt="%d", header=cabecera, comments="")


def leer_csv(ruta):
    data = np.genfromtxt(ruta, delimiter=",", skip_header=1, dtype=int)
    return data[:, 1:-1], data[:, -1]


def cargar_dataset(ruta=None, semilla=config.SEMILLA, guardar_sintetico=True):
    """Carga data/<ARCHIVO_CSV>. Si no existe, genera el sintético XOR3 (y lo guarda en data/).

    Devuelve (X, y, descripción del origen).
    """
    ruta = config.DATA_DIR / config.ARCHIVO_CSV if ruta is None else ruta
    if ruta.exists():
        X, y = leer_csv(ruta)
        return X, y, f"CSV {ruta.name}"
    X, y = generar_dataset_xor3(semilla=semilla)
    if guardar_sintetico:
        guardar_csv(X, y, config.DATA_DIR / config.ARCHIVO_SINTETICO)
    return X, y, "sintético XOR3 (variables causales 0, 1, 2)"


def leer_csv_etiqueta_primera(ruta):
    """CSV con cabecera, la etiqueta en la PRIMERA columna y las variables (discretas) después.

    Devuelve (X, y, nombres de las variables, nombre de la etiqueta).
    """
    import csv

    with open(ruta) as fh:
        cabecera = next(csv.reader(fh))
    data = np.genfromtxt(ruta, delimiter=",", skip_header=1, dtype=int)
    return data[:, 1:], data[:, 0], cabecera[1:], cabecera[0]
