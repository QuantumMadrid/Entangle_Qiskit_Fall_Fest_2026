"""VQE para la selección de paneles (notebooks 10 y 11).

Dos ansatz:

- **`real_amplitudes`** de Qiskit (notebook 10). No conserva el número de variables: la restricción
  se impone con la penalización λ(Σs - K)² y la energía se lee de una tabla de los 2^n estados.
- **De peso fijo** (notebook 11). Parte de K unos y aplica capas en ladrillo de rotaciones de
  Givens entre cúbits vecinos. Cada rotación mueve un uno a su vecino, así que el estado es siempre
  una combinación de paneles de exactamente K variables. Por eso se puede simular de forma exacta en
  el subespacio de C(n, K) paneles, también con 38 cúbits, y en el chip basta con post-seleccionar.

Optimización: SPSA (Spall 1998) con coste CVaR_α (Barkoutsos et al., Quantum 4, 256, 2020), y
QNSPSA (Gacon et al., Quantum 5, 567, 2021) con presupuesto de circuitos para comparar con ruido.

Convención de bits: el índice entero de un estado tiene el bit q igual al cúbit q, la misma que
Qiskit usa en `Statevector` y en las cadenas de cuentas (cúbit 0 a la derecha).
"""
from itertools import combinations

import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit import ParameterVector
from qiskit.quantum_info import SparsePauliOp


# ============================================================================ subespacio de paneles
class EspacioPaneles:
    """Los C(n, K) paneles de K variables entre n, con su índice entero y su posición."""

    def __init__(self, n, K):
        self.n, self.K = n, K
        self.paneles = np.array(list(combinations(range(n), K)))
        self.enteros = (1 << self.paneles).sum(1)
        self.pos = {int(x): i for i, x in enumerate(self.enteros)}

    def __len__(self):
        return len(self.paneles)


def energias_de_paneles(espacio, A, B, C):
    """Energía de datos de cada panel (A, B, C de `src.gallstone.matrices`)."""
    from .gallstone import energias_paneles
    return energias_paneles(espacio.paneles, A, B, C)


# ============================================================================ ansatz de peso fijo
def pares_ladrillo(n, capas):
    """Parejas de vecinos (q, q+1) en capas en ladrillo: pares y luego impares, `capas` veces."""
    pares = []
    for _ in range(capas):
        pares += [(q, q + 1) for q in range(0, n - 1, 2)]
        pares += [(q, q + 1) for q in range(1, n - 1, 2)]
    return pares


def posiciones_iniciales(n, K):
    """Cúbits con un 1 en el estado inicial: K unos repartidos a lo largo de la cadena."""
    return [int(round(i * n / K)) for i in range(K)]


def ansatz_peso_fijo(n, K, capas):
    """Circuito de Qiskit: X en las posiciones iniciales y una rotación de Givens por pareja
    (CX · CRY(θ) · CX). Devuelve (circuito, ParameterVector)."""
    pares = pares_ladrillo(n, capas)
    th = ParameterVector("θ", len(pares))
    qc = QuantumCircuit(n)
    for q in posiciones_iniciales(n, K):
        qc.x(q)
    for t, (a, b) in zip(th, pares):
        qc.cx(a, b)
        qc.cry(t, b, a)
        qc.cx(a, b)
    return qc, th


class SimPesoFijo:
    """Simulación exacta del ansatz de peso fijo en el subespacio de paneles (mismo orden que
    `espacio.paneles`). Coincide con `Statevector` del circuito de `ansatz_peso_fijo`."""

    def __init__(self, espacio, capas):
        self.espacio = espacio
        n, K = espacio.n, espacio.K
        self.pares = pares_ladrillo(n, capas)
        ent = espacio.enteros
        self.idx = {}
        for a, b in set(self.pares):
            ba, bb = (ent >> a) & 1, (ent >> b) & 1
            i10 = np.where((ba == 1) & (bb == 0))[0]
            i01 = np.array([espacio.pos[int(x)] for x in ent[i10] ^ (1 << a) ^ (1 << b)], dtype=np.int64)
            self.idx[(a, b)] = (i10, i01)
        self.inicio = posiciones_iniciales(n, K)
        self.i0 = espacio.pos[sum(1 << q for q in self.inicio)]
        self.num_param = len(self.pares)

    def amplitudes(self, theta):
        psi = np.zeros(len(self.espacio))
        psi[self.i0] = 1.0
        for t, ab in zip(theta, self.pares):
            i10, i01 = self.idx[ab]
            cs, sn = np.cos(t / 2), np.sin(t / 2)
            v10, v01 = psi[i10].copy(), psi[i01].copy()
            psi[i10] = cs * v10 + sn * v01            # |10> -> cos|10> - sin|01>
            psi[i01] = -sn * v10 + cs * v01           # |01> -> cos|01> + sin|10>
        return psi

    def probabilidades(self, theta):
        return self.amplitudes(theta) ** 2


def cuentas_a_paneles(cuentas, espacio):
    """Cuentas de Qiskit {cadena: n} -> (vector de cuentas por panel, nº de disparos sin K unos)."""
    v = np.zeros(len(espacio), dtype=np.int64)
    invalidos = 0
    for cad, m in cuentas.items():
        x = int(cad, 2) if isinstance(cad, str) else int(cad)
        if x in espacio.pos:
            v[espacio.pos[x]] += m
        else:
            invalidos += m
    return v, invalidos


# ============================================================================ costes
def cvar_cuentas(cuentas, E, alpha):
    """CVaR_α de un vector de cuentas por estado (mismo orden que E)."""
    xs = np.nonzero(cuentas)[0]
    xs = xs[np.argsort(E[xs])]
    m = int(np.ceil(alpha * cuentas.sum()))
    total, quedan = 0.0, m
    for x in xs:
        t = min(cuentas[x], quedan)
        total += t * E[x]
        quedan -= t
        if quedan == 0:
            break
    return total / m


def cvar_exacto(prob, E, alpha):
    """CVaR_α de una distribución exacta."""
    o = np.argsort(E)
    acum = np.minimum(np.cumsum(prob[o]), alpha)
    pesos = np.clip(acum - np.concatenate(([0], acum[:-1])), 0, None)
    return float(pesos @ E[o]) / alpha


def cvar_disparos(cuentas, E_tabla, alpha):
    """CVaR_α de cuentas de Qiskit {cadena: n}, con la energía leída de una tabla de 2^n estados."""
    xs = np.array([int(k, 2) for k in cuentas])
    ns = np.array(list(cuentas.values()))
    o = np.argsort(E_tabla[xs])
    xs, ns = xs[o], ns[o]
    m = int(np.ceil(alpha * ns.sum()))
    tomados = np.minimum(ns, np.maximum(m - np.concatenate(([0], np.cumsum(ns)[:-1])), 0))
    return float(tomados @ E_tabla[xs]) / m


def energia_media_disparos(cuentas, E_tabla):
    xs = np.array([int(k, 2) for k in cuentas])
    ns = np.array(list(cuentas.values()))
    return float(ns @ E_tabla[xs]) / ns.sum()


def bits_a_vector(cadena):
    """Cadena de Qiskit (cúbit 0 a la derecha) -> vector s con s[q] = cúbit q."""
    return np.array([int(ch) for ch in reversed(cadena)], dtype=int)


def hamiltoniano_pauli(a, b, c, n, K, lam):
    """SparsePauliOp del HUBO con penalización: cada monomio Π s_i con s_i = (1 - Z_i)/2."""
    pauli = {}

    def expandir(indices, peso):
        g = len(indices)
        for r in range(g + 1):
            for sub in combinations(indices, r):
                pauli[sub] = pauli.get(sub, 0.0) + peso * (-1) ** r / 2 ** g

    expandir((), lam * K ** 2)
    for i in range(n):
        expandir((i,), -a[i] + lam * (1 - 2 * K))
    for i, j in combinations(range(n), 2):
        expandir((i, j), -b.get((i, j), 0.0) + 2 * lam)
    for idx, v in c.items():
        expandir(idx, -v)
    lista = [("Z" * len(idx), list(idx), coef) for idx, coef in pauli.items() if abs(coef) > 1e-12]
    return SparsePauliOp.from_sparse_list(lista, num_qubits=n)


# ============================================================================ análisis
def analizar_distribucion(prob, E, fraccion=0.95, casi=(), i_opt=None):
    """Estados más probables hasta sumar `fraccion`, y el de menor energía entre ellos.

    prob y E en el mismo orden (paneles o 2^n estados). Devuelve un diccionario con n95, el índice
    y la energía del mejor, su puesto entre todos por energía, P(óptimo) y P(casi óptimo)."""
    o = np.argsort(-prob)
    n95 = int(np.searchsorted(np.cumsum(prob[o]), fraccion) + 1)
    top = o[:n95]
    i_min = int(top[np.argmin(E[top])])
    puesto = int(np.searchsorted(np.sort(E), E[i_min])) + 1
    return dict(n95=n95, top=top, i_min=i_min, E_min=float(E[i_min]), puesto=puesto,
                es_opt=(i_opt is not None and i_min == i_opt),
                P_opt=float(prob[i_opt]) if i_opt is not None else np.nan,
                P_casi=float(sum(prob[i] for i in casi)))


# ============================================================================ optimizadores
def spsa(f, x0, iters, rng, c0=0.2, paso_inicial=0.2):
    """SPSA con los exponentes de Spall (0,602 y 0,101). La ganancia a se calibra para que el
    primer paso mueva los ángulos ≈ `paso_inicial` rad. Devuelve (x, historia del coste)."""
    A = 0.1 * iters
    g0 = np.mean([abs(f(x0 + c0 * d) - f(x0 - c0 * d)) / (2 * c0) for d in rng.choice([-1, 1], size=(10, len(x0)))])
    a0 = paso_inicial * (1 + A) ** 0.602 / max(g0, 1e-12)
    x = np.array(x0, float)
    historia = []
    for k in range(iters):
        ak, ck = a0 / (k + 1 + A) ** 0.602, c0 / (k + 1) ** 0.101
        d = rng.choice([-1, 1], size=len(x))
        f_mas, f_menos = f(x + ck * d), f(x - ck * d)
        x = x - ak * (f_mas - f_menos) / (2 * ck) * d
        historia.append(0.5 * (f_mas + f_menos))
    return x, historia


class CosteRuidoso:
    """Coste CVaR y fidelidades como se medirían en el chip, con ruido despolarizante global:
    el chip da el estado correcto con probabilidad F y ruido uniforme sobre los 2^n estados con 1 - F.
    Solo cuentan los disparos con K unos (post-selección). Cuenta las evaluaciones en `n_eval`."""

    def __init__(self, sim, E, F, rng, shots, alpha):
        self.sim, self.E, self.F, self.rng = sim, E, F, rng
        self.shots, self.alpha = shots, alpha
        self.n = sim.espacio.n
        self.n_eval = 0

    def coste(self, theta):
        self.n_eval += 1
        p = self.sim.probabilidades(theta)
        p = p / p.sum()
        q = self.F * p + (1 - self.F) / 2 ** self.n
        cuentas = self.rng.multinomial(self.shots, np.append(q, max(0.0, 1 - q.sum())))[:-1]
        return 0.0 if cuentas.sum() == 0 else cvar_cuentas(cuentas, self.E, self.alpha)

    def fidelidad(self, t1, t2):
        self.n_eval += 1
        f = float(self.sim.amplitudes(t1) @ self.sim.amplitudes(t2)) ** 2
        F2 = self.F ** 2                       # circuito compute-uncompute: doble profundidad
        return self.rng.binomial(self.shots, F2 * f + (1 - F2) / 2 ** self.n) / self.shots


def _ganancias(k, a, c, A):
    return a / (k + 1 + A) ** 0.602, c / (k + 1) ** 0.101


def spsa_presupuesto(cr, x0, presupuesto, rng, c=0.2, paso=0.2, n_calib=10, traza=None, evaluar=None):
    """SPSA con un presupuesto de circuitos (2 por iteración). Si se pasan `traza` (lista) y
    `evaluar` (θ -> número), cada 10 iteraciones añade (circuitos gastados, evaluar(θ))."""
    x = np.array(x0, float)
    d = len(x)
    n_iter = (presupuesto - 2 * n_calib) // 2
    A = 0.1 * n_iter
    g = np.mean([abs(cr.coste(x + c * D) - cr.coste(x - c * D)) / (2 * c) for D in rng.choice([-1, 1], size=(n_calib, d))])
    a = paso * (A + 1) ** 0.602 / max(g, 1e-12)
    for k in range(n_iter):
        ak, ck = _ganancias(k, a, c, A)
        D = rng.choice([-1, 1], size=d)
        x = x - ak * (cr.coste(x + ck * D) - cr.coste(x - ck * D)) / (2 * ck) * D
        if traza is not None and k % 10 == 0:
            traza.append((cr.n_eval, evaluar(x)))
    return x


def metrica_2spsa(cr, x, ck, rng):
    """Estimación de la métrica de Fubini-Study con 4 fidelidades (2-SPSA)."""
    d = len(x)
    D1, D2 = rng.choice([-1, 1], size=(2, d))
    dF = (cr.fidelidad(x, x + ck * D1 + ck * D2) - cr.fidelidad(x, x + ck * D1)
          - cr.fidelidad(x, x - ck * D1 + ck * D2) + cr.fidelidad(x, x - ck * D1))
    return -0.5 * dF / (2 * ck ** 2) * (np.outer(D1, D2) + np.outer(D2, D1)) / 2


def regularizar(G, beta=0.01):
    w, V = np.linalg.eigh((G + G.T) / 2)
    return (V * np.abs(w)) @ V.T + beta * np.eye(len(G))


def qnspsa_presupuesto(cr, x0, presupuesto, rng, c=0.2, paso=0.2, n_calib=10, beta=0.01, traza=None, evaluar=None):
    """QNSPSA (6 circuitos por iteración: 2 de coste y 4 fidelidades), con la misma calibración
    del paso que `spsa_presupuesto`. Misma estructura que `src/optimizadores.py`."""
    x = np.array(x0, float)
    d = len(x)
    G = np.zeros((d, d))
    grads = []
    for i in range(n_calib):
        G = G + (metrica_2spsa(cr, x, c, rng) - G) / (i + 1)
        D = rng.choice([-1, 1], size=d)
        grads.append((cr.coste(x + c * D) - cr.coste(x - c * D)) / (2 * c) * D)
    Greg = regularizar(G, beta)
    paso_med = np.mean([np.linalg.norm(np.linalg.solve(Greg, g)) / np.sqrt(d) for g in grads])
    n_iter = (presupuesto - 6 * n_calib) // 6
    A = 0.1 * n_iter
    a = paso * (A + 1) ** 0.602 / max(paso_med, 1e-12)
    n_med = n_calib
    for k in range(n_iter):
        ak, ck = _ganancias(k, a, c, A)
        D = rng.choice([-1, 1], size=d)
        g = (cr.coste(x + ck * D) - cr.coste(x - ck * D)) / (2 * ck) * D
        G = G + (metrica_2spsa(cr, x, ck, rng) - G) / (n_med + 1)
        n_med += 1
        x = x - ak * np.linalg.solve(regularizar(G, beta), g)
        if traza is not None and k % 4 == 0:
            traza.append((cr.n_eval, evaluar(x)))
    return x
