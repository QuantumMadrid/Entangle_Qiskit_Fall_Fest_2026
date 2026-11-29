"""Optimizadores clásicos para el QAOA con contabilidad de evaluaciones de circuito.

COBYLA y Powell vienen de SciPy (valores por defecto). SPSA y QNSPSA están implementados aquí
(`qiskit_algorithms` está deprecado y no usa los primitivos V2), lo que además permite contar
exactamente los circuitos que gasta cada uno, incluidas las fidelidades de QNSPSA.

Hiperparámetros de SPSA/QNSPSA ajustados en 5 arranques independientes de los de la comparación:
el paisaje del QAOA-XY es muy oscilatorio en gamma y pasos de 0,2 rad fallaban casi siempre.
"""
import time

import numpy as np
from scipy.optimize import minimize

from . import config


def _ganancias(k, a, c, A, alpha=0.602, gamma=0.101):
    """Sucesiones de Spall: a_k = a/(k+1+A)^alpha, c_k = c/(k+1)^gamma."""
    return a / (k + 1 + A) ** alpha, c / (k + 1) ** gamma


def spsa(f, x0, presupuesto, rng, c=0.3, paso_objetivo=0.01, n_calib=10, registrar=None):
    """SPSA (Spall 1998). Calibra `a` para que el primer paso mida ~`paso_objetivo` rad.

    Coste: 2 evaluaciones por calibración y por iteración.
    """
    x = np.array(x0, float)
    d = len(x)
    n_iter = (presupuesto - 2 * n_calib) // 2
    A = 0.1 * n_iter
    g_med = np.mean([abs(f(x + c * D) - f(x - c * D)) / (2 * c)
                     for D in rng.choice([-1, 1], size=(n_calib, d))])
    a = paso_objetivo * (A + 1) ** 0.602 / max(g_med, 1e-12)
    for k in range(n_iter):
        ak, ck = _ganancias(k, a, c, A)
        D = rng.choice([-1, 1], size=d)
        x = x - ak * (f(x + ck * D) - f(x - ck * D)) / (2 * ck) * D
        if registrar:
            registrar(x)
    return x


def estimar_metrica(fid, x, ck, rng):
    """Estimación 2-SPSA del tensor de Fubini-Study g = -1/2 Hess_y F(x, y)|_{y=x}
    con 4 evaluaciones de fidelidad."""
    d = len(x)
    D1, D2 = rng.choice([-1, 1], size=(2, d))
    dF = (fid(x, x + ck * D1 + ck * D2) - fid(x, x + ck * D1)
          - fid(x, x - ck * D1 + ck * D2) + fid(x, x - ck * D1))
    hess = dF / (2 * ck**2) * (np.outer(D1, D2) + np.outer(D2, D1)) / 2
    return -0.5 * hess


def regularizar(G, beta=0.01):
    """sqrt(G^2) + beta*I: métrica definida positiva (Gacon et al.)."""
    w, V = np.linalg.eigh((G + G.T) / 2)
    return (V * np.abs(w)) @ V.T + beta * np.eye(len(G))


def qnspsa(f, fid, x0, presupuesto, rng, c=0.3, paso_objetivo=0.03, n_calib=10, beta=0.01,
           registrar=None):
    """QNSPSA (Gacon, Zoufal, Carleo, Woerner, Quantum 5, 567, 2021).

    Gradiente SPSA precondicionado con una media móvil de la estimación 2-SPSA de la métrica.
    Coste: 2 evaluaciones de coste + 4 de fidelidad por iteración (y por calibración).
    """
    x = np.array(x0, float)
    d = len(x)
    coste_iter = 6
    G = np.zeros((d, d))
    gradientes = []
    for i in range(n_calib):
        G = G + (estimar_metrica(fid, x, c, rng) - G) / (i + 1)
        D = rng.choice([-1, 1], size=d)
        gradientes.append((f(x + c * D) - f(x - c * D)) / (2 * c) * D)
    Greg = regularizar(G, beta)
    paso_med = np.mean([np.linalg.norm(np.linalg.solve(Greg, g)) / np.sqrt(d) for g in gradientes])
    n_iter = (presupuesto - coste_iter * n_calib) // coste_iter
    A = 0.1 * n_iter
    a = paso_objetivo * (A + 1) ** 0.602 / max(paso_med, 1e-12)
    n_med = n_calib
    for k in range(n_iter):
        ak, ck = _ganancias(k, a, c, A)
        D = rng.choice([-1, 1], size=d)
        g = (f(x + ck * D) - f(x - ck * D)) / (2 * ck) * D
        G = G + (estimar_metrica(fid, x, ck, rng) - G) / (n_med + 1)
        n_med += 1
        x = x - ak * np.linalg.solve(regularizar(G, beta), g)
        if registrar:
            registrar(x)
    return x


def metrica_fubini_study_exacta(problema, x, h=1e-5):
    """Tensor métrico exacto por diferencias finitas sobre el statevector (para validar)."""
    psi = problema.sim.estado(x)
    dpsi = [(problema.sim.estado(x + h * e) - problema.sim.estado(x - h * e)) / (2 * h)
            for e in np.eye(len(x))]
    return np.array([[(np.vdot(a, b) - np.vdot(a, psi) * np.vdot(psi, b)).real for b in dpsi]
                     for a in dpsi])


def correr_optimizador(nombre, problema, x0, presupuesto=config.PRESUPUESTO, shots=None, semilla=0):
    """Ejecuta un optimizador sobre un `ProblemaQAOA` contando evaluaciones de circuito.

    shots=None: coste exacto; shots=S: coste estimado con S disparos (ruido de muestreo).
    La traza guarda (evaluaciones gastadas, coste EXACTO del punto que el optimizador daría como
    respuesta en ese momento); el optimizador no la ve, es solo para analizar.
    """
    rng = np.random.default_rng(semilla)
    n_eval = [0]
    traza = [(0, problema.coste(np.asarray(x0, float)))]
    mejor = dict(f=np.inf, x=np.array(x0, float))

    def f(th):
        n_eval[0] += 1
        v = problema.coste(th, shots, rng)
        if nombre in ("COBYLA", "Powell"):  # devuelven el mejor punto observado
            if v < mejor["f"]:
                mejor.update(f=v, x=np.array(th, float))
            traza.append((n_eval[0], problema.coste(mejor["x"])))
        return v

    def fid(t1, t2):
        n_eval[0] += 1
        return problema.fidelidad(t1, t2, shots, rng)

    def registrar(x):
        traza.append((n_eval[0], problema.coste(x)))

    t0 = time.perf_counter()
    if nombre == "COBYLA":
        x = minimize(f, x0, method="COBYLA", options={"maxiter": presupuesto}).x
    elif nombre == "Powell":
        x = minimize(f, x0, method="Powell", options={"maxfev": presupuesto}).x
    elif nombre == "SPSA":
        x = spsa(f, x0, presupuesto, rng, registrar=registrar)
    elif nombre == "QNSPSA":
        x = qnspsa(f, fid, x0, presupuesto, rng, registrar=registrar)
    else:
        raise ValueError(f"optimizador desconocido: {nombre}")
    return dict(x=np.asarray(x), n_eval=n_eval[0], traza=np.array(traza),
                tiempo=time.perf_counter() - t0)
