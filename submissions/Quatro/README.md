# Noise Busters — Fall Fest 2026

This submission explores quantum error mitigation on a 15-qubit, one-dimensional transverse-field Ising circuit. The benchmark is the central two-qubit expectation value, \(\langle Z_6 Z_7\rangle\). The goal is to bring the hardware estimate closer to the reference while tracking the QPU cost of each strategy.

The experiments compare individual techniques and hybrid pipelines, including NoiseLearner, TREX, zero-noise extrapolation (ZNE), probabilistic error cancellation (PEC), Shaded Lightcones (SLC), and Propagated Noise Absorption (PNA). The slides summarize the accuracy-versus-cost comparison; the notebooks contain the implementations and run details.

> **Terminology:** The notebooks and slides use **PEC** (Probabilistic Error Cancellation). It may be written as “PCE” informally, but PEC is the acronym used in the material.

## Benchmark and findings

The target circuit is a Trotterized 15-qubit Ising chain, and the observable is measured on its central qubits. A mirror circuit—forward evolution followed by its inverse—provides a validation check with an ideal expectation value of 1.0.

Selected hardware results recorded in [`code/Notas.md`](Quatro/code/Notas.md):

| Strategy | Estimated \(\langle Z_6 Z_7\rangle\) | Absolute error | Recorded QPU cost |
|---|---:|---:|---:|
| Unmitigated baseline | 0.6190 | 0.0763 | 5 |
| ZNE + TREX, 40k shots (three runs) | 0.6658 (range 0.640–0.696) | 0.0296 | 78 |
| PNA + post-selection (PS), 30k shots | 0.6987 | 0.0030 | 236 |
| PNA + PS, 60k shots | 0.6961 | 0.0007 | 236 |
| SLC + TREX | 0.6807 | 0.0165 | 226 |
| NoiseLearner + PNA + PS + TREX (two runs) | 0.7030 (range 0.700–0.706) | 0.0077 | 128 |
| Jordan/free-fermion noise absorption (selected run) | — | 0.0005 | 270 |

These are observed runs, not guarantees: estimates and errors vary between executions. The recorded QPU-cost figures are reproduced as noted and should be treated as relative comparison values. In these experiments, ZNE + TREX improved on the baseline at lower recorded cost, while PNA-based and Jordan/free-fermion approaches reached smaller errors in selected runs at higher cost. The results illustrate the precision–resource trade-off rather than a universally best method.

## Techniques explored

- **NoiseLearnerV3** characterizes the device noise used by mitigation workflows; the learned model is backend-specific.
- **TREX** addresses measurement bias and is used as a layer in several combined strategies.
- **ZNE** increases noise through gate folding and extrapolates toward a zero-noise estimate. The hardware notebook combines it with TREX; the notes report useful improvement but noticeable run-to-run variation.
- **PEC** uses quasi-probability sampling to cancel modeled noise. The PEC notebook compares variants and readout correction.
- **SLC** (Shaded Lightcones) focuses PEC sampling on noise terms relevant to the observable, reducing sampling overhead relative to unshaded PEC.
- **PNA** (Propagated Noise Absorption) propagates learned noise into a modified observable. The experiments combine it with post-selection and, in some runs, TREX.
- **Other experiments** include Pauli twirling, dynamical decoupling, post-selection, and a Jordan–Wigner/free-fermion noise-absorption approach.

## Repository contents

- [`slides.pdf`](Quatro/slides.pdf) — presentation of the motivation, benchmark comparison, and accuracy-versus-QPU-cost framing.
- [`code/Notas.md`](Quatro/code/Notas.md) — experiment notes, selected measurements, and reported costs.
- [`code/noise_busters_Daniel.ipynb`](Quatro/code/noise_busters_Daniel.ipynb) — Noise Busters challenge notebook and mitigation workflow.
- [`code/noise_busters_Daniel_experimental.ipynb`](Quatro/code/noise_busters_Daniel_experimental.ipynb) — experimental variant of the challenge notebook.
- [`code/SLC_magnetization_partner_lab (1).ipynb`](<Quatro/code/SLC_magnetization_partner_lab (1).ipynb>) — guided SLC partner lab for the Ising-chain benchmark.
- [`code/zne+pna.ipynb`](<Quatro/code/zne+pna.ipynb>) — ZNE + TREX and PNA experiments.
- [`code/Leo_PNA_v2.ipynb`](Quatro/code/Leo_PNA_v2.ipynb), [`code/parallel_pna_mejorado.ipynb`](Quatro/code/parallel_pna_mejorado.ipynb) — PNA experiments.
- [`code/free_fermion_noise_absorption_Z6Z7 (1).ipynb`](<Quatro/code/free_fermion_noise_absorption_Z6Z7 (1).ipynb>) — free-fermion noise absorption for the \(Z_6 Z_7\) observable.
- [`code/slc_benchmark_plots.py`](Quatro/code/slc_benchmark_plots.py) — plots SLC error versus QPU time and modeled bias versus sampling overhead from an already-run notebook state.

Other notebooks in [`code/`](Quatro/code/) contain supporting experiments, alternate implementations, and exploratory work.

## Running the notebooks

Open the relevant notebook in Jupyter or VS Code and follow its setup cells. Some workflows use Qiskit mitigation add-ons and IBM Quantum Runtime; executing hardware cells requires a configured IBM Quantum account and backend access, and consumes QPU time. Develop and validate on a simulator where possible, and use the mirror circuit to check a mitigation pipeline before submitting hardware results. Notebook cells may contain installation or credential setup instructions specific to the experiment.