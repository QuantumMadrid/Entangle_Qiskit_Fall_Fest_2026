"""Guardado y carga de resultados en results/ (ejecuciones en pickle, tablas en CSV)."""
import csv
import pickle

import numpy as np

from . import config

_ESCALARES = (int, float, str, bool, tuple, np.integer, np.floating, np.bool_)


def guardar(obj, nombre):
    ruta = config.EJEC_DIR / f"{nombre}.pkl"
    with open(ruta, "wb") as fh:
        pickle.dump(obj, fh)
    return ruta


def cargar(nombre):
    with open(config.EJEC_DIR / f"{nombre}.pkl", "rb") as fh:
        return pickle.load(fh)


def existe(nombre):
    return (config.EJEC_DIR / f"{nombre}.pkl").exists()


def calcular_o_cargar(nombre, funcion, rehacer=False):
    """Carga results/ejecuciones/<nombre>.pkl si existe; si no (o si rehacer), lo calcula y guarda.

    Ojo: el nombre debe incluir los parámetros relevantes, o usar rehacer=True tras cambiarlos.
    """
    if existe(nombre) and not rehacer:
        print(f"[cargado de results/ejecuciones/{nombre}.pkl]")
        return cargar(nombre)
    obj = funcion()
    guardar(obj, nombre)
    print(f"[guardado en results/ejecuciones/{nombre}.pkl]")
    return obj


def guardar_tabla(filas, nombre, columnas=None):
    """Lista de dicts -> results/tablas/<nombre>.csv (solo columnas escalares)."""
    if not filas:
        return None
    columnas = columnas or [k for k, v in filas[0].items() if isinstance(v, _ESCALARES)]
    ruta = config.TAB_DIR / f"{nombre}.csv"
    with open(ruta, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=columnas, extrasaction="ignore")
        w.writeheader()
        for f in filas:
            w.writerow({k: (f[k].item() if isinstance(f[k], np.generic) else
                            str(f[k]) if isinstance(f[k], tuple) else f[k]) for k in columnas})
    return ruta
