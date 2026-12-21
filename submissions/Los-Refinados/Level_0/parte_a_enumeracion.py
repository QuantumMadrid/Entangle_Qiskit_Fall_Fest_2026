"""Level 0 · Parte A: óptimo discreto exacto por enumeración exhaustiva.

Para cada tamaño (N = 2^10, 2^12, 2^14) evalúa TODOS los planes con
refinery.evaluate y guarda:
  results/enumeracion_<tamaño>.csv  -> una fila por plan (la "chuleta"
                                        para comprobar cualquier método)
  results/resumen_enumeracion.csv   -> factibles, óptimos, margen óptimo

Ejecutar desde la carpeta Level_0:  py parte_a_enumeracion.py
"""

import time

import pandas as pd

from common import INST, RESULTS, SIZES, CountingEvaluator, R, all_bitstrings

TOL = 1e-6
summary = []

for size, fixed in SIZES.items():
    f = CountingEvaluator()
    t0 = time.perf_counter()
    rows = []
    for bits in all_bitstrings(fixed):
        r = f(bits)
        rows.append({"bits": bits, "margin_keur": r.margin, "feasible": r.feasible,
                     "n_violations": len(r.violations)})
    elapsed = time.perf_counter() - t0

    df = pd.DataFrame(rows)
    feas = df[df.feasible]
    best = feas.margin_keur.max()
    optimal = feas[(best - feas.margin_keur) <= TOL]
    df["optimal"] = df.bits.isin(optimal.bits)
    df.to_csv(RESULTS / f"enumeracion_{size.replace('N=2^', 'N2_')}.csv", index=False)

    summary.append({
        "size": size, "N": len(df), "evaluations": f.calls, "time_s": round(elapsed, 3),
        "feasible": len(feas), "feasible_pct": round(100 * len(feas) / len(df), 2),
        "n_optimal": len(optimal), "optimum_keur": round(best, 3),
        "optimal_bits": " ".join(optimal.bits),
        "best_ignoring_specs_keur": round(df.margin_keur.max(), 3),
    })

summary = pd.DataFrame(summary)
summary.to_csv(RESULTS / "resumen_enumeracion.csv", index=False)
print(summary.drop(columns="optimal_bits").to_string(index=False))

# Detalle del óptimo global (N = 2^14), comprobado con refinery.evaluate
bits = summary.iloc[-1].optimal_bits.split()[0]
plan = R.decode(INST, bits)
res = R.evaluate(INST, plan)
print(f"\nÓptimo discreto: {bits}  ->  {res}")
print(plan)
print(pd.Series(res.streams).round(3).to_string())
