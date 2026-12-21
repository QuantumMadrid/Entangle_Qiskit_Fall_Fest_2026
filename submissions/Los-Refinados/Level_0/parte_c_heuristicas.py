"""Level 0 · Parte C: heurísticas y número de evaluaciones para encontrar el óptimo.

Métrica (la misma que se usará para los métodos cuánticos):
    "consultas al óptimo" = nº de veces que el método evalúa un plan hasta que
    evalúa el plan óptimo, y en concreto el nº de evaluaciones con el que
    >= 90 % de las ejecuciones independientes lo han encontrado (percentil 90).

Métodos, en los tres tamaños (N = 2^10, 2^12, 2^14):
  1. Enumeración en orden aleatorio  (teoría: 0,9·N para el 90 %)
  2. Búsqueda aleatoria con reemplazo (teoría: ln(10)·N/m para el 90 %)
  3. Simulated annealing (SA) con penalización de las violaciones

Truco de velocidad (no cambia la métrica): cada plan se evalúa una vez con
refinery.evaluate y se guarda en una tabla; los métodos consultan la tabla y
CADA consulta cuenta como una evaluación, incluso si repite un plan.

Ajuste de SA justo: los parámetros se eligen con un conjunto de semillas
(TUNE) y el número final se mide con semillas NUEVAS (FINAL), para no
"hacer trampas" eligiendo la mejor configuración sobre los mismos datos.
El coste del ajuste se reporta aparte.

Ejecutar desde la carpeta Level_0:  py parte_c_heuristicas.py
"""

from __future__ import annotations

import json
import math
import random
import time
from itertools import product

import numpy as np
import pandas as pd

from common import INST, RESULTS, SIZES, R, all_bitstrings, free_variables

TOL = 1e-6
N_TUNE, N_FINAL = 60, 300
CAP_FACTOR = 4  # una ejecución que supere CAP_FACTOR·N evaluaciones se da por fallida

# Escala de cada violación para sumarlas en una penalización "en kt equivalentes"
prod = INST["products"]
SCALE = {
    "standard_diesel_sulphur": prod["standard_diesel"]["sulphur_max_pct"],
    "premium_diesel_sulphur": prod["premium_diesel"]["sulphur_max_pct"],
    "standard_diesel_cetane": prod["standard_diesel"]["cetane_min"],
    "premium_diesel_cetane": prod["premium_diesel"]["cetane_min"],
}


def penalty(violations: dict[str, float]) -> float:
    return sum(v / SCALE.get(k, 1.0) for k, v in violations.items())


# --- Tabla de planes por tamaño -------------------------------------------------
def build_table(fixed: list[str]) -> dict:
    free = free_variables(fixed)
    radices = [2 ** v["bits"] for v in free]
    strides = [int(np.prod(radices[i + 1:])) for i in range(len(radices))]
    margin, feas, pen, bits_list = [], [], [], []
    for bits in all_bitstrings(fixed):  # mismo orden que el índice mixto (strides)
        r = R.evaluate_bits(INST, bits)
        margin.append(r.margin); feas.append(r.feasible); pen.append(penalty(r.violations))
        bits_list.append(bits)
    margin, feas, pen = np.array(margin), np.array(feas), np.array(pen)
    best = margin[feas].max()
    optimal = set(np.flatnonzero(feas & (best - margin <= TOL)).tolist())
    return dict(free=[v["name"] for v in free], radices=radices, strides=strides,
                margin=margin, feasible=feas, penalty=pen, bits=bits_list,
                N=len(margin), optimal=optimal, best=best)


# --- Métodos -------------------------------------------------------------------
def hits_random_order(tab, runs, rng):
    """Enumeración en orden aleatorio: posición del óptimo en una permutación."""
    N, m = tab["N"], len(tab["optimal"])
    opt = np.array(sorted(tab["optimal"]))
    return np.array([np.flatnonzero(np.isin(rng.permutation(N), opt)).min() + 1 for _ in range(runs)])


def hits_random_search(tab, runs, rng):
    """Muestreo uniforme con reemplazo hasta tocar un óptimo."""
    N, opt = tab["N"], np.array(sorted(tab["optimal"]))
    out = []
    for _ in range(runs):
        count = 0
        while True:
            draw = rng.integers(0, N, size=4096)
            hit = np.flatnonzero(np.isin(draw, opt))
            if hit.size:
                out.append(count + hit[0] + 1)
                break
            count += draw.size
    return np.array(out)


def sa_run(tab, energy, L, T0, T1, rnd):
    """Una ejecución de SA de longitud L. Devuelve evaluaciones hasta el óptimo o None."""
    rad, strd, opt = tab["radices"], tab["strides"], tab["optimal"]
    n = len(rad)
    lev = [rnd.randrange(r) for r in rad]
    idx = sum(l * s for l, s in zip(lev, strd))
    E = energy[idx]
    if idx in opt:
        return 1
    ratio = (T1 / T0) ** (1.0 / max(L - 1, 1))
    T = T0
    for step in range(2, L + 1):
        j = rnd.randrange(n)
        new = lev[j] + (1 if rnd.random() < 0.5 else -1)
        if new < 0 or new >= rad[j]:          # rebote en los extremos
            new = lev[j] - (new - lev[j])
        nidx = idx + (new - lev[j]) * strd[j]
        if nidx in opt:                       # el método acaba de evaluar el óptimo
            return step
        dE = energy[nidx] - E
        if dE <= 0 or rnd.random() < math.exp(-dE / T):
            lev[j], idx, E = new, nidx, energy[nidx]
        T *= ratio
    return None


def hits_sa(tab, cfg, runs, seed0):
    """SA con reinicios: repetir ejecuciones de longitud L hasta encontrar el óptimo."""
    energy = (-tab["margin"] + cfg["lam"] * tab["penalty"]).tolist()
    cap = CAP_FACTOR * tab["N"]
    out = []
    for r in range(runs):
        rnd = random.Random(seed0 + r)
        total = 0
        while total < cap:
            h = sa_run(tab, energy, cfg["L"], cfg["T0"], cfg["T0"] / 100, rnd)
            if h is not None:
                total += h
                break
            total += cfg["L"]
        out.append(total if total < cap else np.inf)
    return np.array(out, dtype=float)


def q90(hits):
    return float(np.quantile(hits, 0.9))


def success_curve(hits, budgets):
    return [(hits <= b).mean() for b in budgets]


# --- Experimento -----------------------------------------------------------------
GRID = [dict(L=L, lam=lam, T0=T0) for L, lam, T0 in
        product([300, 1000, 3000], [300, 3000, 30000], [1000, 5000])]

rng = np.random.default_rng(2026)
rows, curves, tuning_rows = [], {}, []
for size, fixed in SIZES.items():
    t0 = time.perf_counter()
    tab = build_table(fixed)
    N, m = tab["N"], len(tab["optimal"])
    print(f"\n=== {size}: N={N}, óptimos={m}, óptimo={tab['best']:,.3f} kEUR")

    # 1-2. Métodos aleatorios (empírico + teoría)
    h_perm = hits_random_order(tab, 2000, rng)
    h_rand = hits_random_search(tab, 2000, rng)

    # 3. SA: ajuste con semillas TUNE
    tune_evals = 0
    best_cfg, best_q = None, np.inf
    for cfg in GRID:
        h = hits_sa(tab, cfg, N_TUNE, seed0=10_000)
        tune_evals += int(np.where(np.isfinite(h), h, CAP_FACTOR * N).sum())
        q = q90(h)
        tuning_rows.append({"size": size, **cfg, "q90": q, "fail_pct": 100 * np.isinf(h).mean()})
        if q < best_q:
            best_q, best_cfg = q, cfg
    # ... y medida final con semillas NUEVAS
    h_sa = hits_sa(tab, best_cfg, N_FINAL, seed0=900_000)
    print(f"SA mejor config {best_cfg}  (ajuste: {tune_evals:,} evaluaciones)")

    # Muestra final de SA (para P(factible), P(óptimo)): estados visitados en 50 ejecuciones
    energy = (-tab["margin"] + best_cfg["lam"] * tab["penalty"]).tolist()

    for name, h, theory in [
        ("Enumeración (orden aleatorio)", h_perm, 0.9 * N / m),
        ("Búsqueda aleatoria", h_rand, math.log(10) * N / m),
        ("Simulated annealing", h_sa, None),
    ]:
        rows.append({"size": size, "N": N, "method": name, "q90_evals": q90(h),
                     "median_evals": float(np.median(h)), "theory_q90": theory,
                     "runs": len(h), "fail_pct": 100 * float(np.isinf(h).mean()),
                     "q90_over_N": q90(h) / N})
        print(f"  {name:32s} q90={q90(h):>10,.0f}   mediana={np.median(h):>10,.0f}"
              + (f"   teoría={theory:,.0f}" if theory else ""))
    rows[-1]["sa_config"] = json.dumps(best_cfg)
    rows[-1]["tuning_evals"] = tune_evals

    budgets = np.unique(np.logspace(0, math.log10(CAP_FACTOR * N), 300).astype(int))
    curves[size] = {"budgets": budgets.tolist(),
                    "Enumeración (orden aleatorio)": success_curve(h_perm, budgets),
                    "Búsqueda aleatoria": success_curve(h_rand, budgets),
                    "Simulated annealing": success_curve(h_sa, budgets)}
    print(f"  ({time.perf_counter() - t0:.1f} s)")

df = pd.DataFrame(rows)
df.to_csv(RESULTS / "heuristicas.csv", index=False)
pd.DataFrame(tuning_rows).to_csv(RESULTS / "sa_ajuste.csv", index=False)
with open(RESULTS / "curvas_exito.json", "w", encoding="utf-8") as f:
    json.dump(curves, f)

# Pendientes log-log (consultas ∝ N^pendiente)
print("\nPendientes log-log (q90 vs N):")
slopes = {}
for method in df.method.unique():
    d = df[df.method == method]
    s, _ = np.polyfit(np.log(d.N), np.log(d.q90_evals), 1)
    slopes[method] = s
    print(f"  {method:32s} pendiente = {s:.3f}")
with open(RESULTS / "pendientes.json", "w", encoding="utf-8") as f:
    json.dump(slopes, f, ensure_ascii=False, indent=1)
