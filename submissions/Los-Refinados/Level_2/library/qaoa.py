"""Herramientas de QAOA: simulación exacta, objetivo CVaR, polinomio de coste (Möbius), modelo y entrenamiento en Classiq.

Convención (la de Classiq): estado inicial |+>^n y, en cada capa, la fase de coste e^{-i γ coste(x)} y el
mezclador RX(β) en cada qubit. El qubit j es el bit j del índice entero de cada estado de la base.
"""

import math
import time

import numpy as np
from scipy.optimize import minimize

from .common import circuit_metrics, shots_to_90


# ---------------------------------------------------------------------- simulación exacta
def qaoa_probs(gammas, betas, cost):
    n = int(math.log2(len(cost)))
    psi = np.full(2 ** n, 2 ** (-n / 2), complex)
    for g, b in zip(gammas, betas):
        psi = psi * np.exp(-1j * g * cost)
        c, s = math.cos(b / 2), -1j * math.sin(b / 2)
        for j in range(n):
            v = psi.reshape(2 ** (n - j - 1), 2, 2 ** j)
            a0, a1 = v[:, 0, :].copy(), v[:, 1, :].copy()
            v[:, 0, :], v[:, 1, :] = c * a0 + s * a1, s * a0 + c * a1
    return np.abs(psi) ** 2


def cvar_probs(prob, cost, alpha):
    """CVaR_alpha de una distribución exacta: coste medio de su mejor fracción `alpha`."""
    o = np.argsort(cost)
    p, c = prob[o], cost[o]
    cum = np.cumsum(p)
    k = int(np.searchsorted(cum, alpha))
    return float((p[:k] @ c[:k] + (alpha - (cum[k - 1] if k else 0)) * c[k]) / alpha)


def cvar_counts(counts, cost, alpha):
    """CVaR_alpha de una muestra medida {índice: shots}."""
    items = sorted((cost[n], k) for n, k in counts.items())
    total = sum(k for _, k in items)
    keep, acc, s = alpha * total, 0.0, 0.0
    for c, k in items:
        take = min(k, keep - acc)
        if take <= 0:
            break
        s += c * take
        acc += take
    return s / acc


def train_ideal(cost, feasible, opt_index, alpha, layers=(1, 2, 3, 4), gamma_grid=(0.1, 12.0, 40),
                beta_grid=(0.1, 3.0, 12), perturbation=0.3):
    """Busca los ángulos para p = 1..4 en el simulador exacto.

    p = 1: rejilla en (γ, β) y Nelder-Mead desde los 5 mejores puntos.
    p > 1: transferencia de parámetros (interpola los ángulos de p-1) más 5 arranques perturbados, Nelder-Mead.
    Devuelve (ángulos {p: [γ..., β...]}, filas con P(óptimo)/P(factible), registro de iteraciones).
    """
    n = len(cost)
    angles, rows, log, prev = {}, [], {}, None
    for p in layers:
        f = lambda x: cvar_probs(qaoa_probs(x[:p], x[p:], cost), cost, alpha)  # noqa: E731
        grid_evals = 0
        if prev is None:
            grid = [np.array([g, b]) for g in np.linspace(*gamma_grid) for b in np.linspace(*beta_grid)]
            grid_evals = len(grid)
            starts = sorted(grid, key=f)[:5]
        else:
            g0 = np.interp(np.linspace(0, 1, p), np.linspace(0, 1, p - 1), prev[:p - 1]) if p > 2 else np.full(p, prev[0])
            b0 = np.interp(np.linspace(0, 1, p), np.linspace(0, 1, p - 1), prev[p - 1:]) if p > 2 else np.full(p, prev[1])
            rs = np.random.default_rng(p)
            starts = [np.r_[g0, b0]] + [np.r_[g0, b0] + rs.normal(0, perturbation, 2 * p) for _ in range(5)]
        runs = [minimize(f, x0, method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-4, "fatol": 1e-7})
                for x0 in starts]
        bi = int(np.argmin([r.fun for r in runs]))
        best = runs[bi]
        prev = best.x
        angles[p] = [float(t) for t in best.x]
        pr = qaoa_probs(best.x[:p], best.x[p:], cost)
        log[p] = dict(grid_points=grid_evals, nelder_mead_iterations=[int(r.nit) for r in runs],
                      simulator_evaluations=grid_evals + sum(int(r.nfev) for r in runs), chosen_start=bi)
        rows.append(dict(p=p, P_optimum=float(pr[opt_index]), P_feasible=float(pr[feasible].sum()),
                         times_random=float(pr[opt_index] * n), shots_to_90=shots_to_90(float(pr[opt_index])),
                         nelder_mead_iterations=sum(log[p]["nelder_mead_iterations"])))
    return angles, rows, log


# ---------------------------------------------------------------------- el coste como polinomio
def mobius_terms(cost):
    """Polinomio multilineal exacto de una tabla de costes: coste(x) = Σ_S c_S Π_{j∈S} x_j."""
    n = int(math.log2(len(cost)))
    c = np.asarray(cost, float).copy()
    for i in range(n):
        for S in range(2 ** n):
            if S >> i & 1:
                c[S] -= c[S ^ (1 << i)]
    return [(float(c[S]), [i for i in range(n) if S >> i & 1]) for S in range(2 ** n) if abs(c[S]) > 1e-12]


def _poly(m, terms):
    tot = 0.0
    for coef, idx in terms:
        if not idx:
            tot = tot + coef
            continue
        pr = m[idx[0]]
        for i in idx[1:]:
            pr = pr * m[i]
        tot = tot + coef * pr
    return tot


def build_qaoa_model(n, p, terms, chunk=40):
    """QAOA en Classiq: Hadamards y p × [fase de coste, mezclador RX]. Parámetros: params = [γ_1..γ_p, β_1..β_p].

    La fase de coste se parte en bloques de `chunk` términos (un `phase` por bloque): una sola expresión con
    cientos de términos anida demasiados paréntesis para el analizador de Classiq, y las fases diagonales se suman.
    """
    from classiq import CArray, CReal, Output, QArray, QBit, RX, allocate, apply_to_all, hadamard_transform, phase, qfunc

    blocks = [terms[i:i + chunk] for i in range(0, len(terms), chunk)]

    @qfunc
    def main(params: CArray[CReal, 2 * p], m: Output[QArray[QBit, n]]):  # type: ignore[valid-type]
        allocate(m)
        hadamard_transform(m)
        for layer in range(p):
            for blk in blocks:
                phase(-_poly(m, blk), params[layer])
            apply_to_all(lambda q: RX(params[p + layer], q), m)
    return main


def synthesize_qaoa(n, p, terms, timeout_s=1800):
    from classiq import Constraints, Preferences, create_model, synthesize
    t0 = time.time()
    qp = synthesize(create_model(build_qaoa_model(n, p, terms), constraints=Constraints(max_width=28),
                                 preferences=Preferences(timeout_seconds=timeout_s)))
    return qp, {**circuit_metrics(qp), "synthesis_s": round(time.time() - t0, 1)}


def counts_of(result, var="m"):
    out = {}
    for s in result.parsed_counts:
        n = sum(int(b) << j for j, b in enumerate(s.state[var]))
        out[n] = out.get(n, 0) + int(s.shots)
    return out


def sample(qprog, params, shots):
    from classiq import ExecutionSession
    es = ExecutionSession(qprog, num_shots=shots)
    try:
        return counts_of(es.sample({"params": [float(t) for t in params]}))
    finally:
        es.close()


def classiq_experiment(n, terms, angles, cost, feasible, opt_index, margins, alpha, rhobeg, verify,
                       layers=(1, 2), train_p=2, shots=1000, maxiter=15, final_shots=2000, save_prefix=None):
    """Ejecución completa en Classiq de la memoria, devuelta con el formato de los resultados en caché.

    1. síntesis de p = 1, 2 · 2. validación: muestreo con los ángulos ideales frente al simulador
    3. entrenamiento de p = 2 con COBYLA (arranque en caliente) · 4. muestra final; el mejor modo factible
    se comprueba con `verify(índice)`.
    """
    out = {"synthesis": {}, "validation": []}
    qps = {}
    for p in layers:
        qps[p], out["synthesis"][str(p)] = synthesize_qaoa(n, p, terms)
        if save_prefix:
            qps[p].save_results(f"{save_prefix}_p{p}.qprog")
        cnt = sample(qps[p], angles[p], final_shots)
        tot = sum(cnt.values())
        ideal = qaoa_probs(angles[p][:p], angles[p][p:], cost)
        out["validation"].append(dict(p=p, P_optimum_measured=cnt.get(opt_index, 0) / tot, P_optimum_ideal=float(ideal[opt_index]),
                                      P_feasible_measured=sum(k for i, k in cnt.items() if feasible[i]) / tot,
                                      P_feasible_ideal=float(ideal[feasible].sum())))
    tr = train_on_classiq(qps[train_p], cost, angles[train_p], alpha, shots, maxiter, rhobeg, final_shots)
    final = {int(k): v for k, v in tr["final_counts"].items()}
    p_opt = final.get(opt_index, 0) / final_shots
    best = max((i for i in final if feasible[i]), key=lambda i: margins[i])
    margin, ok = verify(best)
    out["training"] = dict(iterations=tr["iterations"], training_shots=tr["training_shots"], P_optimum_final=p_opt,
                           P_feasible_final=sum(k for i, k in final.items() if feasible[i]) / final_shots,
                           shots_to_90_after_training=shots_to_90(p_opt),
                           queries_to_90=tr["training_shots"] + shots_to_90(p_opt), best_mode_index=best,
                           is_optimum=best == opt_index, verified_margin=margin, feasible=ok, minutes=tr["minutes"])
    out["history"] = tr["history"]
    return out


def train_on_classiq(qprog, cost, x0, alpha, shots=1000, maxiter=15, rhobeg=0.15, final_shots=2000):
    """COBYLA sobre el muestreo real de Classiq, con arranque en los ángulos ideales, y una muestra final."""
    from classiq import ExecutionSession
    hist = []
    es = ExecutionSession(qprog, num_shots=shots)

    def objective(x):
        cnt = counts_of(es.sample({"params": [float(t) for t in x]}))
        v = cvar_counts(cnt, cost, alpha)
        hist.append(dict(cvar=v, params=[float(t) for t in x]))
        return v

    t0 = time.time()
    try:
        r = minimize(objective, np.array(x0), method="COBYLA", options={"maxiter": maxiter, "rhobeg": rhobeg})
    finally:
        es.close()
    final = sample(qprog, r.x, final_shots)
    return dict(iterations=len(hist), training_shots=len(hist) * shots, minutes=round((time.time() - t0) / 60, 1),
                params=[float(t) for t in r.x], history=hist, final_counts={str(k): v for k, v in final.items()})
