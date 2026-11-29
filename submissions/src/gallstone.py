"""Dataset real de cálculos biliares (Gallstone, UCI): carga, discretización y HUBO "basics".

Reproduce exactamente el procedimiento del notebook original del equipo (`gallstone.ipynb`), que
usan los notebooks 07, 08, 10 y 11:

1. Se lee `data/dataset-uci.csv` (diagnóstico en la primera columna, 38 variables) y se barajan
   los pacientes con la semilla 0.
2. Cada variable se discretiza:
   - categórica (≤ 5 valores): sus valores, fusionando niveles con menos de 5 pacientes;
   - con ≥ 20 % de ceros: {0, (0, mediana], > mediana};
   - continua: terciles.
3. Información mutua sin corrección (bits) de cada variable, pareja y tripleta con el diagnóstico.
4. Coeficientes del HUBO:
   a_i = I(X_i;Y),  b_ij = I(X_iX_j;Y) - max(a_i, a_j),  c_ijk = I(X_iX_jX_k;Y) - max(I de sus parejas).
5. Energía E(s) = -Σ a s - Σ b s s - Σ c s s s + λ (Σ s - K)².

El notebook 05 usa otra variante (información mutua con corrección de Miller-Madow y umbral de
ruido por permutaciones, en `src/informacion.py` y `src/hamiltoniano.py`). Las dos dan el mismo
panel óptimo con K = 4.
"""
import csv
from dataclasses import dataclass, field
from itertools import combinations

import numpy as np

from . import config

ARCHIVO_UCI = "dataset-uci.csv"
MAX_CATEGORIAS = 5
MIN_PACIENTES = 5
FRAC_CEROS = 0.20


# ----------------------------------------------------------------------------- carga y discretización
def cargar_uci(ruta=None, barajar=True, semilla=0):
    """Devuelve (X con los valores originales, y, nombres de las 38 variables).

    Con `barajar=True` permuta los pacientes con `semilla`, como el notebook original.
    """
    ruta = config.DATA_DIR / ARCHIVO_UCI if ruta is None else ruta
    if not ruta.exists():
        raise FileNotFoundError(f"Falta {ruta}. Ver data/README.md (dataset Gallstone de UCI).")
    data = np.genfromtxt(ruta, delimiter=",", skip_header=1, dtype=float)
    X, y = data[:, 1:], data[:, 0].astype(int)
    with open(ruta, encoding="utf-8-sig") as f:
        nombres = next(csv.reader(f))[1:]
    if barajar:
        idx = np.random.default_rng(semilla).permutation(len(y))
        X, y = X[idx], y[idx]
    return X, y, nombres


def fusionar_raras(codigos, etiquetas, min_n=MIN_PACIENTES):
    """Fusiona cada nivel con menos de `min_n` pacientes con su vecino más poblado."""
    codigos = codigos.copy()
    etiquetas = list(etiquetas)
    while True:
        cuentas = np.bincount(codigos, minlength=len(etiquetas))
        pequenos = np.where(cuentas < min_n)[0]
        if len(pequenos) == 0 or len(etiquetas) <= 2:
            return codigos, etiquetas
        k = pequenos[0]
        vecinos = [j for j in (k - 1, k + 1) if 0 <= j < len(etiquetas)]
        j = max(vecinos, key=lambda j: cuentas[j])
        lo, hi = min(j, k), max(j, k)
        etiquetas[lo] = f"{etiquetas[lo]} + {etiquetas[hi]}"
        del etiquetas[hi]
        codigos[codigos == hi] = lo
        codigos[codigos > hi] -= 1


def discretizar_variable(x):
    """Devuelve (códigos, etiquetas de los niveles, regla aplicada)."""
    valores = np.unique(x)
    if len(valores) <= MAX_CATEGORIAS:
        codigos = np.searchsorted(valores, x)
        codigos, etiquetas = fusionar_raras(codigos, [str(v) for v in valores])
        return codigos, etiquetas, "Categorica"
    if np.mean(x == 0) >= FRAC_CEROS:
        med = np.median(x[x > 0])
        codigos = np.where(x == 0, 0, np.where(x <= med, 1, 2))
        return codigos, ["= 0", f"(0, {med}]", f"> {med}"], "Ceros + mediana"
    cortes = np.unique(np.quantile(x, [1 / 3, 2 / 3]))
    codigos = np.searchsorted(cortes, x, side="left")
    etiquetas = [f"<= {cortes[0]}"] + [f"({a}, {b}]" for a, b in zip(cortes[:-1], cortes[1:])] + [f"> {cortes[-1]}"]
    return codigos, etiquetas, "Terciles"


def discretizar(X):
    """Discretiza todas las columnas. Devuelve (X_disc, niveles), con
    niveles = [(columna, regla, nivel, etiqueta, nº de pacientes), ...]."""
    X_disc = np.zeros(X.shape, dtype=int)
    niveles = []
    for j in range(X.shape[1]):
        codigos, etiquetas, regla = discretizar_variable(X[:, j])
        X_disc[:, j] = codigos
        niveles += [(j, regla, k, e, int(np.sum(codigos == k))) for k, e in enumerate(etiquetas)]
    return X_disc, niveles


# ----------------------------------------------------------------------------- información mutua y HUBO
def entropia(array):
    array = np.asarray(array)
    if array.ndim == 1:
        array = array[:, None]
    _, cuentas = np.unique(array, axis=0, return_counts=True)
    p = cuentas / cuentas.sum()
    return -np.sum(p * np.log2(p))


def informacion_mutua(X_sub, y):
    return entropia(X_sub) + entropia(y) - entropia(np.column_stack((X_sub, y)))


def informacion_por_orden(X, y, ordenes=(1, 2, 3)):
    """{orden: [(índices, I(X_índices; Y)), ...]} ordenado de mayor a menor."""
    res = {}
    for r in ordenes:
        res[r] = sorted(((idx, informacion_mutua(X[:, idx], y)) for idx in combinations(range(X.shape[1]), r)),
                        key=lambda t: t[1], reverse=True)
    return res


def coeficientes_basics(mi):
    """a, b, c (diccionarios) a partir de `informacion_por_orden`."""
    a = {idx[0]: v for idx, v in mi[1]}
    pares = dict(mi[2])
    b = {(i, j): v - max(a[i], a[j]) for (i, j), v in mi[2]}
    c = {idx: v - max(pares[p] for p in combinations(idx, 2)) for idx, v in mi[3]}
    return a, b, c


def energia(s, a, b, c, lam, K):
    """Energía del HUBO con penalización λ(Σs - K)², para un vector binario s."""
    s = np.asarray(s)
    E = -sum(v * s[i] for i, v in a.items())
    E -= sum(v * s[i] * s[j] for (i, j), v in b.items())
    E -= sum(v * s[i] * s[j] * s[k] for (i, j, k), v in c.items())
    return E + lam * (np.sum(s) - K) ** 2


def matrices(a, b, c, n):
    """Coeficientes como vector, matriz y tensor simétricos (diagonales a cero)."""
    A = np.array([a.get(i, 0.0) for i in range(n)])
    B = np.zeros((n, n))
    C = np.zeros((n, n, n))
    for (i, j), v in b.items():
        B[i, j] = B[j, i] = v
    for (i, j, k), v in c.items():
        for p in ((i, j, k), (i, k, j), (j, i, k), (j, k, i), (k, i, j), (k, j, i)):
            C[p] = v
    return A, B, C


def energias_paneles(paneles, A, B, C):
    """Energía de datos (sin penalización) de muchos paneles a la vez (filas de igual tamaño)."""
    P = np.asarray(paneles)
    m = P.shape[1]
    E = -A[P].sum(1)
    for p, q in combinations(range(m), 2):
        E -= B[P[:, p], P[:, q]]
    for p, q, r in combinations(range(m), 3):
        E -= C[P[:, p], P[:, q], P[:, r]]
    return E


def tabla_energias(a, b, c, n, K, lam):
    """Energía (con penalización) de los 2^n estados; índice x con bit q = variable q."""
    bits = (np.arange(2 ** n)[:, None] >> np.arange(n)) & 1
    E = np.zeros(2 ** n)
    for i, v in a.items():
        E -= v * bits[:, i]
    for (i, j), v in b.items():
        E -= v * bits[:, i] * bits[:, j]
    for (i, j, k), v in c.items():
        E -= v * bits[:, i] * bits[:, j] * bits[:, k]
    return E + lam * (bits.sum(1) - K) ** 2, bits


# ----------------------------------------------------------------------------- todo en una llamada
@dataclass
class ProblemaGallstone:
    X_raw: np.ndarray
    X: np.ndarray            # discretizada
    y: np.ndarray
    nombres: list
    niveles: list
    mi: dict
    a: dict
    b: dict
    c: dict
    K: int
    lam: float
    extra: dict = field(default_factory=dict)

    @property
    def N(self):
        return self.X.shape[1]

    def energia(self, s):
        return energia(s, self.a, self.b, self.c, self.lam, self.K)


def preparar_gallstone(K=4, lam=2.0, ruta=None, semilla=0):
    """Carga, discretiza y calcula la información mutua y los coeficientes (unos segundos)."""
    X_raw, y, nombres = cargar_uci(ruta, semilla=semilla)
    X, niveles = discretizar(X_raw)
    mi = informacion_por_orden(X, y)
    a, b, c = coeficientes_basics(mi)
    return ProblemaGallstone(X_raw, X, y, nombres, niveles, mi, a, b, c, K, lam)


def guardar_discretizado(prob, ruta_datos, ruta_niveles):
    """Escribe el CSV discretizado (diagnóstico en la primera columna) y la tabla de niveles."""
    cabecera = ",".join(["Gallstone Status"] + list(prob.nombres))
    np.savetxt(ruta_datos, np.column_stack((prob.y, prob.X)), delimiter=",", fmt="%d", header=cabecera, comments="")
    with open(ruta_niveles, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Variable", "Regla", "Nivel", "Significado", "Pacientes"])
        for j, regla, k, etiqueta, n in prob.niveles:
            w.writerow([prob.nombres[j], regla, k, etiqueta, n])
