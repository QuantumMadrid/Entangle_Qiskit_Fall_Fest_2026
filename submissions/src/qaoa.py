"""El QAOA: construcción del problema, optimización, probabilidades y muestreo."""
import time

import numpy as np
from scipy.optimize import minimize
from qiskit.circuit.library import qaoa_ansatz
from qiskit.primitives import StatevectorEstimator, StatevectorSampler
from qiskit.quantum_info import Statevector

from . import config
from .circuitos import MixerXY, escala_hamiltoniano, mixer_x, params_rampa
from .simulador import SimuladorDiagonal


class ProblemaQAOA:
    """Un QAOA concreto: Hamiltoniano H, profundidad p, estado inicial y mixer.

    - El circuito (`ansatz`) se construye con `qaoa_ansatz` sobre H reescalado (H / escala),
      para que los ángulos gamma vivan en un rango razonable. Las energías que devuelve este
      objeto están en unidades reescaladas; multiplicar por `escala` para las originales.
    - `estado_inicial=None` es |+>^n; `mixer=None` es sum X_i.
    - Ofrece las tres funciones que necesita cualquier optimizador: coste exacto, coste con ruido
      de disparo y fidelidad entre estados.
    """

    def __init__(self, H, p, estado_inicial=None, mixer=None):
        self.n = H.num_qubits
        self.p, self.n_params = p, 2 * p
        self.escala = escala_hamiltoniano(H)
        self.H_esc = (H / self.escala).simplify()
        self.E = self.H_esc.to_matrix(sparse=True).diagonal().real
        self.estado_inicial, self.mixer = estado_inicial, mixer
        psi0 = (Statevector.from_label("+" * self.n) if estado_inicial is None
                else Statevector(estado_inicial)).data
        self.sim = SimuladorDiagonal(self.E, mixer_x(self.n) if mixer is None else mixer, psi0)
        mixer_circ = mixer.op if isinstance(mixer, MixerXY) else mixer
        self.ansatz = qaoa_ansatz(self.H_esc, reps=p, initial_state=estado_inicial,
                                  mixer_operator=mixer_circ)

    def coste(self, theta, shots=None, rng=None):
        """<H> reescalado. Con shots: media muestral de la energía de `shots` medidas."""
        pr = self.sim.probabilidades(theta)
        if shots is None:
            return float(pr @ self.E)
        cuentas = rng.multinomial(shots, pr / pr.sum())
        return float(cuentas @ self.E) / shots

    def coste_qiskit(self, theta, estimador=None):
        """El mismo coste con un Estimator de Qiskit (aquí statevector; en hardware, Runtime)."""
        estimador = StatevectorEstimator() if estimador is None else estimador
        return float(estimador.run([(self.ansatz, self.H_esc, theta)]).result()[0].data.evs)

    def fidelidad(self, t1, t2, shots=None, rng=None):
        """|<psi(t1)|psi(t2)>|^2. Con shots: frecuencia de |0...0> en el circuito
        compute-uncompute U(t2)^dagger U(t1), que es como se estima en hardware."""
        f = min(1.0, abs(np.vdot(self.sim.estado(t1), self.sim.estado(t2))) ** 2)
        return f if shots is None else rng.binomial(shots, f) / shots

    def como_resultado(self, theta, **extra):
        """Diccionario de resultado compatible con probabilidades() y muestrear()."""
        return dict(theta=np.asarray(theta, float), problema=self, p=self.p,
                    escala=self.escala, **extra)


def arranques_aleatorios(p, n, semilla):
    rng = np.random.default_rng(semilla)
    return [np.concatenate([rng.uniform(0, np.pi, p), rng.uniform(0, np.pi, p)]) for _ in range(n)]


def ejecutar_qaoa(H, p, n_reinicios=config.N_REINICIOS, maxiter=config.MAXITER,
                  semilla=config.SEMILLA, estado_inicial=None, mixer=None, params_iniciales=None,
                  metodo="COBYLA", motor="rapido", estimador=None):
    """QAOA con varios arranques; devuelve el de menor <H>.

    Arranques: `params_iniciales` (si se dan), rampa lineal y el resto aleatorios.
    - metodo: cualquier método de scipy.optimize.minimize ("COBYLA", "Powell", ...).
    - motor="rapido": simulador diagonal exacto. motor="qiskit": `estimador` (Statevector por
      defecto; en hardware, el Estimator de qiskit_ibm_runtime).
    """
    problema = ProblemaQAOA(H, p, estado_inicial=estado_inicial, mixer=mixer)
    if motor == "rapido":
        evaluar = problema.coste
    else:
        estimador = StatevectorEstimator(seed=semilla) if estimador is None else estimador
        evaluar = lambda th: problema.coste_qiskit(th, estimador)

    rng = np.random.default_rng(semilla)
    arranques = []
    if params_iniciales is not None:
        arranques.append(np.asarray(params_iniciales, float))
    arranques.append(params_rampa(p))
    while len(arranques) < n_reinicios:
        arranques.append(np.concatenate([rng.uniform(0, np.pi, p), rng.uniform(0, np.pi, p)]))

    opciones = {"maxfev": maxiter} if metodo == "Powell" else {"maxiter": maxiter}
    mejor = None
    t0 = time.perf_counter()
    for theta0 in arranques[:n_reinicios]:
        historia = []

        def coste(theta):
            e = evaluar(theta)
            historia.append(e * problema.escala)
            return e

        res = minimize(coste, theta0, method=metodo, options=opciones)
        if mejor is None or res.fun * problema.escala < mejor["E_esperada"]:
            mejor = dict(theta=res.x, E_esperada=res.fun * problema.escala, historia=historia,
                         n_eval=res.nfev)
    return problema.como_resultado(mejor["theta"], E_esperada=mejor["E_esperada"],
                                   historia=mejor["historia"], n_eval=mejor["n_eval"],
                                   tiempo=time.perf_counter() - t0)


def probabilidades(resultado):
    """Distribución exacta sobre los 2^n estados (índice b <-> s_i = bit i de b)."""
    return resultado["problema"].sim.probabilidades(resultado["theta"])


def muestrear(resultado, shots=config.SHOTS, semilla=config.SEMILLA, muestreador=None):
    """Muestrea el circuito de Qiskit (como en hardware). Devuelve {índice: cuentas}."""
    muestreador = StatevectorSampler(seed=semilla) if muestreador is None else muestreador
    circ = resultado["problema"].ansatz.assign_parameters(resultado["theta"])
    circ.measure_all()
    cuentas = muestreador.run([circ], shots=shots).result()[0].data.meas.get_counts()
    return {int(k, 2): v for k, v in cuentas.items()}


def muestrear_rapido(probs, shots, rng):
    """Muestreo directo de la distribución exacta (equivalente al Sampler, mucho más rápido)."""
    cuentas = rng.multinomial(shots, probs / probs.sum())
    return {int(b): int(c) for b, c in enumerate(cuentas) if c > 0}


def comprobar_simulador(problema, n_pruebas=2, semilla=0):
    """Compara el simulador rápido con el StatevectorEstimator de Qiskit sobre el circuito real.

    Devuelve una lista de (coste Qiskit, coste rápido, |diferencia|, fidelidad de estados).
    """
    rng = np.random.default_rng(semilla)
    salida = []
    for _ in range(n_pruebas):
        th = rng.uniform(0, np.pi, problema.n_params)
        q = problema.coste_qiskit(th)
        r = problema.coste(th)
        sv = Statevector(problema.ansatz.assign_parameters(th)).data
        fid = abs(np.vdot(sv, problema.sim.estado(th))) ** 2
        salida.append((q, r, abs(q - r), fid))
    return salida
