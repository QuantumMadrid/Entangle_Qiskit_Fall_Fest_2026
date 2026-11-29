"""Run in the SAME notebook kernel: %run -i level1_width_fix.py

Requires the original notebook's EasyProblem, problems and run_classiq.
An exact tabulated phase is a declared simulator shortcut, not a scalable oracle.
"""
import json
import time
from pathlib import Path
import numpy as np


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


def width_safe_model(self, p=1):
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


if "EasyProblem" in globals():
    EasyProblem.classiq_model = width_safe_model
    for problem in globals().get("problems", {}).values():
        # A cache entry from the arithmetic model must never be reused here.
        problem._program_cache = {}
    if "_arithmetic_run_classiq" not in globals():
        _arithmetic_run_classiq = run_classiq

    def run_classiq(problem, *args, **kwargs):
        # Separate new outputs so arithmetic and table runs cannot overwrite.
        kwargs.setdefault("out_dir", "level1_table_benchmark")
        summary, history, final = _arithmetic_run_classiq(problem, *args, **kwargs)
        summary["phase_encoding"] = "exact reward-table Walsh/Gray CX-RZ phase"
        summary["objective_preprocessing"] = (
            "Full enumeration: 2^n refinery evaluations, exact feasible reward table, "
            "classical Walsh transform, Gray-code parity network. Simulator shortcut.")
        summary["phase_preprocessing_evaluations"] = 2 ** problem.n
        summary["phase_preprocessing_seconds"] = getattr(problem, "phase_preprocessing_seconds", None)
        summary["cached_validation_seconds"] = getattr(problem, "validation_seconds", None)
        folder = Path(kwargs["out_dir"])
        tag = f"n{problem.n}_p{summary['p']}_seed{summary['seed']}"
        (folder / f"{tag}_summary.json").write_text(json.dumps(summary, indent=2, default=str))
        return summary, history, final

    print("Installed exact tabulated-phase implementation; old circuit caches cleared.")
    print("This changes the quantum encoding, so keep its resource/quality results separately.")
else:
    print("Functions loaded. To patch an existing notebook, use %run -i level1_width_fix.py")
