"""Estudio de la penalización λ(Σs - K)² y QAOA de referencia en numpy (notebook 07).

Con E(s) = E_datos(s) + λ(|s| - K)² y G_m = min_{|s|=m} E_datos(s), el mínimo global tiene |s| = K
si y solo si λ > λ* = max_{m>K} (G_K - G_m)/(m - K)². Como todos los coeficientes del HUBO son
≥ 0, G_m es decreciente en m. Con 38 variables, G_4 y G_5 se calculan de forma exacta y, para
m ≥ 6, se acota G_m por los dos lados:
  - L_m (garantiza): suma de los m mayores a, los C(m,2) mayores b y los C(m,3) mayores c;
  - U_m (exige): un panel concreto de tamaño m, encontrado por voraz + intercambios.

Simuladores (ideales) para comparar el mezclador X + λ con el XY + Dicke sin λ:
  - `qaoa_x`: estado |+>^n, capa de coste diagonal y mezclador X, en el espacio completo;
  - `qaoa_xy`: estado de Dicke y mezclador XY de grafo completo, exacto en el subespacio de |s| = K.
"""
import itertools
from itertools import combinations
from math import comb

import numpy as np
from scipy.optimize import minimize

from .gallstone import energias_paneles


# ============================================================================ cota de λ
def energia_datos(S, A, B, C):
    S = list(S)
    return -(A[S].sum() + B[np.ix_(S, S)].sum() / 2 + C[np.ix_(S, S, S)].sum() / 6)


def minimo_exacto(m, A, B, C, bloque=200_000):
    """(G_m, panel) por fuerza bruta entre los C(N, m) paneles, por bloques."""
    N = len(A)
    it = combinations(range(N), m)
    g, mejor = np.inf, None
    while True:
        blk = np.array(list(itertools.islice(it, bloque)))
        if len(blk) == 0:
            return g, mejor
        E = energias_paneles(blk, A, B, C)
        i = E.argmin()
        if E[i] < g:
            g, mejor = E[i], tuple(int(x) for x in blk[i])


def mejora_por_intercambios(S, A, B, C):
    """Búsqueda local: cambia una variable del panel por una de fuera mientras baje la energía."""
    N = len(A)
    S = set(S)
    e = energia_datos(S, A, B, C)
    while True:
        cand = [(S - {i}) | {j} for i in S for j in set(range(N)) - S]
        if not cand:
            return e, S
        es = [energia_datos(T, A, B, C) for T in cand]
        k = int(np.argmin(es))
        if es[k] >= e - 1e-12:
            return e, S
        S, e = cand[k], es[k]


def lambda_estrella(a, b, c, A, B, C, K):
    """Intervalo [λ necesaria, λ suficiente] para que el mínimo global tenga K variables.

    Devuelve un diccionario con G_K, G_{K+1}, sus paneles, U_m, L_m y las dos cotas de λ."""
    N = len(A)
    a_ord = np.sort(A)[::-1]
    b_ord = np.sort(np.array(list(b.values())))[::-1]
    c_ord = np.sort(np.array(list(c.values())))[::-1]

    def cota_inferior(m):
        return -(a_ord[:m].sum() + b_ord[:comb(m, 2)].sum() + c_ord[:comb(m, 3)].sum())

    GK, SK = minimo_exacto(K, A, B, C)
    GK1, SK1 = minimo_exacto(K + 1, A, B, C)
    U = {K + 1: GK1}
    S = set(SK1)
    for m in range(K + 2, N + 1):
        j = min(set(range(N)) - S, key=lambda j: energia_datos(S | {j}, A, B, C))
        U[m], S = mejora_por_intercambios(S | {j}, A, B, C)
    L = {m: cota_inferior(m) for m in range(K + 1, N + 1)}
    lam_nec = max((GK - U[m]) / (m - K) ** 2 for m in range(K + 1, N + 1))
    lam_suf = max([GK - GK1] + [(GK - L[m]) / (m - K) ** 2 for m in range(K + 2, N + 1)])
    return dict(G_K=GK, panel_K=SK, G_K1=GK1, panel_K1=SK1, U=U, L=L, lam_nec=lam_nec, lam_suf=lam_suf)


# ============================================================================ QAOA en numpy
def aplicar_mixer_x(psi, beta, n):
    """e^{-iβ Σ_i X_i}|ψ>, rotación cúbit a cúbit."""
    cb, sb = np.cos(beta), -1j * np.sin(beta)
    v = psi.reshape([2] * n)
    for ax in range(n):
        v0, v1 = np.take(v, 0, axis=ax), np.take(v, 1, axis=ax)
        v = np.stack([cb * v0 + sb * v1, sb * v0 + cb * v1], axis=ax)
    return v.reshape(-1)


def estado_qaoa(theta, diag, n):
    """Estado QAOA con |+>^n, coste diagonal y mezclador X. theta = [γ_1..γ_p, β_1..β_p]."""
    p = len(theta) // 2
    psi = np.full(2 ** n, 2 ** (-n / 2), dtype=complex)
    for k in range(p):
        psi = np.exp(-1j * theta[k] * diag) * psi
        psi = aplicar_mixer_x(psi, theta[p + k], n)
    return psi


def coef_pauli(diag):
    """Coeficientes de los términos Z_S de un operador diagonal (transformada de Walsh-Hadamard)."""
    h = diag.astype(float).copy()
    L = 1
    while L < len(h):
        h = h.reshape(-1, 2 * L)
        x, y = h[:, :L].copy(), h[:, L:].copy()
        h[:, :L], h[:, L:] = x + y, x - y
        h = h.reshape(-1)
        L *= 2
    return h / len(diag)


def _inicios(p, rng, arranques, beta_rampa):
    k = (np.arange(p) + 0.5) / p
    return [np.concatenate([0.8 * k, beta_rampa * (1 - k)])] + [rng.uniform(0, np.pi, 2 * p) for _ in range(arranques - 1)]


def qaoa_x(diag, n, p, arranques=4, maxiter=250, semilla=0):
    """QAOA con mezclador X sobre el Hamiltoniano diagonal `diag` (reescalado por su mayor
    coeficiente de Pauli), COBYLA con `arranques` puntos iniciales. Devuelve (probabilidades, escala)."""
    escala = np.abs(coef_pauli(diag)[1:]).max()
    d = diag / escala

    def f(th):
        psi = estado_qaoa(th, d, n)
        return float(np.real(np.vdot(psi, d * psi)))

    rng = np.random.default_rng(semilla)
    mejor = min((minimize(f, x0, method="COBYLA", options={"maxiter": maxiter})
                 for x0 in _inicios(p, rng, arranques, 0.8)), key=lambda r: r.fun)
    return np.abs(estado_qaoa(mejor.x, d, n)) ** 2, escala


def qaoa_xy(diag, n, K, p, arranques=4, maxiter=300, semilla=0):
    """QAOA con estado de Dicke y mezclador XY de grafo completo, exacto en el subespacio de |s| = K
    (en él, el mezclador es la matriz de adyacencia de «paneles a un intercambio»). Devuelve las
    probabilidades sobre los 2^n estados."""
    card = np.array([bin(x).count("1") for x in range(2 ** n)])
    idx = np.where(card == K)[0]
    pos = {int(x): k for k, x in enumerate(idx)}
    A = np.zeros((len(idx), len(idx)))
    for k, x in enumerate(idx):
        for i in range(n):
            for j in range(n):
                if (x >> i) & 1 and not (x >> j) & 1:
                    A[k, pos[int(x ^ (1 << i) ^ (1 << j))]] = 1.0
    autoval, V = np.linalg.eigh(A)
    d = diag[idx]
    d = d / np.abs(d - d.mean()).max()
    psi0 = np.full(len(idx), len(idx) ** -0.5, dtype=complex)

    def estado(th):
        q = len(th) // 2
        psi = psi0
        for k in range(q):
            psi = np.exp(-1j * th[k] * d) * psi
            psi = V @ (np.exp(-1j * th[q + k] * autoval) * (V.T @ psi))
        return psi

    def f(th):
        psi = estado(th)
        return float(np.real(np.vdot(psi, d * psi)))

    rng = np.random.default_rng(semilla)
    k = (np.arange(p) + 0.5) / p
    inicios = [np.concatenate([0.8 * k, 0.8 * (1 - k) / n])] + [rng.uniform(0, np.pi, 2 * p) for _ in range(arranques - 1)]
    mejor = min((minimize(f, x0, method="COBYLA", options={"maxiter": maxiter}) for x0 in inicios), key=lambda r: r.fun)
    probs = np.zeros(2 ** n)
    probs[idx] = np.abs(estado(mejor.x)) ** 2
    return probs
