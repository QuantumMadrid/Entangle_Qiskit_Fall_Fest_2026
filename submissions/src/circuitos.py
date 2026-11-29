"""Piezas del circuito QAOA: mixers, estado de Dicke, reescalado y parámetros iniciales."""
import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit.library import RYGate, StatePreparation
from qiskit.quantum_info import SparsePauliOp


def mixer_x(n):
    """Mixer estándar sum_i X_i."""
    return SparsePauliOp.from_sparse_list([("X", [i], 1.0) for i in range(n)], num_qubits=n)


class MixerXY:
    """Mixer XY sobre una lista de parejas: sum_{(i,j)} (X_i X_j + Y_i Y_j) / 2.

    Intercambia |01> <-> |10> en cada pareja ("sacar una variable y meter otra"), así que
    conserva el número de variables seleccionadas. `op` es el operador para `qaoa_ansatz`; el
    simulador aplica las parejas una a una en el mismo orden que el circuito.
    """

    def __init__(self, pares, n):
        self.pares = list(pares)
        self.n = n
        self.op = SparsePauliOp.from_sparse_list(
            [(P, [i, j], 0.5) for i, j in self.pares for P in ("XX", "YY")], num_qubits=n)

    @classmethod
    def completo(cls, n):
        return cls([(i, j) for i in range(n) for j in range(i + 1, n)], n)

    @classmethod
    def anillo(cls, n):
        """Variante con conectividad de anillo (más barata en hardware)."""
        return cls([(i, (i + 1) % n) for i in range(n)], n)


def vector_dicke(n, k):
    idx = np.arange(2**n)
    peso = np.array([bin(b).count("1") for b in idx])
    vec = (peso == k).astype(float)
    return vec / np.linalg.norm(vec)


def _scs(qc, l, k):
    """Split & Cyclic Shift SCS_{l,k} sobre los qubits 0..l-1 (Bärtschi y Eidenbenz, 2019)."""
    qc.cx(l - 2, l - 1)
    qc.cry(2 * np.arccos(np.sqrt(1 / l)), l - 1, l - 2)
    qc.cx(l - 2, l - 1)
    for m in range(2, k + 1):
        qc.cx(l - 1 - m, l - 1)
        qc.append(RYGate(2 * np.arccos(np.sqrt(m / l))).control(2), [l - 1, l - m, l - 1 - m])
        qc.cx(l - 1 - m, l - 1)


def estado_dicke(n, k, metodo="eficiente"):
    """Circuito que prepara |D^n_k>: superposición uniforme de los C(n,k) paneles factibles.

    - metodo="eficiente": construcción determinista de Bärtschi-Eidenbenz, O(n k) puertas
      (p. ej. 416 CNOT para n=15, k=4). Es la adecuada para hardware.
    - metodo="exacto": StatePreparation genérico, O(2^n) puertas (solo para comprobar).
    """
    qc = QuantumCircuit(n, name=f"Dicke({n},{k})")
    if metodo == "exacto":
        qc.append(StatePreparation(vector_dicke(n, k)), range(n))
        return qc
    qc.x(range(n - k, n))
    for l in range(n, k, -1):
        _scs(qc, l, k)
    for l in range(k, 1, -1):
        _scs(qc, l, l - 1)
    return qc


def escala_hamiltoniano(H):
    """Mayor |coeficiente| entre los términos no constantes de H."""
    return max(abs(c) for p, c in zip(H.paulis, H.coeffs) if p.z.any())


def params_rampa(p, gamma_max=0.8, beta_max=0.8):
    """Rampa lineal tipo recocido. Orden de Qiskit: beta[0..p-1], gamma[0..p-1]."""
    k = (np.arange(p) + 0.5) / p
    return np.concatenate([beta_max * (1 - k), gamma_max * k])
