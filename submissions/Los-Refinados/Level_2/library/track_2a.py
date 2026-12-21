"""Vía 2a (todo discreto): el modelo de 15 qubits, la simulación de Grover / Dürr-Høyer y el modelo de Grover en Classiq.

Adaptado del cuaderno del equipo level2_quantum_v2.ipynb. La codificación oficial de 17 qubits se reduce a 15:
para cada (modo, parte Premium, parte hidrocraqueador) la importación se fija analíticamente en el mayor nivel
discreto que mantiene el Premium en especificación (deja +5 EUR/t), así que sus 2 qubits sobran.
Las variables de 2 qubits usan código Gray [0, 1, 3, 2].
"""

import math

import numpy as np

from .common import R

ENCODING = [
    {"name": "crude_A", "bits": 2, "values": [0.0, 60.0, 120.0, 180.0]},
    {"name": "crude_C", "bits": 2, "values": [0.0, 80.0, 160.0, 240.0]},
    {"name": "cut_temp_A", "bits": 2, "values": [345.0, 355.0, 365.0, 375.0]},
    {"name": "cut_temp_C", "bits": 2, "values": [345.0, 355.0, 365.0, 375.0]},
    {"name": "cdu_C", "bits": 1, "values": ["CDU-1", "CDU-2"]},
    {"name": "hds_severity", "bits": 2, "values": [None, 0.0, 0.5, 1.0]},
    {"name": "premium_share", "bits": 2, "values": [0.0, 1 / 6, 1 / 3, 0.5]},
    {"name": "hydrocracker_share", "bits": 2, "values": [0.0, 1 / 6, 1 / 3, 0.5]},
    {"name": "import", "bits": 2, "values": [0.0, 15.0, 30.0, 45.0]},
]
MODE = ENCODING[:6]                     # 11 bits: crudos, temperaturas, CDU, severidad
GRAY = [0, 1, 3, 2]
SHARES = [0.0, 1 / 6, 1 / 3, 0.5]
IMPORTS = [0.0, 15.0, 30.0, 45.0]


def gray_bits(bits, var_list):
    out, pos = [], 0
    for v in var_list:
        nb = v["bits"]
        val = int(bits[pos:pos + nb], 2)
        out.append(format(GRAY[val] if nb == 2 else val, f"0{nb}b"))
        pos += nb
    return "".join(out)


def decode(bits, var_list):
    out, pos = {}, 0
    for v in var_list:
        out[v["name"]] = v["values"][int(bits[pos:pos + v["bits"]], 2)]
        pos += v["bits"]
    return out


def stage1(inst, d):
    """Estado del tanque tras el HDS de un modo, con el modelo oficial de refinery."""
    plan = R.Plan(crude_kt={"A": d["crude_A"], "C": d["crude_C"]},
                  alpha={"A": R.alpha_from_temperature(inst, d["cut_temp_A"]),
                         "C": R.alpha_from_temperature(inst, d["cut_temp_C"])},
                  cdu={"C": d["cdu_C"]}, hds_severity=d["hds_severity"])
    r = R.evaluate(inst, plan)   # todo el tanque al hidrocraqueador, sin importación
    phys_ok = not any(k.startswith(("cdu", "hds_capacity")) for k in r.violations)
    M = r.streams["pool_kt"]
    return dict(phys_ok=phys_ok, plan=plan, pool_m=M, s_pct=r.streams["pool_sulphur_pct"], cet=r.streams["pool_cetane"])


def build_15q_table(inst):
    """Margen y factibilidad de los 2^15 planes (modo · Premium · hidrocraqueador), con la importación analítica.

    Cada entrada se calcula con refinery.evaluate. Devuelve márgenes, factibles, soporte físico y nivel de importación.
    """
    n_mode = 2 ** 11
    marg = np.full(2 ** 15, -1e9)
    feas = np.zeros(2 ** 15, bool)
    imp_lv = np.zeros(2 ** 15, int)
    supp_mode = np.zeros(n_mode, bool)
    for m in range(n_mode):
        d = decode(gray_bits(format(m, "011b"), MODE), MODE)
        st = stage1(inst, d)
        supp_mode[m] = st["phys_ok"]
        if not st["phys_ok"]:
            continue
        M, s, c = st["pool_m"], st["s_pct"], st["cet"]
        for ip in range(4):
            sp = SHARES[GRAY[ip]]
            if sp * M <= 1e-9:
                i_min = 0.0
            else:
                i_min = max(0.0, sp * M * (s - 0.07) / (0.07 - 0.01), sp * M * (55.0 - c) / (62.0 - 55.0))
            i_cap = min(45.0, 140.0 - sp * M)
            valid = [k for k, v in enumerate(IMPORTS) if i_min - 1e-9 <= v <= i_cap + 1e-9]
            for ih in range(4):
                shc = SHARES[GRAY[ih]]
                idx = (m << 4) | (ip << 2) | ih
                if not valid or 1 - sp - shc < -1e-9:
                    continue
                k_imp = valid[-1]
                plan = st["plan"]
                full = R.Plan(plan.crude_kt, plan.alpha, plan.cdu, premium_share=sp, standard_share=1 - sp - shc,
                              import_kt=IMPORTS[k_imp], hds_severity=plan.hds_severity)
                r = R.evaluate(inst, full)
                marg[idx], feas[idx] = (r.margin, r.feasible)
                imp_lv[idx] = GRAY.index(k_imp)
    return marg, feas, np.repeat(supp_mode, 16), imp_lv


def problem(name, n, marg, feas, supp):
    best = marg[feas].max()
    return dict(name=name, n=n, N=2 ** n, m=marg, f=feas, supp=supp, Ns=int(supp.sum()), best=best,
                opt=np.flatnonzero(feas & (marg >= best - 1e-6)))


def durr_hoyer(d, rng):
    """Una ejecución de Dürr-Høyer con la estadística exacta de Grover, restringida al soporte físico.

    Devuelve ((llamadas_al_oráculo, verificaciones_clásicas) al encontrar el óptimo por primera vez, o None),
    presupuesto e índice final.
    """
    idx = np.flatnonzero(d["supp"])
    Ns = len(idx)
    val = np.where(d["f"], d["m"], -np.inf)
    opt = set(d["opt"].tolist())
    budget = int(22.5 * math.sqrt(Ns) + 1.4 * math.log2(Ns) ** 2)
    y = int(rng.choice(idx))
    calls, ver = 0, 1
    t_opt = (0, 1) if y in opt else None
    while calls < budget and val[y] < d["best"] - 1e-6:
        marked = idx[val[idx] > val[y] + 1e-9]
        if len(marked) == 0:
            break
        theta = math.asin(math.sqrt(len(marked) / Ns))
        mm = 1.0
        while calls < budget:
            j = min(int(rng.integers(0, math.ceil(mm))), budget - calls)
            calls += j
            ver += 1
            if rng.random() < math.sin((2 * j + 1) * theta) ** 2:
                y = int(rng.choice(marked))
                if y in opt and t_opt is None:
                    t_opt = (calls, ver)
                break
            mm = min(1.2 * mm, math.sqrt(Ns))
    return t_opt, budget, y


def grover_model(d, threshold):
    """Búsqueda de Grover en Classiq sobre los n qubits del plan; el oráculo es una tabla de fases (atajo de simulador)."""
    from classiq import (CInt, Constraints, Output, Preferences, QNum, allocate, assign_phase_table, create_model,
                         grover_operator, hadamard_transform, power, qfunc)
    ph = [float(math.pi) if (d["f"][i] and d["m"][i] > threshold) else 0.0 for i in range(d["N"])]
    n = d["n"]

    @qfunc
    def main(reps: CInt, x: Output[QNum[n]]):
        allocate(x)
        hadamard_transform(x)
        power(reps, lambda: grover_operator(lambda t: assign_phase_table(ph, t), lambda t: hadamard_transform(t), x))

    return create_model(main, constraints=Constraints(max_width=28), preferences=Preferences(timeout_seconds=1800))


def coherent_arithmetic_oracle():
    """Oráculo aritmético coherente (sin tabla) de las reglas lineales de capacidad: CDU-1, carga del HDS y masa mínima.

    Demostración del equipo de la opción (a) del reto: no incluye la salida no lineal del HDS.
    """
    from classiq import (Constraints, H, Output, QBit, QNum, X, Z, allocate, control, create_model,
                         hadamard_transform, qfunc)

    @qfunc
    def main(fa: Output[QNum[2]], fc: Output[QNum[2]], cdu: Output[QNum[1]], sev: Output[QNum[2]], res: Output[QBit]):
        for v in (fa, fc, cdu, sev):
            allocate(v)
            hadamard_transform(v)
        allocate(res)
        X(res)
        H(res)
        control((60 * fa + 80 * fc - 80 * fc * cdu <= 180)
                & ((sev == 0) | (15 * fa + 20 * fc <= 90))
                & (15 * fa + 20 * fc >= 30),
                lambda: Z(res))

    return create_model(main, constraints=Constraints(max_width=28))


# ---------------------------------------------------------------------- opción (b): el HDS compilado en tablas
def _compiled_plan(inst, vals, mode, cdu, k, h, imp=50.0):
    a, c, ta, tc, s = mode & 3, (mode >> 2) & 3, (mode >> 4) & 3, (mode >> 6) & 3, (mode >> 8) & 3
    return R.Plan(crude_kt={"A": vals["crude_A"][a], "C": vals["crude_C"][c]},
                  alpha={"A": R.alpha_from_temperature(inst, vals["cut_temp_A"][ta]),
                         "C": R.alpha_from_temperature(inst, vals["cut_temp_C"][tc])},
                  cdu={"C": vals["cdu_C"][cdu]}, hds_severity=vals["hds_severity"][s],
                  premium_share=k / 6, standard_share=(6 - k - h) / 6, import_kt=imp)


def compile_hds_tables(inst):
    """Compila todo lo que pasa por el HDS en dos tablas de 1.024 modos (crudos, temperaturas, severidad).

    Plan de 15 qubits con la importación en su tope (50 kt): modo (10 bits) · CDU del crudo C · k (Premium) · h.
      t[modo] = nº de valores de k admitidos por el Premium y la capacidad del HDS (las reglas del Premium son
                monótonas en k, así que «el Premium cumple» equivale a k < t[modo])
      w[modo] = Standard_ok + 2·CDU1_ok
    Regla: factible = (CDU-2 o w ≥ 2) y (w impar o no se fabrica Standard) y k < t.
    Comprueba la regla contra refinery.evaluate en los 32.768 planes. Devuelve (t, w, errores, factibles).
    """
    vals = {v["name"]: v["values"] for v in R.decision_variables(inst)}
    bad = lambda viol, pre: any(n.startswith(p) for n in viol for p in pre)  # noqa: E731
    t, w = np.zeros(1024, int), np.zeros(1024, int)
    for mode in range(1024):
        cap = not bad(R.evaluate(inst, _compiled_plan(inst, vals, mode, 0, 0, 0)).violations, ["cdu_capacity[CDU-1]"])
        std = not bad(R.evaluate(inst, _compiled_plan(inst, vals, mode, 1, 0, 0)).violations, ["standard_diesel"])
        pre = [not bad(R.evaluate(inst, _compiled_plan(inst, vals, mode, 1, k, 6 - k if k else 6)).violations,
                       ["premium_diesel", "hds_capacity"]) for k in range(4)]
        assert all(pre[k + 1] <= pre[k] for k in range(3)), "las reglas del Premium deberían ser monótonas en k"
        t[mode], w[mode] = sum(pre), int(std) + 2 * int(cap)
    errors = feasible = 0
    for mode in range(1024):
        for cdu in range(2):
            for k in range(4):
                for h in range(4):
                    truth = R.evaluate(inst, _compiled_plan(inst, vals, mode, cdu, k, h)).feasible
                    rule = bool((cdu == 1 or w[mode] >= 2) and (w[mode] in (1, 3) or k + h == 6) and k < t[mode])
                    errors += truth != rule
                    feasible += truth
    return t, w, errors, feasible


def compiled_oracle_model(t, w):
    """Circuito que marca los planes factibles con dos consultas de tabla (t, w) y comparaciones sencillas."""
    from classiq import (Const, Constraints, Output, QBit, QNum, QStruct, X, allocate, control, create_model,
                         hadamard_transform, inplace_xor, qfunc, subscript, within_apply)
    T3, WT = [int(x) for x in t], [int(x) for x in w]

    class Plan2a(QStruct):
        mode: QNum[10]
        cdu: QNum[1]
        k: QNum[2]
        h: QNum[2]

    @qfunc
    def compute_flag(v: Const[Plan2a], f: QBit):
        tq, wq = QNum("tq", 3, False, 0), QNum("wq", 2, False, 0)
        cap, std, pre = QBit(), QBit(), QBit()

        def rules():
            allocate(tq)
            allocate(wq)
            inplace_xor(subscript(T3, v.mode), tq)
            inplace_xor(subscript(WT, v.mode), wq)
            allocate(cap)
            allocate(std)
            allocate(pre)
            inplace_xor((v.cdu == 1) | (wq >= 2), cap)
            inplace_xor((wq == 1) | (wq == 3) | (v.k + v.h == 6), std)
            inplace_xor(v.k < tq, pre)

        within_apply(rules, lambda: control([cap, std, pre], lambda: X(f)))

    @qfunc
    def main(v: Output[Plan2a], f: Output[QBit]):
        allocate(v)
        hadamard_transform(v)
        allocate(f)
        compute_flag(v, f)

    return create_model(main, constraints=Constraints(max_width=28))
