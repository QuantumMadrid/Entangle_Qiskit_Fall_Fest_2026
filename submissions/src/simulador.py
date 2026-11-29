"""Simulación exacta y rápida de QAOA con Hamiltoniano de coste diagonal."""
import numpy as np

from .circuitos import MixerXY


class SimuladorDiagonal:
    """Evolución QAOA exacta: capa de coste = fase por estado, mixer = exponencial exacta.

    - Mixer dado como SparsePauliOp (p. ej. sum X_i): se usa su descomposición espectral,
      calculada una vez. Para sum X_i (términos que conmutan) coincide con el circuito.
    - Mixer `MixerXY`: se aplica pareja a pareja, en el mismo orden que el circuito de Qiskit.
      Si el estado inicial tiene un único peso de Hamming (Dicke), se simula solo ese subespacio.

    Es la misma evolución que `qaoa_ansatz` (se comprueba en los notebooks), pero mucho más
    rápida, lo que permite muchos arranques y barridos. Escala como O(2^n): útil hasta ~20 qubits.
    """

    def __init__(self, E_esc, mixer, estado_inicial):
        self.E_completo = np.asarray(E_esc, float)
        psi0 = np.asarray(estado_inicial, complex)
        self.dim = len(self.E_completo)
        self.soporte = None
        if isinstance(mixer, MixerXY):
            idx = np.arange(self.dim)
            peso = np.array([bin(b).count("1") for b in idx])
            pesos_ini = np.unique(peso[np.abs(psi0) > 1e-12])
            if len(pesos_ini) == 1:
                # El mixer XY conserva el nº de unos: si el estado inicial tiene un único peso de
                # Hamming, basta simular ese subespacio (p. ej. 1365 de 32768 estados para 15,4).
                self.soporte = np.flatnonzero(peso == pesos_ini[0])
                pos = np.full(self.dim, -1)
                pos[self.soporte] = np.arange(len(self.soporte))
                idx = self.soporte
            self.pares_idx = []
            for i, j in mixer.pares:
                A = idx[((idx >> i) & 1 == 1) & ((idx >> j) & 1 == 0)]
                B = A ^ (1 << i) ^ (1 << j)
                self.pares_idx.append((pos[A], pos[B]) if self.soporte is not None else (A, B))
        else:
            self.pares_idx = None
            w, V = np.linalg.eigh(mixer.to_matrix())
            self.w, self.V, self.Vh = w, V, V.conj().T
        if self.soporte is not None:
            self.E, self.psi0 = self.E_completo[self.soporte], psi0[self.soporte]
        else:
            self.E, self.psi0 = self.E_completo, psi0

    def aplicar_mixer(self, psi, b):
        if self.pares_idx is None:
            return self.V @ (np.exp(-1j * b * self.w) * (self.Vh @ psi))
        c, s = np.cos(b), -1j * np.sin(b)
        for A, B in self.pares_idx:
            a, bb = psi[A], psi[B]
            psi[A], psi[B] = c * a + s * bb, c * bb + s * a
        return psi

    def _evolucionar(self, theta):
        p = len(theta) // 2
        psi = self.psi0.copy()
        for b, g in zip(theta[:p], theta[p:]):
            psi = np.exp(-1j * g * self.E) * psi
            psi = self.aplicar_mixer(psi, b)
        return psi

    def estado(self, theta):
        """Vector de estado completo (2^n amplitudes)."""
        psi = self._evolucionar(theta)
        if self.soporte is None:
            return psi
        completo = np.zeros(self.dim, complex)
        completo[self.soporte] = psi
        return completo

    def probabilidades(self, theta):
        return np.abs(self.estado(theta)) ** 2

    def valor_esperado(self, theta):
        return float(np.abs(self._evolucionar(theta)) ** 2 @ self.E)
