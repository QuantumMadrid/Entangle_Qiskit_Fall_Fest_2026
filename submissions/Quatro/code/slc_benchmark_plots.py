"""Plot the existing forward SLC results and the modelled SLC tradeoff.

Run in the notebook's current kernel with ``%run -i slc_benchmark_plots.py``.
This script does not submit quantum jobs.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from qiskit_addon_slc.bounds import compute_local_scales
from qiskit_addon_utils.exp_vals.expectation_values import executor_expectation_values
from qiskit_addon_utils.noise_management.post_selection import PostSelector


ideal = 0.6953125
learning_seconds = float(nl_job.usage())
selector = PostSelector.from_circuit(
    circuit=final_template_circuit, coupling_map=backend.coupling_map
)
strategies = {
    "node": ("o", "tab:blue"),
    "edge": ("s", "tab:orange"),
    "none": ("^", "tab:green"),
}
experiments = [
    (128, results_exec[0], float(job_exec.usage())),
    (512, results_exec_512[0], float(job_exec_512.usage())),
]

fig, ax = plt.subplots(figsize=(8, 5))
for strategy, (marker, color) in strategies.items():
    for randomizations, datum, execution_seconds in experiments:
        mask = None if strategy == "none" else selector.compute_mask(datum, strategy=strategy)
        if mask is not None and not mask.any():
            raise ValueError(f"{randomizations} randomizations, {strategy}: no shots kept")
        value, _ = executor_expectation_values(
            datum["meas"],
            reverser_measured,
            None,
            avg_axis=0,
            measurement_flips=datum["measurement_flips.meas"],
            pauli_signs=datum["pauli_signs"],
            postselect_mask=mask,
            gamma_factor=gamma,
            rescale_factors=trex,
        )[0]
        total_seconds = learning_seconds + execution_seconds
        error = abs(float(value) - ideal)
        ax.scatter(
            total_seconds, error, marker=marker, color=color,
            label=strategy if randomizations == 128 else None,
        )
        ax.annotate(
            str(randomizations), (total_seconds, error),
            xytext=(5, -12 if strategy == "node" else 5),
            textcoords="offset points", fontsize=8,
        )
        print(
            f"{randomizations:>3} randomizations, {strategy:>4}: "
            f"estimate={float(value):.6f}, absolute error={error:.6f}, "
            f"standalone QPU time={total_seconds:g} s"
        )

ax.set(
    xlabel="QPU seconds (full learning cost + one execution)",
    ylabel="Absolute error against ideal",
    title=f"SLC + TREX: observed error vs QPU time ({backend.name})",
)
ax.grid(True, alpha=0.3)
ax.legend(title="Post-selection")
fig.tight_layout()
error_path = Path("slc_absolute_error_vs_qpu_time.png")
fig.savefig(error_path, dpi=160)
plt.show()

if not np.isclose(float(sampling_cost), float(gamma) ** 2, rtol=1e-8):
    raise ValueError("Current sampling_cost and gamma do not match; check the forward model state.")

_, full_cost, _ = compute_local_scales(
    boxed_circuit, merged_bounds, refs_2_plm,
    sampling_cost_budget=np.inf, bias_tolerance=0.0,
)
budgets = np.unique(
    np.append(np.linspace(1.0, max(full_cost, float(sampling_cost)), 25), float(sampling_cost))
)
costs = []
biases = []
for budget in budgets:
    _, cost, bias = compute_local_scales(
        boxed_circuit, merged_bounds, refs_2_plm,
        sampling_cost_budget=float(budget), bias_tolerance=0.0,
    )
    costs.append(cost)
    biases.append(bias)

fig, ax = plt.subplots(figsize=(8, 5))
ax.plot(costs, biases, ".-", label="Modelled budget sweep")
ax.scatter(
    [sampling_cost], [residual_bias], marker="*", s=150, color="tab:red",
    zorder=3, label="Current setup",
)
ax.set(
    xlabel="Achieved sampling overhead (gamma squared)",
    ylabel="Modelled residual bias bound",
    title=f"SLC: modelled bias vs sampling overhead ({backend.name})",
)
ax.grid(True, alpha=0.3)
ax.legend()
fig.tight_layout()
tradeoff_path = Path("slc_model_bias_vs_sampling_cost.png")
fig.savefig(tradeoff_path, dpi=160)
plt.show()

print(f"\nPlots saved: {error_path.resolve()} and {tradeoff_path.resolve()}")
print(
    "Each error point charges the full learning cost to that single execution. "
    "The two historical executions shared one learning job."
)
print("The bias curve is conditional on the learned model; it is not measured hardware bias.")
