"""DCQO (Digitized Counterdiabatic Quantum Optimization) para el HUBO de selección de variables
(notebook 13, exploratorio).

Reimplementación en Qiskit, en simulación, de la idea del paper de referencia (selección de
variables con HUBO en hardware de iones atrapados):

- HUBO desde información mutua en espines Z: h_i = w1·MI(X_i;y) (con penalización «hinge» si la
  relevancia es baja), J_ij = w2·MI(X_i;X_j) (redundancia), K_ijk = -w3·MI cíclica de orden 3.
- Evolución adiabática trotterizada H_ad(λ) = (1-λ)H_i + λH_f, H_i = -Σ X_i, más el término
  contradiabático de primer orden A = iα(λ)[H_i, H_f] (el conmutador no depende de λ).
- Postprocesado del paper: fracción ρ de muestras de menor energía, probabilidad de inclusión de
  cada variable y umbral δ.

Convención: bit 1 <-> Z = -1 <-> variable seleccionada; columna i = cúbit i.
"""
import itertools

import numpy as np
import pandas as pd
from qiskit import transpile
from qiskit.circuit import QuantumCircuit
from qiskit.circuit.library import PauliEvolutionGate, qaoa_ansatz
from qiskit.quantum_info import SparsePauliOp, Statevector
from qiskit.synthesis import LieTrotter
from scipy.optimize import minimize
from sklearn.metrics import mutual_info_score
from sklearn.preprocessing import KBinsDiscretizer


# ============================================================================ datos de juguete
def toy_dataset(n_muestras=600, semilla=7):
    """8 variables: a, b, d informativas (y depende de a + b + 0,8·d), a_copy y d_copy redundantes,
    xor_ab = signo(a)·signo(b) (dependencia de orden 3) y dos de ruido puro."""
    rng = np.random.default_rng(semilla)
    a, b, d = rng.normal(size=(3, n_muestras))
    y = ((a + b + 0.8 * d + 0.5 * rng.normal(size=n_muestras)) > 0).astype(int)
    f = {"a": a, "b": b, "d": d,
         "a_copy": a + 0.15 * rng.normal(size=n_muestras),
         "d_copy": d + 0.15 * rng.normal(size=n_muestras),
         "xor_ab": np.sign(a) * np.sign(b) + 0.2 * rng.normal(size=n_muestras),
         "noise1": rng.normal(size=n_muestras),
         "noise2": rng.normal(size=n_muestras)}
    df = pd.DataFrame(f)
    df["target"] = y
    return df


# ============================================================================ HUBO
def discretizar(X, bins=4):
    return KBinsDiscretizer(bins, encode="ordinal", strategy="quantile").fit_transform(X).astype(int)


def construir_hubo(X, y, w1=1.0, w2=0.5, w3=0.3, lam=1.0, tau=0.3, bins=4, norm="per_order"):
    """(h, J, K) del HUBO en espines. norm="global" usa un único min-max (como el paper);
    "per_order", uno por orden de interacción."""
    n = X.shape[1]
    Xd = discretizar(X, bins)
    mi1 = np.array([mutual_info_score(Xd[:, i], y) for i in range(n)])
    mi2 = {(i, j): mutual_info_score(Xd[:, i], Xd[:, j]) for i, j in itertools.combinations(range(n), 2)}
    mi3 = {}
    for i, j, k in itertools.combinations(range(n), 3):
        m = lambda a, b, c: mutual_info_score(Xd[:, a] * bins + Xd[:, b], Xd[:, c])
        mi3[(i, j, k)] = (m(i, j, k) + m(i, k, j) + m(j, k, i)) / 3

    def mm(v):
        v = np.asarray(v, float)
        return (v - v.min()) / (v.max() - v.min() + 1e-12)

    if norm == "global":
        todos = np.concatenate([mi1, list(mi2.values()), list(mi3.values())])
        lo, hi = todos.min(), todos.max()
        n1 = (mi1 - lo) / (hi - lo)
        n2 = {k: (v - lo) / (hi - lo) for k, v in mi2.items()}
        n3 = {k: (v - lo) / (hi - lo) for k, v in mi3.items()}
    else:
        n1 = mm(mi1)
        n2 = dict(zip(mi2.keys(), mm(list(mi2.values()))))
        n3 = dict(zip(mi3.keys(), mm(list(mi3.values()))))
    h = w1 * n1 + np.where(n1 < tau, -lam * ((tau - n1) / tau) ** 2, 0.0)
    J = {k: w2 * v for k, v in n2.items()}
    K = {k: -w3 * v for k, v in n3.items()}
    return h, J, K


def hubo_a_pauli(h, J, K):
    n = len(h)
    t = [("Z", [i], h[i]) for i in range(n)]
    t += [("ZZ", list(k), v) for k, v in J.items()] + [("ZZZ", list(k), v) for k, v in K.items()]
    return SparsePauliOp.from_sparse_list(t, num_qubits=n)


def energias(h, J, K, bits):
    """Energía de cada fila de `bits` (1 = seleccionada, Z = -1)."""
    z = 1 - 2 * np.asarray(bits)
    E = z @ h
    for (i, j), v in J.items():
        E = E + v * z[:, i] * z[:, j]
    for (i, j, k), v in K.items():
        E = E + v * z[:, i] * z[:, j] * z[:, k]
    return E


# ============================================================================ DCQO
def _producto(A, B):
    """Traza normalizada Tr(AB)/2^n de dos operadores de Pauli."""
    a = dict(zip(A.simplify().paulis.to_labels(), A.simplify().coeffs))
    b = dict(zip(B.simplify().paulis.to_labels(), B.simplify().coeffs))
    return sum(v * b[k] for k, v in a.items() if k in b)


def _conmutador(A, B):
    return (A @ B - B @ A).simplify()


class DCQO:
    """Evolución adiabática con término contradiabático de primer orden:
    A(λ) = iα(λ)[H_i, H_f], α(λ) = -Tr(∂H·L)/Tr(L²), L = [H_ad, [H_ad, ∂H_ad]]."""

    def __init__(self, Hf):
        self.n, self.Hf = Hf.num_qubits, Hf
        self.Hi = SparsePauliOp.from_sparse_list([("X", [i], -1.0) for i in range(self.n)], num_qubits=self.n)
        self.D = (Hf - self.Hi).simplify()
        self.C = _conmutador(self.Hi, Hf)
        self.Li, self.Lf = _conmutador(self.Hi, self.C), _conmutador(self.Hf, self.C)
        self.g = dict(DLi=_producto(self.D, self.Li), DLf=_producto(self.D, self.Lf),
                      ii=_producto(self.Li, self.Li), if_=_producto(self.Li, self.Lf), ff=_producto(self.Lf, self.Lf))

    def alpha(self, lam):
        g = self.g
        num = (1 - lam) * g["DLi"] + lam * g["DLf"]
        den = (1 - lam) ** 2 * g["ii"] + 2 * lam * (1 - lam) * g["if_"] + lam ** 2 * g["ff"]
        return float(np.real(-num / den))

    def A(self, lam):
        return (1j * self.alpha(lam) * self.C).simplify()


def calendario(t, T):
    """λ(t) = sin²(π/2 · sin²(πt/2T)) y su derivada."""
    v = np.pi * t / (2 * T)
    u = np.pi / 2 * np.sin(v) ** 2
    lam = np.sin(u) ** 2
    dlam = 2 * np.sin(u) * np.cos(u) * (np.pi ** 2 / (2 * T)) * np.sin(v) * np.cos(v)
    return lam, dlam


def circuito_dcqo(dcqo, T=1.0, pasos=20, cd=True):
    """|+>^n y `pasos` pasos de Trotter de H_ad(λ) (+ λ'·A(λ) si cd)."""
    n = dcqo.n
    qc = QuantumCircuit(n)
    qc.h(range(n))
    dt = T / pasos
    for s in range(pasos):
        lam, dlam = calendario((s + 0.5) * dt, T)
        H = (1 - lam) * dcqo.Hi + lam * dcqo.Hf
        if cd:
            H = H + dlam * dcqo.A(lam)
        H = H.simplify()
        assert np.allclose(H.coeffs.imag, 0)
        qc.append(PauliEvolutionGate(SparsePauliOp(H.paulis, H.coeffs.real), time=dt, synthesis=LieTrotter(reps=1)), range(n))
    return qc


# ============================================================================ muestreo y QAOA
def muestrear_bits(qc, shots=2000, semilla=0):
    """(shots, n) bits muestreados de la distribución exacta del circuito."""
    n = qc.num_qubits
    p = Statevector.from_instruction(qc).probabilities()
    idx = np.random.default_rng(semilla).choice(len(p), size=shots, p=p / p.sum())
    return (idx[:, None] >> np.arange(n)) & 1


def importancia(bits, E, rho=0.25):
    """Probabilidad de inclusión de cada variable entre la fracción ρ de muestras de menor energía."""
    return bits[E <= np.quantile(E, rho)].mean(axis=0)


def qaoa_referencia(Hf, p=2, reinicios=4, semilla=0, maxiter=200):
    """QAOA con mezclador X y COBYLA sobre el valor esperado exacto. Devuelve (circuito, resultado)."""
    ans = qaoa_ansatz(Hf, reps=p)
    ans_t = transpile(ans, basis_gates=["rz", "rx", "rzz", "cx", "h"], optimization_level=0)
    f = lambda th: float(np.real(Statevector(ans_t.assign_parameters(th)).expectation_value(Hf)))
    rng = np.random.default_rng(semilla)
    mejor = None
    for _ in range(reinicios):
        r = minimize(f, rng.uniform(0, np.pi, ans.num_parameters), method="COBYLA", options=dict(maxiter=maxiter))
        if mejor is None or r.fun < mejor.fun:
            mejor = r
    return ans.assign_parameters(mejor.x), mejor


def coste_circuito(c, base=("rz", "sx", "x", "cx")):
    t = transpile(c, basis_gates=list(base), optimization_level=0)
    return dict(profundidad=t.depth(), cx=t.count_ops().get("cx", 0))
