"""Prueba aislada: HUBO + Random Forest frente a métodos que eligen panel y clasificador a la vez.
Datos SINTÉTICOS generados aquí (XOR de los análisis 0,1,2 con 5 % de ruido), no los del proyecto.

Métodos (todos con K = 4 y eligiendo SOLO con los datos de entrenamiento de cada reparto):
  - HUBO basics: información mutua de análisis, parejas y tríos; mínimo exacto entre los 210 paneles.
  - Wrapper exhaustivo: AUC de Random Forest con validación cruzada interna en los 210 paneles.
  - Wrapper voraz (hacia delante): añade el análisis que más sube el AUC interno, hasta 4.
Después, cada panel se evalúa con Random Forest en el 30 % de prueba.
"""
import time
from itertools import combinations
import numpy as np
from sklearn.model_selection import StratifiedShuffleSplit, StratifiedKFold, cross_val_score
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score

K = 4
N_REP = 10
SEED = 0


def rf():
    return RandomForestClassifier(n_estimators=100, random_state=SEED, n_jobs=-1)


# ---------- Información mutua discreta (en bits) ----------
def info_mutua(X, y, cols):
    """I(X_cols ; Y) con frecuencias empíricas. X binaria."""
    codigo = np.zeros(len(y), dtype=int)
    for c in cols:
        codigo = 2 * codigo + X[:, c]
    n = len(y)
    I = 0.0
    for v in np.unique(codigo):
        mv = codigo == v
        pv = mv.mean()
        for t in (0, 1):
            pvt = np.mean(mv & (y == t))
            if pvt > 0:
                I += pvt * np.log2(pvt / (pv * np.mean(y == t)))
    return I


def seleccion_hubo(X, y, K):
    n = X.shape[1]
    a = {i: info_mutua(X, y, [i]) for i in range(n)}
    Ip = {p: info_mutua(X, y, list(p)) for p in combinations(range(n), 2)}
    b = {p: Ip[p] - max(a[p[0]], a[p[1]]) for p in Ip}
    c = {}
    for t in combinations(range(n), 3):
        It = info_mutua(X, y, list(t))
        c[t] = It - max(Ip[q] for q in combinations(t, 2))

    def energia(S):
        return -(sum(a[i] for i in S)
                 + sum(b[p] for p in combinations(S, 2))
                 + sum(c[t] for t in combinations(S, 3)))

    return min(combinations(range(n), K), key=energia)


def auc_interno(X, y, cols):
    # Versión ligera para que quepa en tiempo: 3 pliegues y 30 árboles en la búsqueda
    # (la evaluación final usa 100 árboles).
    cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=SEED)
    modelo = RandomForestClassifier(n_estimators=30, random_state=SEED, n_jobs=-1)
    return cross_val_score(modelo, X[:, list(cols)], y, cv=cv, scoring="roc_auc").mean()


def seleccion_exhaustiva(X, y, K):
    return max(combinations(range(X.shape[1]), K), key=lambda S: auc_interno(X, y, S))


def seleccion_voraz(X, y, K):
    elegidos = []
    for _ in range(K):
        resto = [j for j in range(X.shape[1]) if j not in elegidos]
        mejor = max(resto, key=lambda j: auc_interno(X, y, elegidos + [j]))
        elegidos.append(mejor)
    return tuple(sorted(elegidos))


if __name__ == "__main__":
    rng = np.random.default_rng(1)
    X = rng.integers(0, 2, size=(1000, 10))
    y = X[:, 0] ^ X[:, 1] ^ X[:, 2]
    y = np.where(rng.random(1000) < 0.05, 1 - y, y)

    metodos = {"HUBO + RF": seleccion_hubo,
               "Wrapper exhaustivo": seleccion_exhaustiva,
               "Wrapper voraz": seleccion_voraz}
    res = {m: {"auc": [], "t": [], "ok": 0, "paneles": []} for m in metodos}

    sss = StratifiedShuffleSplit(n_splits=N_REP, test_size=0.3, random_state=SEED)
    for r, (tr, te) in enumerate(sss.split(X, y)):
        for m, f in metodos.items():
            t0 = time.perf_counter()
            S = f(X[tr], y[tr], K)
            res[m]["t"].append(time.perf_counter() - t0)
            modelo = rf().fit(X[tr][:, list(S)], y[tr])
            res[m]["auc"].append(roc_auc_score(y[te], modelo.predict_proba(X[te][:, list(S)])[:, 1]))
            res[m]["ok"] += {0, 1, 2} <= set(S)
            res[m]["paneles"].append(S)
        print(f"reparto {r + 1}/{N_REP} hecho", flush=True)

    print()
    print(f"{'Método':20s} {'AUC prueba':>16s} {'contiene 0,1,2':>15s} {'tiempo medio (s)':>17s}")
    for m, d in res.items():
        print(f"{m:20s} {np.mean(d['auc']):.3f} ± {np.std(d['auc']):.3f}   "
              f"{d['ok']:>6d}/{N_REP}       {np.mean(d['t']):>10.2f}")
    print()
    for m, d in res.items():
        print(m, d["paneles"])
