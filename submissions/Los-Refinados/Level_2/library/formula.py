"""Vía 2b: la refinería en dos etapas unidas por el estado del tanque de diésel.

Etapa 1 (operación): cantidades de crudo, temperaturas de corte, CDU del crudo C, severidad del HDS.
                     Fija el tanque ANTES del HDS: masa M, azufre total S = M·s, cetano total C = M·c
                     (sumas por crudo, sin divisiones).
Etapa 2 (reparto):   HDS + reparto Premium / Standard / hidrocraqueador + importación. Su valor es una
                     FÓRMULA CERRADA del estado del tanque, W(M, S, C, z), que sustituye al LP del reparto.

    margen(plan) = parte_crudos(plan) + W(M, S, C, z)

Validada contra refinery.complete_plan (el LP) en los 2.048 modos de `intermediate` (error 1e-11 kEUR).
"""

from itertools import product

import numpy as np
import pandas as pd
from scipy.optimize import differential_evolution, minimize_scalar

from .common import R


class Formula:
    def __init__(self, level="intermediate"):
        self.inst = R.load_instance(level)
        P = self.inst["products"]
        self.PR, self.SD = P["premium_diesel"], P["standard_diesel"]
        self.IMP = self.inst["import_component"]
        self.HC = self.inst["prices"]["hydrocracker_feed_netback_eur_t"]
        self.HDS_CAP = self.inst.get("hds", {}).get("capacity_kt")
        self.VALS = {v["name"]: v["values"] for v in R.decision_variables(self.inst)}

    # ------------------------------------------------------------------ etapa 2
    def V(self, M, s, c):
        """Valor del reparto (kEUR) por encima de mandar todo el tanque al hidrocraqueador.

        M: masa del tanque tras el HDS (kt) · s: azufre (%) · c: cetano.
        Importación al tope (dominancia: +5 EUR/t y solo mejora las especificaciones del Premium).
        Premium = mín(ventas, M, límite de azufre, límite de cetano); el Standard se lleva el resto si cumple.
        """
        PR, SD, IMP = self.PR, self.SD, self.IMP
        imp = IMP["availability_kt"]
        caps = [PR["max_sales_kt"] - imp, M]
        if s > PR["sulphur_max_pct"]:
            caps.append(imp * (PR["sulphur_max_pct"] - IMP["sulphur_pct"]) / (s - PR["sulphur_max_pct"]))
        if c < PR["cetane_min"]:
            caps.append(imp * (IMP["cetane"] - PR["cetane_min"]) / (PR["cetane_min"] - c))
        prem = max(0.0, min(caps))
        std_ok = (s <= SD["sulphur_max_pct"] + 1e-12) and (c >= SD["cetane_min"] - 1e-12)
        std = min(M - prem, SD["max_sales_kt"]) if std_ok else 0.0
        return ((PR["price_eur_t"] - self.HC) * prem + (SD["price_eur_t"] - self.HC) * std
                + (PR["price_eur_t"] - IMP["price_eur_t"]) * imp)

    def W(self, M, S, C, z):
        """Valor de todo lo que pasa desde el tanque (HDS + reparto + hidrocraqueador) -> (kEUR, factible)."""
        if M <= 0:
            return self.V(0, 0, 0), True
        s_in, c = S / M, C / M
        if z is None:
            Mp, s_out, cost = M, s_in, 0.0
        else:
            if self.HDS_CAP is None or M > self.HDS_CAP + 1e-9:
                return -1e9, False
            s_out, eta = R.hds_outlet(s_in, M / self.HDS_CAP, z)
            Mp, cost = eta * M, M * R.hds_cost_eur_t(self.inst, z)
        return self.HC * Mp - cost + self.V(Mp, s_out, c), True

    # ------------------------------------------------------------------ etapa 1
    def pool_state(self, plan):
        """(M, S, C, parte_crudos, cdu_ok) de un plan, con el tanque ANTES del HDS."""
        pre = R.evaluate(self.inst, R.Plan(crude_kt=plan.crude_kt, alpha=plan.alpha, cdu=plan.cdu))
        M = pre.streams["pool_kt"]
        cdu_ok = not any(k.startswith(("cdu", "availability", "alpha")) for k in pre.violations)
        return (M, M * pre.streams["pool_sulphur_pct"], M * pre.streams["pool_cetane"],
                pre.margin - self.HC * M, cdu_ok)

    def margin(self, plan):
        """Mejor margen de un plan de operación, con la etapa 2 resuelta por la fórmula -> (kEUR, factible)."""
        M, S, C, crude_part, cdu_ok = self.pool_state(plan)
        w, ok = self.W(M, S, C, plan.hds_severity)
        return crude_part + w, bool(cdu_ok and ok)

    def margin_bits(self, bits):
        """Margen de un bitstring de la codificación mixed-integer oficial."""
        return self.margin(R.decode(self.inst, bits, mode="mixed_integer"))


# ---------------------------------------------------------------------- la etapa 1 de 9 qubits
NQ_STAGE1 = 9   # crudo A (2) · crudo C (2) · temperatura A (2) · temperatura C (2) · CDU del crudo C (1)


def mode_bits(n, nq=NQ_STAGE1):
    """Qubit j = carácter j del bitstring del modo (cada variable con el bit más significativo primero)."""
    return "".join(str((n >> j) & 1) for j in range(nq))


def mode_plan(F, bits, z=None):
    """refinery.Plan de un modo de 9 bits de la etapa 1 (con severidad z del HDS, o None para bypass)."""
    V = F.VALS
    lv = [int(bits[0:2], 2), int(bits[2:4], 2), int(bits[4:6], 2), int(bits[6:8], 2), int(bits[8])]
    return R.Plan(crude_kt={"A": V["crude_A"][lv[0]], "C": V["crude_C"][lv[1]]},
                  alpha={"A": R.alpha_from_temperature(F.inst, V["cut_temp_A"][lv[2]]),
                         "C": R.alpha_from_temperature(F.inst, V["cut_temp_C"][lv[3]])},
                  cdu={"C": V["cdu_C"][lv[4]]}, hds_severity=z)


def best_severity(F, base_plan):
    """Mejor ajuste del HDS para un plan de operación: bypass, o z en [0, 1] con la búsqueda acotada de Brent.

    Devuelve (margen, factible, z, evaluaciones_de_la_fórmula).
    """
    evals = [0]
    cands = []
    m0, ok0 = F.margin(R.Plan(base_plan.crude_kt, base_plan.alpha, base_plan.cdu, hds_severity=None))
    evals[0] += 1
    if ok0:
        cands.append((m0, None))

    def neg(z):
        evals[0] += 1
        m, ok = F.margin(R.Plan(base_plan.crude_kt, base_plan.alpha, base_plan.cdu, hds_severity=float(z)))
        return -m if ok else 1e9

    r = minimize_scalar(neg, bounds=(0, 1), method="bounded", options={"xatol": 1e-6})
    if r.fun < 1e8:
        cands.append((-r.fun, float(r.x)))
    if not cands:
        return -np.inf, False, None, evals[0]
    m, z = max(cands, key=lambda t: t[0])
    return m, True, z, evals[0]


def stage1_table(F):
    """Los 512 modos de la etapa 1, cada uno con su mejor severidad del HDS calculada en clásico."""
    rows = []
    for n in range(2 ** NQ_STAGE1):
        b = mode_bits(n)
        m, ok, z, ev = best_severity(F, mode_plan(F, b))
        rows.append(dict(n=n, bits=b, margin=m, feasible=ok, z=z, formula_evals=ev))
    return pd.DataFrame(rows)


def encoding_ceiling(F, nA, nC, nT, nz, classical_severity=False):
    """Mejor plan que puede representar una codificación (bits por variable), evaluado con la fórmula.

    nA, nC: bits del crudo A / C · nT: bits de cada temperatura de corte · nz: bits de la severidad del HDS
    (2 = oficial {bypass, 0, 0,5, 1}). Con classical_severity, z se optimiza en clásico para cada modo.
    Devuelve (qubits, mejor margen).
    """
    V = F.VALS
    A = V["crude_A"] if nA == 2 else np.linspace(0, 180, 2 ** nA)
    C = V["crude_C"] if nC == 2 else np.linspace(0, 240, 2 ** nC)
    T = V["cut_temp_A"] if nT == 2 else np.linspace(345, 375, 2 ** nT)
    Z = V["hds_severity"] if nz == 2 else [None] + list(np.linspace(0, 1, 2 ** nz - 1))
    best = -np.inf
    for a, c, ta, tc, cdu in product(A, C, T, T, ["CDU-1", "CDU-2"]):
        base = R.Plan(crude_kt={"A": a, "C": c}, alpha={"A": (ta - 345) / 30, "C": (tc - 345) / 30}, cdu={"C": cdu})
        if classical_severity:
            m, ok, _, _ = best_severity(F, base)
            best = max(best, m if ok else -np.inf)
        else:
            for z in Z:
                m, ok = F.margin(R.Plan(base.crude_kt, base.alpha, base.cdu, hds_severity=z))
                if ok:
                    best = max(best, m)
    qubits = nA + nC + 2 * nT + 1 + (0 if classical_severity else nz)
    return qubits, best


def continuous_optimum(F, seed=0):
    """Todo continuo (crudos, fracciones de corte, severidad); CDU y bypass por enumeración."""
    best = (-np.inf, None)
    for cdu, hds in product(["CDU-1", "CDU-2"], [False, True]):
        def neg(x):
            plan = R.Plan(crude_kt={"A": x[0], "C": x[1]}, alpha={"A": x[2], "C": x[3]}, cdu={"C": cdu},
                          hds_severity=(float(x[4]) if hds else None))
            m, ok = F.margin(plan)
            return -m if ok else 1e6
        bounds = [(0, 180), (0, 260), (0, 1), (0, 1)] + ([(0, 1)] if hds else [])
        r = differential_evolution(neg, bounds, seed=seed, popsize=25, maxiter=300, tol=1e-10, polish=True)
        if -r.fun > best[0]:
            best = (-r.fun, dict(crude_kt=[round(r.x[0], 2), round(r.x[1], 2)], alpha=[round(r.x[2], 4), round(r.x[3], 4)],
                                 cdu=cdu, z=round(float(r.x[4]), 4) if hds else None))
    return best
