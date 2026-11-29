"""Del dataset al Hamiltoniano HUBO.

La energía se representa como un polinomio en variables binarias s_i ∈ {0, 1}
(s_i = 1: la variable i entra en el panel), guardado como dict {(i, j, ...): coeficiente};
la clave () es el término constante. Convención de estados: el entero b codifica el panel con
s_i = bit i de b, que coincide con la convención little-endian de Qiskit (qubit i = variable i).
"""
from itertools import combinations

import numpy as np
from qiskit.quantum_info import SparsePauliOp

from .informacion import informacion_mutua


# ---------------------------------------------------------------------------
# Coeficientes a partir de la información mutua
# ---------------------------------------------------------------------------
def coeficientes_abc(MI, n):
    """Recompensas del notebook Basics en el formato de la función de cribado del equipo:
    a = {i: I(X_i;Y)}, b = {(i,j): I(X_iX_j;Y) - max(a_i, a_j)},
    c = {(i,j,k): I(X_iX_jX_k;Y) - max(MI de sus parejas)}."""
    a = {i: MI[(i,)] for i in range(n)}
    b = {(i, j): MI[(i, j)] - max(MI[(i,)], MI[(j,)]) for i, j in combinations(range(n), 2)}
    c = {t: MI[t] - max(MI[p] for p in combinations(t, 2)) for t in combinations(range(n), 3)}
    return a, b, c


def polinomio_desde_abc(a, b, c):
    """Energía -sum a_i s_i - sum b_ij s_i s_j - sum c_ijk s_i s_j s_k como polinomio binario."""
    poli = {(i,): -v for i, v in a.items()}
    poli.update({k: -v for k, v in b.items()})
    poli.update({k: -v for k, v in c.items()})
    return poli


def coeficientes_basics(MI, n):
    """Versión del notebook Basics: premia la información de cada variable, la que añade cada
    pareja sobre su mejor variable y la que añade cada tripleta sobre su mejor pareja."""
    return polinomio_desde_abc(*coeficientes_abc(MI, n))


def coeficientes_paper(X, y, MI, n, w1=1.0, w2=0.5, w3=1.0):
    """Versión inspirada en Flores-Garrigós et al. (2026), en forma binaria: relevancia I(X_i;Y),
    redundancia I(X_i;X_j) (penaliza) y tripletas por media cíclica de I(X_iX_j;X_k), todo
    normalizado con una única transformación min-max."""
    rel = {i: MI[(i,)] for i in range(n)}
    red = {(i, j): informacion_mutua(X[:, i], X[:, j]) for i, j in combinations(range(n), 2)}
    tri = {}
    for i, j, k in combinations(range(n), 3):
        tri[(i, j, k)] = np.mean([informacion_mutua(X[:, [i, j]], X[:, k]),
                                  informacion_mutua(X[:, [i, k]], X[:, j]),
                                  informacion_mutua(X[:, [j, k]], X[:, i])])
    todos = np.array(list(rel.values()) + list(red.values()) + list(tri.values()))
    lo, hi = todos.min(), todos.max()

    def norm(v):
        return (v - lo) / (hi - lo)

    poli = {(i,): -w1 * norm(v) for i, v in rel.items()}
    poli.update({k: +w2 * norm(v) for k, v in red.items()})
    poli.update({k: -w3 * norm(v) for k, v in tri.items()})
    return poli


def aplicar_umbral(poli, umbral):
    return {k: v for k, v in poli.items() if abs(v) >= umbral}


def normalizar_coeficientes(poli):
    m = max(abs(v) for v in poli.values())
    return {k: v / m for k, v in poli.items()}


def anadir_penalizacion(poli, n, K, lam):
    """Suma lam*(sum_i s_i - K)^2 = lam*[(1-2K) sum s_i + 2 sum_{i<j} s_i s_j + K^2]."""
    poli = dict(poli)
    for i in range(n):
        poli[(i,)] = poli.get((i,), 0.0) + lam * (1 - 2 * K)
    for i, j in combinations(range(n), 2):
        poli[(i, j)] = poli.get((i, j), 0.0) + 2 * lam
    poli[()] = poli.get((), 0.0) + lam * K**2
    return poli


def construir_polinomio(MI, n, K, lam, version="basics", umbral=0.0, normalizar=True,
                        X=None, y=None, pesos_paper=None):
    """Devuelve (poli_datos, poli_con_penalizacion).

    El umbral se aplica en bits, antes de normalizar. `X`, `y` solo hacen falta para la versión
    "paper".
    """
    if version == "basics":
        datos = coeficientes_basics(MI, n)
    elif version == "paper":
        datos = coeficientes_paper(X, y, MI, n, **(pesos_paper or {}))
    else:
        raise ValueError(f"versión desconocida: {version}")
    datos = aplicar_umbral(datos, umbral)
    if normalizar:
        datos = normalizar_coeficientes(datos)
    return datos, anadir_penalizacion(datos, n, K, lam)


def contar_terminos(poli):
    return {orden: sum(1 for k in poli if len(k) == orden) for orden in (1, 2, 3)}


# ---------------------------------------------------------------------------
# Polinomio binario -> operador de Pauli, y evaluación clásica de energías
# ---------------------------------------------------------------------------
def polinomio_a_pauli(poli, n):
    """Con s_i = (1 - Z_i)/2: prod_{i∈T} s_i = 2^{-|T|} sum_{S⊆T} (-1)^{|S|} prod_{i∈S} Z_i."""
    terminos = {}
    for T, c in poli.items():
        T = tuple(T)
        for r in range(len(T) + 1):
            for S in combinations(T, r):
                terminos[S] = terminos.get(S, 0.0) + c * (-1) ** len(S) / 2 ** len(T)
    lista = [("Z" * len(S), list(S), coef) for S, coef in terminos.items() if abs(coef) > 1e-12]
    return SparsePauliOp.from_sparse_list(lista, num_qubits=n).simplify()


def tabla_bits(n):
    """Matriz (2^n, n): fila b = bits del entero b (bit i = variable i)."""
    return (np.arange(2**n)[:, None] >> np.arange(n)) & 1


def energia_paneles(poli, bits):
    """Energía exacta de cada fila de `bits`, evaluando el polinomio (no necesita 2^n)."""
    bits = np.atleast_2d(bits)
    E = np.zeros(len(bits))
    for T, c in poli.items():
        E += c * (np.prod(bits[:, list(T)], axis=1) if T else 1.0)
    return E


def energias_todas(poli, n):
    """Energía de los 2^n estados y la tabla de bits correspondiente."""
    bits = tabla_bits(n)
    return energia_paneles(poli, bits), bits


def contar_pesos_pauli(H):
    """Nº de términos de Pauli por número de qubits sobre los que actúan."""
    pesos = [int(p.z.sum()) for p in H.paulis]
    return {w: pesos.count(w) for w in sorted(set(pesos))}
