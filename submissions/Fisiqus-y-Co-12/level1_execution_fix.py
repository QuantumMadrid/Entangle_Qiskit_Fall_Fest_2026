"""Run after width fix: %run -i level1_execution_fix.py
Preserves successful synthesis, makes metric collection optional, and attempts
recovery of the last notebook failure's qprog without resynthesis.
"""
import sys
import json
import math
import time
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import minimize

# IPython normally retains the most recent traceback until another exception.
_tb = getattr(sys, "last_traceback", None)
if _tb is None:
    _tb = getattr(getattr(sys, "last_value", None), "__traceback__", None)
_recovered = False
while _tb is not None:
    _locals = _tb.tb_frame.f_locals
    if (_tb.tb_frame.f_code.co_name == "run_classiq"
            and "qprog" in _locals and "problem" in _locals):
        _problem = _locals["problem"]
        _program = _locals["qprog"]
        _p = _locals.get("p", 1)
        if getattr(_program, "data", None) is not None:
            if not hasattr(_problem, "_program_cache"):
                _problem._program_cache = {}
            _problem._program_cache[_p] = (_program, {
                "width": int(_program.data.width), "depth": None,
                "count_ops": {}, "two_qubit_gates": None,
                "unclassified_operations": [],
                "metrics_status": "previous_metrics_request_failed"})
            print(f"Recovered synthesized n={_problem.n}, p={_p}, width={_program.data.width}.")
            _recovered = True
    _tb = _tb.tb_next
del _tb
if not _recovered:
    print("No retained synthesized program found. The next run will synthesize once and cache it.")

def run_classiq(problem, p=1, seed=7, max_evals=30,
                train_shots=200, final_shots=2000, out_dir="level1_execution_results", collect_metrics=False):
    """One independent finite-shot training run; no hidden exact-expectation calls."""
    from classiq import synthesize, ExecutionSession, get_transpiled_circuit_metrics
    if not hasattr(problem, "table"):
        problem.validate()
    out = Path(out_dir)
    out.mkdir(exist_ok=True, parents=True)
    tag = f"n{problem.n}_p{p}_seed{seed}"
    start = time.perf_counter()
    if not hasattr(problem, "_program_cache"):
        problem._program_cache = {}
    if p not in problem._program_cache:
        print("Synthesizing circuit...", flush=True)
        qprog = synthesize(problem.classiq_model(p))
        synthesis_seconds = time.perf_counter() - start
        resources = {"width": int(qprog.data.width), "depth": None,
                     "count_ops": {}, "two_qubit_gates": None,
                     "unclassified_operations": [], "metrics_status": "not_requested"}
        # Preserve the successful synthesis BEFORE any optional metrics request.
        problem._program_cache[p] = (qprog, resources.copy())
    else:
        qprog, cached_resources = problem._program_cache[p]
        resources = cached_resources.copy()
        synthesis_seconds = 0.0
        print("Reusing saved synthesized circuit.", flush=True)
    assert int(qprog.data.width) <= 28
    resources["width"] = int(qprog.data.width)
    # Save the program independently of metrics or training success.
    try:
        (out / f"{tag}_program.json").write_text(qprog.model_dump_json())
    except Exception as error:
        print("Program file could not be written:", type(error).__name__, flush=True)
    if collect_metrics:
        try:
            metrics = get_transpiled_circuit_metrics(qprog)
            measured = metrics.model_dump() if hasattr(metrics, "model_dump") else dict(metrics)
            resources.update(measured)
            resources["metrics_status"] = "measured"
        except Exception as error:
            resources["metrics_status"] = "failed"
            resources["metrics_error"] = str(error)
            resources["depth"] = None
            resources["count_ops"] = {}
            print("Metrics request failed; preserving circuit and continuing.", flush=True)
    two_qubit = {"cx", "cz", "cy", "ch", "swap", "iswap", "ecr", "rzz", "rxx", "ryy",
                 "cp", "crx", "cry", "crz", "cu", "cu1", "cu3", "dcx", "csx"}
    one_qubit = {"id", "i", "x", "y", "z", "h", "s", "sdg", "t", "tdg", "sx", "sxdg",
                 "rx", "ry", "rz", "p", "u", "u1", "u2", "u3", "reset", "measure",
                 "barrier", "delay", "global_phase"}
    ops = {k.lower(): v for k, v in resources.get("count_ops", {}).items()}
    unknown = set(ops) - two_qubit - one_qubit
    resources["two_qubit_gates"] = (None if resources.get("metrics_status") != "measured" or unknown
                                     else sum(int(v) for k, v in ops.items() if k in two_qubit))
    resources["unclassified_operations"] = sorted(unknown)
    problem._program_cache[p] = (qprog, resources.copy())
    print("Synthesized width:", resources["width"], "Metrics:", resources["metrics_status"], flush=True)
    stem = out / tag
    Path(str(stem) + "_resources.json").write_text(json.dumps(resources, indent=2, default=str))
    rng = np.random.default_rng(seed)
    initial = np.r_[rng.uniform(0, 2 * np.pi, p), rng.uniform(0, np.pi, p)]
    history, all_samples, all_optimal_hits = [], [], []
    total_shots = 0
    first_success_budget = None
    with ExecutionSession(qprog) as session:
        def objective(params):
            nonlocal total_shots, first_success_budget
            sample = session.sample({"params": np.asarray(params).tolist()}, num_shots=train_shots)
            frame = sample_rows(problem, sample)
            actual = int(frame["count"].sum())
            total_shots += actual
            reward = np.where(frame.feasible, (frame.margin_kEUR + OFFSET) / SCALE, 0.)
            cost = -float(np.dot(frame["count"], reward) / actual)
            stats = summarize(problem, frame)
            if first_success_budget is None and bool(frame.optimal.any()):
                first_success_budget = total_shots
            history.append({"evaluation": len(history) + 1, "cost": cost,
                            "shots_cumulative": total_shots, "params": np.asarray(params).tolist(),
                            "P_feasible": stats["P_feasible"], "P_optimal": stats["P_optimal"]})
            all_samples.append(frame)
            all_optimal_hits.append(int(frame.loc[frame.optimal, "count"].sum()))
            pd.DataFrame(history).to_json(str(stem) + "_training.json", orient="records", indent=2)
            print(f"n={problem.n} p={p} eval={len(history)} cost={cost:.5f} "
                  f"P(feasible)={stats['P_feasible']:.3f} P(optimal)={stats['P_optimal']:.4f}", flush=True)
            return cost
        optimization = minimize(objective, initial, method="COBYLA",
                                options={"maxiter": max_evals, "rhobeg": .8, "tol": .03})
        # Reuse the best observed training parameters, rather than relying on last iterate.
        best_params = min(history, key=lambda row: row["cost"])["params"]
        final = sample_rows(problem, session.sample({"params": best_params}, num_shots=final_shots))
        if first_success_budget is None and bool(final.optimal.any()):
            first_success_budget = total_shots + int(final['count'].sum())
    final.to_csv(str(stem) + "_final.csv", index=False)
    combined = pd.concat(all_samples + [final], ignore_index=True)
    combined.to_csv(str(stem) + "_all_samples.csv", index=False)
    summary = summarize(problem, final)
    any_optimal = bool(combined.optimal.any())
    summary.update({"method": "Classiq QAOA", "plan_qubits": problem.n, "N": 2 ** problem.n,
                    "p": p, "seed": seed, "training_evaluations": len(history),
                    "training_shots": total_shots,
                    "total_shots": total_shots + int(final['count'].sum()),
                    "found_optimum_any_sample": any_optimal,
                    "first_success_job_end_budget": first_success_budget,
                    "any_sample_best": summarize(problem, combined),
                    "params": best_params,
                    "synthesis_seconds": synthesis_seconds,
                    "wall_seconds": time.perf_counter() - start,
                    "resources": resources,
                    "objective_preprocessing": "256 upstream quality cases -> Boolean cubes",
                    "classical_LP_calls": 0,
                    "optimizer_success": bool(optimization.success),
                    "optimizer_message": str(optimization.message)})
    if getattr(problem, "phase_encoding", None):
        summary["phase_encoding"] = problem.phase_encoding
        summary["objective_preprocessing"] = (
            "Full enumeration: 2^n refinery evaluations and exact tabulated Walsh/Gray phase; simulator shortcut")
        summary["phase_preprocessing_evaluations"] = 2**problem.n
        summary["phase_preprocessing_seconds"] = getattr(problem, "phase_preprocessing_seconds", None)
    Path(str(stem) + "_summary.json").write_text(json.dumps(summary, indent=2, default=str))
    return summary, pd.DataFrame(history), final

print("Installed run_classiq with metric collection disabled by default.")
print("Unknown depth and gate counts remain None; they are not zero.")
