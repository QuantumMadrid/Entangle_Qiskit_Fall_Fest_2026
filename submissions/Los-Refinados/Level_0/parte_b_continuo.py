"""Level 0 · Parte B: óptimo continuo (cota superior) y gap de discretización.

Tres escalones, cada uno con más libertad que el anterior:

  1. DISCRETO       (Parte A): todo en 4 niveles                 -> 16.384 planes
  2. MIXED-INTEGER  : modo en 4 niveles (crudos, temperaturas),
                      reparto del pool + importación continuos (LP) -> 256 LPs
  3. CONTINUO       : TODO continuo. Crudos y alfas también libres
                      (malla + refinado local + optimizador global)

Como cada escalón contiene al anterior:  discreto <= mixed-integer <= continuo.

Ejecutar desde la carpeta Level_0:  py parte_b_continuo.py
"""

import time
from itertools import product

import numpy as np
import pandas as pd
from scipy.optimize import differential_evolution, minimize

from common import INST, RESULTS, R

CAP = INST["cdus"]["CDU-1"]["capacity_kt"]          # 300 kt
AVAIL = {c: d["availability_kt"] for c, d in INST["crudes"].items()}  # A: 180, C: 260
lp_calls = 0


def lp_margin(fa: float, fc: float, aa: float, ac: float) -> tuple[float, R.Plan, R.Result]:
    """Fija el modo (crudos y alfas, continuos) y deja que el LP elija el blending."""
    global lp_calls
    lp_calls += 1
    mode = R.Plan(crude_kt={"A": fa, "C": fc}, alpha={"A": aa, "C": ac})
    plan, res = R.complete_plan(INST, mode)
    return res.margin, plan, res


def objective(x: np.ndarray) -> float:
    """Para los optimizadores (minimizan): -margen, con penalización si el plan es infactible."""
    fa, fc, aa, ac = x
    over = max(0.0, fa + fc - CAP)  # capacidad de la CDU (los optimizadores no la ven si no)
    if over > 1e-9:
        return 1e3 * over - 0.0  # muro: cualquier plan dentro de capacidad es mejor
    m, _, res = lp_margin(fa, fc, aa, ac)
    return -m if res.feasible else 1e3 + sum(res.violations.values())


# --- Escalón 1: discreto (de la Parte A) --------------------------------------
summ = pd.read_csv(RESULTS / "resumen_enumeracion.csv")
discrete_opt = float(summ[summ["size"] == "N=2^14"].optimum_keur.iloc[0])

# --- Escalón 2: mixed-integer. Un LP por cada uno de los 256 modos -----------
t0 = time.perf_counter()
mi_rows = []
n_mi = R.num_qubits(INST, "mixed_integer")
for i in range(2 ** n_mi):
    bits = format(i, f"0{n_mi}b")
    plan, res = R.complete_plan(INST, bits)
    lp_calls += 1
    mi_rows.append({"mode_bits": bits, "margin_keur": res.margin, "feasible": res.feasible,
                    "crude_A": plan.crude_kt["A"], "crude_C": plan.crude_kt["C"],
                    "alpha_A": plan.alpha["A"], "alpha_C": plan.alpha["C"],
                    "premium_share": plan.premium_share, "standard_share": plan.standard_share,
                    "import_kt": plan.import_kt})
mi = pd.DataFrame(mi_rows)
mi.to_csv(RESULTS / "mixed_integer_256_modos.csv", index=False)
mi_feas = mi[mi.feasible]
mi_best = mi_feas.loc[mi_feas.margin_keur.idxmax()]
t_mi = time.perf_counter() - t0
print(f"[MI] 256 LPs en {t_mi:.2f} s, factibles {len(mi_feas)}, óptimo {mi_best.margin_keur:,.3f} kEUR")
print(mi_best.to_string(), "\n")

# --- Escalón 3a: malla gruesa en el espacio continuo -------------------------
t0 = time.perf_counter()
calls_before = lp_calls
grid = []
fa_vals = np.arange(0, AVAIL["A"] + 1e-9, 10)
fc_vals = np.arange(0, AVAIL["C"] + 1e-9, 10)
al_vals = np.linspace(0, 1, 11)
for fa, fc in product(fa_vals, fc_vals):
    if fa + fc > CAP:
        continue
    for aa, ac in product(al_vals, al_vals):
        m, _, res = lp_margin(fa, fc, aa, ac)
        if res.feasible:
            grid.append((m, fa, fc, aa, ac))
grid.sort(reverse=True)
t_grid = time.perf_counter() - t0
print(f"[Malla] {lp_calls - calls_before} LPs en {t_grid:.1f} s, mejor {grid[0][0]:,.3f} kEUR en "
      f"FA={grid[0][1]:.0f} FC={grid[0][2]:.0f} aA={grid[0][3]:.2f} aC={grid[0][4]:.2f}")

# --- Escalón 3b: refinado local (multistart) desde los 15 mejores puntos -----
bounds = [(0, AVAIL["A"]), (0, AVAIL["C"]), (0, 1), (0, 1)]
calls_before = lp_calls
best_local = None
for m0, *x0 in grid[:15]:
    r = minimize(objective, x0, method="Nelder-Mead", bounds=bounds,
                 options={"xatol": 1e-4, "fatol": 1e-4, "maxiter": 4000})
    if best_local is None or r.fun < best_local.fun:
        best_local = r
print(f"[Local] {lp_calls - calls_before} LPs, mejor {-best_local.fun:,.3f} kEUR en x={np.round(best_local.x, 4)}")

# --- Escalón 3c: optimizador global (comprobación independiente) -------------
calls_before = lp_calls
de = differential_evolution(objective, bounds, seed=0, tol=1e-10, maxiter=300, popsize=30, polish=True)
print(f"[Global DE] {lp_calls - calls_before} LPs, mejor {-de.fun:,.3f} kEUR en x={np.round(de.x, 4)}\n")

# --- Mejor continuo, comprobado con refinery.evaluate -----------------------
x = best_local.x if best_local.fun <= de.fun else de.x
cont_opt, plan, res = lp_margin(*x)
check = R.evaluate(INST, plan)
assert check.feasible and abs(check.margin - cont_opt) < 1e-6
print("Plan continuo óptimo:", plan)
print("Comprobación evaluate:", check)
print(pd.Series(check.streams).round(4).to_string(), "\n")

# --- Gaps ---------------------------------------------------------------------
gap_total = (cont_opt - discrete_opt) / cont_opt
gap_blend = (mi_best.margin_keur - discrete_opt) / cont_opt
gap_mode = (cont_opt - mi_best.margin_keur) / cont_opt
out = pd.DataFrame([
    {"escalón": "discreto (14 bits)", "margen_keur": discrete_opt},
    {"escalón": "mixed-integer (8 bits + LP)", "margen_keur": mi_best.margin_keur},
    {"escalón": "continuo", "margen_keur": cont_opt},
])
out["gap_vs_continuo_pct"] = 100 * (cont_opt - out.margen_keur) / cont_opt
out.to_csv(RESULTS / "resumen_continuo.csv", index=False)
print(out.round(3).to_string(index=False))
print(f"\nGap de discretización total  : {100 * gap_total:.3f} %")
print(f"  por discretizar el blending: {100 * gap_blend:.3f} %  (discreto -> mixed-integer)")
print(f"  por discretizar el modo    : {100 * gap_mode:.3f} %  (mixed-integer -> continuo)")
print(f"LP calls totales: {lp_calls}")
