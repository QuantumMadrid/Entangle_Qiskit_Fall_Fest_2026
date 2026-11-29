"""Métodos clásicos sobre el mismo problema (notebook 12).

Parte A, resolver el HUBO (el «buscador»): fuerza bruta, voraz, recocido simulado con
intercambios (el análogo clásico del mezclador XY) y ramificación y acotación, con el tiempo hasta
la solución TTS99 (Rønnow et al., Science 2014).

Parte B, elegir el panel (el «criterio»): información mutua individual (SelectKBest), mRMR, JMI,
LASSO, importancia en Random Forest y el panel del HUBO (versiones «basics» y Möbius).

Los polinomios son diccionarios {(i, j, ...): coeficiente} con la convención de
`src/hamiltoniano.py` (energía = suma de los coeficientes de los subconjuntos del panel; más baja
es mejor).
"""
import contextlib
from itertools import combinations

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, roc_auc_score

from .hamiltoniano import coeficientes_basics, normalizar_coeficientes
from .informacion import calcular_mi, informacion_mutua


# ============================================================================ HUBO
def coeficientes_mobius(MI, n):
    """Transformada de Möbius m(A) = Σ_{B⊆A} (-1)^{|A∖B|} I(X_B;Y), con signo de energía."""
    mu = dict(MI)
    mu[()] = 0.0
    return {A: -sum((-1) ** (len(A) - r) * mu[B] for r in range(len(A) + 1) for B in combinations(A, r))
            for A in MI if 0 < len(A) <= 3 and len(A) <= n}


def energia_panel(S, poli):
    """Energía de un panel: suma de los coeficientes de sus subconjuntos de 1, 2 y 3 variables."""
    S = tuple(sorted(S))
    return sum(poli.get(A, 0.0) for o in (1, 2, 3) for A in combinations(S, o))


# ============================================================================ Parte A: buscadores
def voraz(poli, n, K, verbose=True):
    """Añade en cada paso la variable que más baja la energía. Devuelve (panel, evaluaciones)."""
    S, evals = [], 0
    for _ in range(K):
        candidatos = []
        for i in range(n):
            if i not in S:
                candidatos.append((energia_panel(S + [i], poli), i))
                evals += 1
        e, i = min(candidatos)
        S.append(i)
        if verbose:
            print(f"   paso {len(S)}: añado el análisis {i}  ->  panel {sorted(S)}  E = {e:.4f}")
    return tuple(sorted(S)), evals


def recocido(poli, n, K, pasos, rng, beta0=1.0, beta1=60.0):
    """Recocido simulado con intercambios (sacar una variable y meter otra), β lineal de beta0 a
    beta1. Devuelve el mejor panel visitado."""
    S = list(rng.choice(n, K, replace=False))
    e = energia_panel(S, poli)
    mejor, e_mejor = tuple(sorted(S)), e
    for t in range(pasos):
        beta = beta0 + (beta1 - beta0) * t / max(pasos - 1, 1)
        fuera = [i for i in range(n) if i not in S]
        a, b = rng.integers(K), fuera[rng.integers(len(fuera))]
        S2 = S.copy()
        S2[a] = b
        e2 = energia_panel(S2, poli)
        if e2 <= e or rng.random() < np.exp(-beta * (e2 - e)):
            S, e = S2, e2
            if e < e_mejor:
                mejor, e_mejor = tuple(sorted(S)), e
    return mejor


def tts99(coste, P):
    """Coste para acertar con un 99 % de seguridad repitiendo un intento de coste `coste` y
    probabilidad de éxito P: coste · ln(0,01) / ln(1 - P)."""
    if P <= 0:
        return np.inf
    if P >= 0.99:
        return float(coste)
    return coste * np.log(0.01) / np.log(1 - P)


def ramificacion_y_acotacion(poli, n, K):
    """Óptimo exacto con poda. Cota inferior de un nodo: cada término suma c si todas sus variables
    están incluidas, 0 si alguna está excluida, y min(c, 0) si quedan sin decidir.
    Devuelve (panel, energía, nodos explorados)."""
    terminos = [(set(A), c) for A, c in poli.items() if len(A) > 0]
    mejor = {"E": np.inf, "S": None}
    nodos = [0]

    def cota(incl, excl):
        lb = 0.0
        for A, c in terminos:
            if A & excl:
                continue
            lb += c if A <= incl else min(c, 0.0)
        return lb

    def rama(i, incl, excl):
        nodos[0] += 1
        if len(incl) == K:
            e = energia_panel(incl, poli)
            if e < mejor["E"]:
                mejor.update(E=e, S=tuple(sorted(incl)))
            return
        if i == n or len(incl) + (n - i) < K:
            return
        if cota(incl, excl) >= mejor["E"]:
            return
        rama(i + 1, incl | {i}, excl)
        rama(i + 1, incl, excl | {i})

    rama(0, set(), set())
    return mejor["S"], mejor["E"], nodos[0]


# ============================================================================ Parte B: selección
def poli_hubo(X, y, version="basics"):
    MI = calcular_mi(X, y)
    n = X.shape[1]
    return normalizar_coeficientes(coeficientes_basics(MI, n) if version == "basics" else coeficientes_mobius(MI, n))


def sel_mi(Xt, yt, K):
    mi = [informacion_mutua(Xt[:, i], yt) for i in range(Xt.shape[1])]
    return tuple(sorted(int(i) for i in np.argsort(mi)[::-1][:K]))


def sel_mrmr(Xt, yt, K):
    n = Xt.shape[1]
    rel = [informacion_mutua(Xt[:, i], yt) for i in range(n)]
    S = [int(np.argmax(rel))]
    while len(S) < K:
        punt = {i: rel[i] - np.mean([informacion_mutua(Xt[:, i], Xt[:, j]) for j in S]) for i in range(n) if i not in S}
        S.append(max(punt, key=punt.get))
    return tuple(sorted(int(i) for i in S))


def sel_jmi(Xt, yt, K):
    n = Xt.shape[1]
    rel = [informacion_mutua(Xt[:, i], yt) for i in range(n)]
    S = [int(np.argmax(rel))]
    while len(S) < K:
        punt = {i: sum(informacion_mutua(Xt[:, [i, j]], yt) for j in S) for i in range(n) if i not in S}
        S.append(max(punt, key=punt.get))
    return tuple(sorted(int(i) for i in S))


def sel_lasso(Xt, yt, K):
    m = LogisticRegression(penalty="l1", solver="liblinear", C=0.5).fit(Xt, yt)
    return tuple(sorted(int(i) for i in np.argsort(np.abs(m.coef_[0]))[::-1][:K]))


def sel_rf(Xt, yt, K):
    m = RandomForestClassifier(n_estimators=300, random_state=42, n_jobs=-1).fit(Xt, yt)
    return tuple(sorted(int(i) for i in np.argsort(m.feature_importances_)[::-1][:K]))


def sel_hubo(Xt, yt, K, version="basics"):
    """Óptimo exacto del HUBO calculado con estos pacientes (ramificación y acotación)."""
    return ramificacion_y_acotacion(poli_hubo(Xt, yt, version), Xt.shape[1], K)[0]


METODOS_SELECCION = {
    "Todos": lambda Xt, yt, K: tuple(range(Xt.shape[1])),
    "MI individual": sel_mi,
    "mRMR": sel_mrmr,
    "JMI": sel_jmi,
    "LASSO": sel_lasso,
    "Importancia RF": sel_rf,
    "HUBO basics": sel_hubo,
    "HUBO Möbius": lambda Xt, yt, K: sel_hubo(Xt, yt, K, "mobius"),
}


def evaluar_panel(S, Xtr, ytr, Xte, yte, modelo):
    """AUC, sensibilidad y especificidad en prueba con Random Forest ("RF") o regresión logística."""
    clf = (RandomForestClassifier(n_estimators=300, random_state=42, n_jobs=-1) if modelo == "RF"
           else LogisticRegression(max_iter=1000))
    clf.fit(Xtr[:, list(S)], ytr)
    prob = clf.predict_proba(Xte[:, list(S)])[:, 1]
    tn, fp, fn, tp = confusion_matrix(yte, prob >= 0.5).ravel()
    return roc_auc_score(yte, prob), tp / (tp + fn), tn / (tn + fp)


def silencio():
    """Contexto que oculta la salida (para repetir métodos verbosos)."""
    return contextlib.redirect_stdout(None)
