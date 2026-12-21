"""Level 3a · la planta grande (`full_on`): crudos A, B y C, dos CDU y el HDS.

Reutiliza la librería del Level 2 (la fórmula W y las herramientas de QAOA y de referencias clásicas) y añade lo
específico de tres crudos:

  - la etapa 1 de 14 qubits: crudos A, B, C (2 bits cada uno), temperaturas de corte A, B, C (2 bits cada una),
    CDU del crudo B y CDU del crudo C (1 bit cada una); la severidad del HDS se decide en clásico por modo
  - los techos de las codificaciones oficiales (16 qubits mixed-integer y 22 qubits discreta)
  - el óptimo continuo
  - los registros del estado del tanque (masa, azufre total y cetano total) como polinomios por crudo, para el circuito
"""

import sys
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import differential_evolution

LEVEL3 = Path(__file__).resolve().parent
ROOT = LEVEL3.parent
sys.path.insert(0, str(ROOT / "Level_2"))

from library.common import R  # noqa: E402
from library.formula import Formula, best_severity  # noqa: E402

RESULTS = LEVEL3 / "results"
CACHE = RESULTS / "cache"
CACHE.mkdir(parents=True, exist_ok=True)

NQ = 14
CRUDES = ("A", "B", "C")


def formula():
    return Formula("full_on")


def mode_bits(n, nq=NQ):
    """Qubit j = carácter j del bitstring del modo (cada variable con el bit más significativo primero)."""
    return "".join(str((n >> j) & 1) for j in range(nq))


def mode_plan(F, bits, z=None):
    """Plan de un modo de 14 bits: crudo A, B, C · temperatura A, B, C · CDU del B · CDU del C."""
    V = F.VALS
    lv = [int(bits[2 * i:2 * i + 2], 2) for i in range(6)] + [int(bits[12]), int(bits[13])]
    return R.Plan(crude_kt={"A": V["crude_A"][lv[0]], "B": V["crude_B"][lv[1]], "C": V["crude_C"][lv[2]]},
                  alpha={X: R.alpha_from_temperature(F.inst, V[f"cut_temp_{X}"][lv[3 + i]]) for i, X in enumerate(CRUDES)},
                  cdu={"B": V["cdu_B"][lv[6]], "C": V["cdu_C"][lv[7]]}, hds_severity=z)


def stage1_table(F):
    """Los 16.384 modos de la etapa 1, cada uno con su mejor severidad del HDS calculada en clásico."""
    rows = []
    for n in range(2 ** NQ):
        b = mode_bits(n)
        m, ok, z, ev = best_severity(F, mode_plan(F, b))
        rows.append(dict(n=n, bits=b, margin=m, feasible=ok, z=z, formula_evals=ev))
    return pd.DataFrame(rows)


def official_mixed_ceiling(F):
    """Mejor modo de la codificación mixed-integer oficial (16 qubits; reparto continuo por la fórmula = LP)."""
    nm = R.num_qubits(F.inst, "mixed_integer")
    best = (-np.inf, None)
    for i in range(2 ** nm):
        b = format(i, f"0{nm}b")
        m, ok = F.margin_bits(b)
        if ok and m > best[0]:
            best = (m, b)
    return nm, best


def official_discrete_ceiling(F):
    """Mejor plan de la codificación discreta oficial (22 qubits, 4.194.304 planes), con el evaluador oficial.

    Se recorre por modos (16 bits) y, dentro de cada modo factible, los 64 repartos.
    """
    inst = F.inst
    nm, nd = R.num_qubits(inst, "mixed_integer"), R.num_qubits(inst)
    best, n_feas = (-np.inf, None), 0
    for i in range(2 ** nm):
        mb = format(i, f"0{nm}b")
        mode = R.decode(inst, mb, mode="mixed_integer")
        pre = R.evaluate(inst, mode)
        if any(k.startswith(("cdu", "hds_capacity", "availability")) for k in pre.violations):
            continue
        for j in range(2 ** (nd - nm)):
            b = mb + format(j, f"0{nd - nm}b")
            r = R.evaluate_bits(inst, b)
            if r.feasible:
                n_feas += 1
                if r.margin > best[0]:
                    best = (r.margin, b)
    return nd, best, n_feas


def continuous_optimum(F, seed=0):
    """Todo continuo (crudos, fracciones de corte, severidad); CDU de B y C por enumeración."""
    av = [F.inst["crudes"][X]["availability_kt"] for X in CRUDES]
    best = (-np.inf, None)
    for cb, cc in product(["CDU-1", "CDU-2"], ["CDU-1", "CDU-2"]):
        def neg(x):
            plan = R.Plan(crude_kt=dict(zip(CRUDES, x[:3])), alpha=dict(zip(CRUDES, x[3:6])), cdu={"B": cb, "C": cc},
                          hds_severity=float(x[6]))
            m, ok = F.margin(plan)
            return -m if ok else 1e6
        r = differential_evolution(neg, [(0, av[0]), (0, av[1]), (0, av[2]), (0, 1), (0, 1), (0, 1), (0, 1)],
                                   seed=seed, popsize=20, maxiter=300, tol=1e-10, polish=True)
        if -r.fun > best[0]:
            best = (-r.fun, dict(crude_kt=np.round(r.x[:3], 2).tolist(), alpha=np.round(r.x[3:6], 4).tolist(),
                                 cdu={"B": cb, "C": cc}, z=round(float(r.x[6]), 4)))
    return best


def pool_register_coefs(F, B=6):
    """Coeficientes enteros de los registros M, S y C: suma por crudo de  α·x + β·x·t  (x, t = niveles 0..3)."""
    units = {X: F.VALS[f"crude_{X}"][1] for X in CRUDES}          # kt por nivel de crudo
    out = {}
    for key in "MSC":
        co = []
        for X in CRUDES:
            d = F.inst["crudes"][X]
            y, q, u = d["yields"], d["qualities"], units[X]
            base = [(y["ado_core"], q["ado_core"]), (0.5 * y["w_ka"], q["ka_swing"])]
            sw = (y["w_ar"] / 3, q["ar_swing"])
            if key == "M":
                co += [u * sum(f for f, _ in base), u * sw[0]]
            elif key == "S":
                co += [u * sum(f * p["sulphur_pct"] for f, p in base), u * sw[0] * sw[1]["sulphur_pct"]]
            else:
                co += [u * sum(f * p["cetane"] for f, p in base), u * sw[0] * sw[1]["cetane"]]
        rng_max = sum(3 * co[2 * i] + 9 * co[2 * i + 1] for i in range(3))
        out[key] = [round((2 ** B - 1) / rng_max * v) for v in co]
    return out


# ---------------------------------------------------------------------- Classiq
def classiq_pool_registers(F, B=6, shots=2000):
    """Sintetiza un circuito por registro (M, S, C) con los 3 crudos y comprueba por muestreo que coincide con el cálculo clásico."""
    from classiq import Constraints, ExecutionSession, Output, QNum, QStruct, allocate, create_model, hadamard_transform, qfunc, synthesize
    from library.common import circuit_metrics
    CI = pool_register_coefs(F, B)

    class Modo3(QStruct):
        a: QNum[2]
        b: QNum[2]
        c: QNum[2]
        ta: QNum[2]
        tb: QNum[2]
        tc: QNum[2]

    out = {"bits_por_registro": B, "registers": {}}
    for key in "MSC":
        co = CI[key]

        @qfunc
        def main(v: Output[Modo3], reg: Output[QNum]):
            allocate(v)
            hadamard_transform(v)
            reg |= (co[0] * v.a + co[1] * v.a * v.ta + co[2] * v.b + co[3] * v.b * v.tb
                    + co[4] * v.c + co[5] * v.c * v.tc)

        qp = synthesize(create_model(main, constraints=Constraints(max_width=28)))
        es = ExecutionSession(qp, num_shots=shots)
        res = es.sample()
        es.close()
        bad = 0
        for s in res.parsed_counts:
            v = {k: int(s.state["v"][k]) for k in ("a", "b", "c", "ta", "tb", "tc")}
            exp = (co[0] * v["a"] + co[1] * v["a"] * v["ta"] + co[2] * v["b"] + co[3] * v["b"] * v["tb"]
                   + co[4] * v["c"] + co[5] * v["c"] * v["tc"])
            bad += int(round(float(s.state["reg"]))) != exp
        out["registers"][key] = {**circuit_metrics(qp), "estados_medidos": len(res.parsed_counts), "discrepancias": bad}
    return out


def classiq_qaoa_partial(terms, sizes=(250, 500, 1000), timeout_s=1800):
    """Sintetiza una capa de QAOA (p = 1) de 14 qubits con los K términos de mayor peso del coste, para medir
    cómo crecen las puertas con el número de términos y estimar el circuito completo."""
    import time
    from classiq import Constraints, Preferences, create_model, synthesize
    from library.common import circuit_metrics
    from library.qaoa import build_qaoa_model
    order = sorted(terms, key=lambda t: -abs(t[0]))
    out = {"terminos_totales": len(terms), "puntos": []}
    for K in sizes:
        t0 = time.time()
        try:
            qp = synthesize(create_model(build_qaoa_model(NQ, 1, order[:K]), constraints=Constraints(max_width=28),
                                         preferences=Preferences(timeout_seconds=timeout_s)))
            out["puntos"].append(dict(terminos=K, **circuit_metrics(qp), sintesis_s=round(time.time() - t0, 1)))
        except Exception as e:  # noqa: BLE001
            out["puntos"].append(dict(terminos=K, error=repr(e)[:200], sintesis_s=round(time.time() - t0, 1)))
        (CACHE / "qaoa_14q_sintesis_parcial.json").write_text(__import__("json").dumps(out, indent=1), encoding="utf-8")
    return out
