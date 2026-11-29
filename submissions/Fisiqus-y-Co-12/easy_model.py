import json, math, time
from pathlib import Path
from functools import reduce
from operator import and_, or_
import numpy as np
import pandas as pd
from sympy import And, Not, Or, SOPform, false, symbols, true
import refinery as rf
OFFSET=50000.
SCALE=100000.
def walsh_coefficients(values):
    result = np.array(values, dtype=float, copy=True)
    stride = 1
    while stride < len(result):
        pairs = result.reshape(-1, 2 * stride)
        left = pairs[:, :stride].copy()
        right = pairs[:, stride:].copy()
        pairs[:, :stride] = left + right
        pairs[:, stride:] = left - right
        stride *= 2
    return result / len(result)

def gray_phase_schedule(n, coefficients):
    """CX/RZ schedule for exp(+i gamma reward), up to a global phase.

    Index x[0] is the most significant bit of the canonical state index.
    Gray traversal reuses parity computations; each target is restored.
    """
    schedule = []
    for target in range(n):
        last_gray = 0
        for k in range(1 << target):
            gray = k ^ (k >> 1)
            if k:
                changed = (gray ^ last_gray).bit_length() - 1
                schedule.append(("cx", changed, target))
            mask = 1 << (n - 1 - target)
            for j in range(target):
                if gray & (1 << j):
                    mask |= 1 << (n - 1 - j)
            coefficient = float(coefficients[mask])
            if coefficient != 0.0:
                schedule.append(("rz", -2 * coefficient, target))
            last_gray = gray
        # Close the Gray traversal; controls and target return to their inputs.
        if target:
            assert last_gray == 1 << (target - 1)
            schedule.append(("cx", target - 1, target))
    return schedule

def expand_bits(bits, n):
    """Canonical order: A,C,T_A,T_C,premium,HC,import; MSB first."""
    if n not in (10, 12, 14) or len(bits) != n:
        raise ValueError("Use a 10-, 12-, or 14-bit state")
    return list(bits) + [0] * (14 - n)



def levels(bits):
    return [2 * bits[j] + bits[j + 1] for j in range(0, 14, 2)]



def process_quantities(v):
    a, c, ta, tc, p, h, imp = v
    fa, fc = 60 * a, 80 * c
    light = .52 * fa + .40 * fc
    residue = (.235 - ta / 60) * fa + (.355 - tc / 60) * fc
    pool = (.245 + ta / 60) * fa + (.245 + tc / 60) * fc
    sulphur_inventory = (.030 + .010 * ta) * fa + (.10965 + (7 / 300) * tc) * fc
    cetane_inventory = (13.15 + (43 / 60) * ta) * fa + (11.945 + (2 / 3) * tc) * fc
    return fa, fc, light, residue, pool, sulphur_inventory, cetane_inventory



def margin(v):
    """Same expression for Python levels and Qmod symbolic expressions; kEUR."""
    a, c, ta, tc, p, h, imp = v
    fa, fc, light, residue, pool, _, _ = process_quantities(v)
    return (600 * light + 320 * residue
            + pool * (620 + (80 / 6) * p - 20 * h)
            + 75 * imp - 490 * fa - 430 * fc)



def _cubes(indices):
    """Minimize an 8-bit truth table; a cube is a tuple of (bit,value)."""
    if not indices:
        return []
    syms = symbols("u0:8")
    form = SOPform(syms, [list(map(int, f"{i:08b}")) for i in indices])
    if form == true:
        return [()]
    if form == false:
        return []
    terms = form.args if form.func == Or else (form,)
    result = []
    for term in terms:
        literals = term.args if term.func == And else (term,)
        cube = []
        for literal in literals:
            negated = literal.func == Not
            symbol = literal.args[0] if negated else literal
            cube.append((syms.index(symbol), 0 if negated else 1))
        result.append(tuple(sorted(cube)))
    return result



def _predicate(bits, cubes):
    terms = [reduce(and_, (bits[j] == value for j, value in cube), True)
             for cube in cubes]
    return reduce(or_, terms, False)



class EasyProblem:
    def __init__(self, n=14):
        if n not in (10, 12, 14):
            raise ValueError("n must be 10, 12, or 14")
        if rf is None:
            raise ImportError("Run from the challenge repository with refinery installed.")
        self.n = n
        self.instance = rf.load_instance("easy")
        self.preprocessing_seconds = 0.0
        self.build_constraints()

    def build_constraints(self):
        start = time.perf_counter()
        capacity, standard = [], []
        premium = {(p, minimum): [] for p in range(1, 4) for minimum in range(4)}
        for index in range(256):
            upstream = list(map(int, f"{index:08b}"))
            v = levels(upstream + [0] * 6)
            fa, fc, _, _, pool, sulphur, cetane = process_quantities(v)
            if fa + fc <= 300 + 1e-9:
                capacity.append(index)
            if sulphur <= .25 * pool + 1e-9 and cetane >= 49 * pool - 1e-9:
                standard.append(index)
            for p in range(1, 4):
                # Premium inequalities multiplied by six, no pool division.
                for imp in range(4):
                    imports = 15 * imp
                    good_s = p * (sulphur - .07 * pool) <= .36 * imports + 1e-9
                    good_c = p * (55 * pool - cetane) <= 42 * imports + 1e-9
                    if good_s and good_c:
                        premium[p, imp].append(index)
                        break  # Higher import levels remain feasible.
        self.capacity_cubes = _cubes(capacity)
        self.standard_cubes = _cubes(standard)
        self.premium_cubes = {k: _cubes(v) for k, v in premium.items() if v}
        self.preprocessing_seconds = time.perf_counter() - start

    def feasible(self, full_bits):
        _, _, _, _, p, h, imp = levels(full_bits)
        cap = _predicate(full_bits[:8], self.capacity_cubes)
        std = _predicate(full_bits[:8], self.standard_cubes) | ((p == 3) & (h == 3))
        prem = (p == 0)
        for (p_level, minimum_import), cubes in self.premium_cubes.items():
            prem = prem | ((p == p_level) & (imp >= minimum_import)
                           & _predicate(full_bits[:8], cubes))
        return cap & std & prem

    def reward(self, full_bits):
        return (margin(levels(full_bits)) + OFFSET) / SCALE if self.feasible(full_bits) else 0.0

    def canonical(self, bits):
        return "".join(str(int(b)) for b in expand_bits(bits, self.n))

    def validate(self):
        """Exhaustively compare arithmetic and compiled predicates with referee."""
        start = time.perf_counter()
        rows = []
        for i in range(2 ** self.n):
            active = list(map(int, f"{i:0{self.n}b}"))
            full = expand_bits(active, self.n)
            bits = self.canonical(active)
            result = rf.evaluate(self.instance, rf.decode(self.instance, bits))
            np.testing.assert_allclose(margin(levels(full)), result.margin, atol=1e-7, rtol=0)
            assert bool(self.feasible(full)) == result.feasible, bits
            rows.append((bits, result.margin, result.feasible))
        self.table = pd.DataFrame(rows, columns=["bits", "margin_kEUR", "feasible"])
        good = self.table[self.table.feasible]
        self.optimum = float(good.margin_kEUR.max())
        self.optimal = self.table.feasible.to_numpy() & np.isclose(
            self.table.margin_kEUR.to_numpy(), self.optimum, atol=1e-7, rtol=0)
        self.feasible_mask = self.table.feasible.to_numpy()
        self.rewards = np.where(self.feasible_mask,
                                (self.table.margin_kEUR.to_numpy() + OFFSET) / SCALE, 0.)
        assert self.rewards[self.feasible_mask].min() > 0
        self.validation_seconds = time.perf_counter() - start
        return {"plan_qubits": self.n, "N": 2 ** self.n,
                "feasible": int(self.feasible_mask.sum()),
                "optimal_bitstrings": int(self.optimal.sum()),
                "optimum_kEUR": self.optimum,
                "quality_cases_precomputed": 256,
                "preprocessing_seconds": self.preprocessing_seconds,
                "validation_evaluations": 2 ** self.n,
                "validation_seconds": self.validation_seconds}

    def classiq_model(self, p=1):
        from classiq import (qfunc, QArray, QBit, Output, CArray, CReal, CInt, repeat,
                             allocate, hadamard_transform, CX, RZ, RX,
                             Constraints, Preferences, create_model)
        if not hasattr(self, "table"):
            self.validate()
        before = time.perf_counter()
        coefficients = walsh_coefficients(self.rewards)
        # Walsh is its own inverse, after the normalization convention is handled.
        recovered = walsh_coefficients(coefficients) * len(coefficients)
        np.testing.assert_allclose(recovered, self.rewards, atol=1e-12, rtol=0)
        schedule = gray_phase_schedule(self.n, coefficients)
        blocks = []
        for target in range(self.n):
            angles, controls = [], []
            previous = 0
            for k in range(1 << target):
                gray = k ^ (k >> 1)
                if k:
                    controls.append((gray ^ previous).bit_length() - 1)
                mask = (1 << (self.n - 1 - target))
                for j in range(target):
                    if gray & (1 << j):
                        mask |= 1 << (self.n - 1 - j)
                angles.append(-2 * float(coefficients[mask]))
                previous = gray
            blocks.append((target, angles, controls))
        self.phase_preprocessing_seconds = time.perf_counter() - before
        self.phase_encoding = "exact reward-table Walsh/Gray CX-RZ phase"
        n = self.n

        @qfunc
        def gray_block(angles: CArray[CReal], controls: CArray[CInt],
                       gamma: CReal, target: CInt, x: QArray[QBit, n]):
            RZ(angles[0] * gamma, x[target])
            repeat(controls.len, lambda k: [
                CX(x[controls[k]], x[target]),
                RZ(angles[k + 1] * gamma, x[target]),
            ])

        @qfunc
        def main(params: CArray[CReal, 2 * p], x: Output[QArray[QBit, n]]):
            allocate(n, x)
            hadamard_transform(x)
            for layer in range(p):
                for target, angles, controls in blocks:
                    if target:
                        gray_block(angles, controls, params[layer], target, x)
                        CX(x[target - 1], x[target])
                    else:
                        RZ(angles[0] * params[layer], x[0])
                for j in range(n):
                    RX(params[p + layer], x[j])

        print(f"Exact table phase n={n}, p={p}: {2**n} precomputed rewards; "
              f"{sum(g[0]=='cx' for g in schedule)*p} explicit CX; "
              f"{sum(g[0]=='rz' for g in schedule)*p} explicit RZ. "
              "No arithmetic workspace registers.", flush=True)
        return create_model(
            main, constraints=Constraints(max_width=28, optimization_parameter="width"),
            preferences=Preferences(optimization_level=1))



def _counts(sample):
    """SDK parsed_counts is available on both old and new sample wrappers."""
    if not hasattr(sample, "parsed_counts"):
        raise TypeError("Expected Classiq sample result with parsed_counts; inspect your SDK version")
    return sample.parsed_counts



def _active_bits(state, n):
    value = state["x"]
    if isinstance(value, (list, tuple, np.ndarray)):
        if len(value) != n:
            raise ValueError("Unexpected output register length")
        return [int(b) for b in value]
    raise TypeError("Expected x parsed as a QBit array; do not guess bit endianness")



def sample_rows(problem, sample):
    rows = []
    for entry in _counts(sample):
        bits = problem.canonical(_active_bits(entry.state, problem.n))
        result = rf.evaluate(problem.instance, rf.decode(problem.instance, bits))
        rows.append({"bits": bits, "count": int(entry.shots),
                     "margin_kEUR": result.margin, "feasible": result.feasible,
                     "optimal": result.feasible and math.isclose(
                         result.margin, problem.optimum, abs_tol=1e-7, rel_tol=0)})
    frame = pd.DataFrame(rows)
    if frame.empty or frame["count"].sum() == 0:
        raise ValueError("No shots in sample")
    return frame



def summarize(problem, frame):
    shots = int(frame["count"].sum())
    pf = float(frame.loc[frame.feasible, "count"].sum() / shots)
    po = float(frame.loc[frame.optimal, "count"].sum() / shots)
    good = frame[frame.feasible]
    if good.empty:
        best_bits, best_margin, gap = None, None, None
    else:
        best = good.loc[good.margin_kEUR.idxmax()]
        best_bits, best_margin = best.bits, float(best.margin_kEUR)
        gap = (problem.optimum - best_margin) / problem.optimum
    # Empirical plug-in estimate, not a confidence guarantee; 0 observed is unknown.
    q90 = (1 if po == 1 else math.ceil(math.log(.1) / math.log1p(-po))) if po > 0 else None
    return {"final_shots": shots, "P_feasible": pf, "P_optimal": po,
            "best_bits": best_bits, "best_margin_kEUR": best_margin,
            "gap_to_discrete": gap, "estimated_final_shots_90": q90}

