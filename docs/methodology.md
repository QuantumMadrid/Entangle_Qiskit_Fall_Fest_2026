# Methodology

This document describes how the final notebook, [`LiH_LiF_campo_electrico_VQE.ipynb`](../LiH_LiF_campo_electrico_VQE.ipynb), works. It is written from the notebook's code and markdown. Function names are given so each step can be traced back to its source. The notebook itself is in Spanish; Spanish terms are shown in *italics* where they appear in figures or tables.

For results, see [`results.md`](results.md). For limitations, see [`limitations.md`](limitations.md).

---

## 1. Hamiltonian in a uniform electric field

A uniform static field F along the bond axis (z) adds the energy of every charge in the field. In the dipole approximation, which is exact for a uniform field:

$$
H(F) = H_0 + F\sum_i z_i - F\sum_A Z_A z_A = H_0 - F\,\hat\mu_z
$$

In second quantization only the one-electron integrals change:

$$
h_{pq}(F) = h_{pq} + F\,d_{pq}, \qquad d_{pq} = \langle \phi_p | z | \phi_q \rangle
$$

Implementation details (`finite_field_rhf`, `active_point`):

1. **Finite-field method.** The field term goes into the core Hamiltonian *before* the Hartree–Fock step (`mf.get_hcore` is overridden), so the orbitals relax in the field. If SCF does not converge at strong fields, the code retries with level shift and damping.
2. **Nuclear term.** −F Σ Z_A z_A is a constant for each geometry, but it **changes with R** (−FR for LiH and −9FR for LiF). This changes the slope of the curve. Qiskit does not include constants in the qubit operator, so the term is added explicitly.
3. **Common origin.** Electrons and nuclei use the same origin. For a neutral molecule the energy must not depend on that origin, and this is checked (see §8).

**Geometry and sign convention.** Li is at the origin and H or F is at z = +R. For Li⁺X⁻ the dipole μ_z is negative.

| Direction | Sign of F | Effect on Li⁺X⁻ | Name in the notebook |
|---|---|---|---|
| From X towards Li | F < 0 | Lowers the ionic energy by \|F\|R and pulls the ions apart. A barrier appears and shrinks as the field grows | *hacia el Li* ("towards Li") |
| From Li towards X | F > 0 | Raises the ionic energy and pushes the electron back to Li. The well becomes shallower | *opuesto* ("opposite") |

Unit conversion: 1 atomic unit of field = 51.422 V/Å. The notebook uses 0.44 V/Å (≈ 0.009 a.u.) as the estimated field in the compact double layer.

---

## 2. Basis set

The final study uses **6-31G** for both molecules. The cell *¿Por qué 6-31G?* ("Why 6-31G?") compares dipoles at the experimental bond length:

| Molecule | Basis | Basis functions | Dipole, HF (D) | Dipole, exact 2-qubit (D) | Experiment (D) |
|---|---|---|---|---|---|
| LiH | STO-3G | 6 | 4.86 | 4.67 | 5.88 |
| LiH | 6-31G | 11 | 5.93 | 5.55 | 5.88 |
| LiF | STO-3G | 10 | 3.60 | 3.64 | 6.28 |
| LiF | 6-31G | 18 | 6.52 | 6.52 | 6.28 |

The field couples to the dipole. In STO-3G, LiF comes out far too covalent, which would bias the comparison. The qubit count depends only on the active space, so the larger basis costs no extra qubits.

---

## 3. Active spaces and orbitals

With the field along the bond, cylindrical symmetry is preserved, so only σ orbitals enter. `sigma_active` selects them by excluding orbitals with weight on px, py or d functions.

| Molecule | 2 qubits (main results and hardware) | 6 qubits (cross-check) |
|---|---|---|
| LiH | 2 electrons in 2 orbitals: σ bonding + σ* | 2 electrons in 4 σ orbitals (adds Li 2pσ and another σ*) |
| LiF | 2 electrons in 2 orbitals: F 2pσ + Li 2s | 4 electrons in 4 orbitals (adds F 2s and Li 2pσ) |

For both molecules, the 2-qubit model is the same two-state model: ionic Li⁺X⁻ and covalent Li·X·. This keeps the comparison like-for-like.

**CASSCF orbitals** (`casscf_orbitals`). The orbitals are re-optimized at every bond length and field, starting both from fresh σ orbitals and from the previous point's orbitals; the lower energy wins. Hartree–Fock orbitals are biased toward the ionic configuration, which places the covalent state too high and can produce an artificial kink at the ionic–covalent crossing.

**Exact reference.** At every point the notebook runs CASCI (exact diagonalization) on the same CASSCF orbitals, in the same field. This is the best result any VQE can reach with that number of qubits. Matching it is the test of whether the VQE works. Experimental values are reported only as context.

---

## 4. Qubit mapping

The active-space integrals (`ElectronicEnergy.from_raw_integrals`) are mapped with Qiskit Nature's `ParityMapper` using the two-qubit reduction (`num_particles` given). Two spatial orbitals (4 spin orbitals) become **2 qubits**, and four spatial orbitals become **6 qubits**. The electronic dipole operator Σ d_pq a†_p a_q is mapped the same way (`one_body_op`), so the VQE state gives both the energy and the dipole.

| Space | Qubits | Pauli terms (H) | Qubit-wise commuting groups |
|---|---|---|---|
| LiH 2q | 2 | 9 | 4 |
| LiF 2q | 2 | 9 | 4 |
| LiH 6q | 6 | 319 | 70 |
| LiF 6q | 6 | 325 | 70 |

---

## 5. VQE

### Simulations: UCCSD

- **Ansatz.** Hartree–Fock reference followed by one layer of UCCSD (`make_uccsd`, `UCC_REPS = 1`). The 2-qubit model has 3 parameters; the 6-qubit model has 15 for LiH and 26 for LiF.
- **Fast exact emulator.** `FastUCCSD` builds the UCCSD state directly as ψ = Π_k exp(−iθ_k O_k)|HF⟩ using sparse matrix exponentials. Gradients come from an adjoint (reverse-mode) sweep. This is mathematically the same as Qiskit's circuit, and the check cell confirms an overlap of 1.0000000000 with `Statevector` of the Qiskit UCCSD circuit (6 qubits).
- **Optimizer.** `scipy.optimize.minimize` with L-BFGS-B (`ftol = 1e-15`, `gtol = 1e-9`, up to 2000 iterations). It starts from a small random point *and* from the previous geometry's optimum (warm start), and keeps the better result (`fast_vqe`).

### Hardware: hardware-efficient ansatz

- `make_hea` builds Hartree–Fock followed by `real_amplitudes` with one layer of RY rotations and a linear CX chain (`HEA_REPS = 1`). The notebook reports that, with 2 qubits, this is as exact as UCCSD but uses fewer two-qubit gates.
- `hea_vqe` optimizes on the statevector from zeros, from the previous point, and from three random seeds.

### Appendix A: ansatz comparison

Appendix A compares eight ansätze at the zero-field equilibrium geometry for both molecules and both active spaces: `uccsd`, `uccsd2`, `uccd`, `puccd`, `hea1`–`hea3` and `kandala3` (Rz–Rx–Rz rotations). For each it reports the parameter count, the CZ count after compilation, the ideal error and the unmitigated noisy error. It also flags hardware-efficient ansätze that drift into the wrong electron-number sector, labelled *sector equivocado* ("wrong sector"). No such case appears in the saved results.

---

## 6. Curve analysis

**Bond-length grid** (full run): LiH 1.1–8.0 Å (27 points); LiF 1.3–8.0 Å (25 points). Spacing is 0.1 Å up to 2.4 Å, 0.3 Å up to about 3.8 Å, and 0.5 Å beyond.

| Quantity | Definition (function) |
|---|---|
| R_e, ω_e | Polynomial fit (degree ≤ 4) to points within ±0.3 Å of the grid minimum. ω_e comes from the curvature and the reduced mass (`curve_constants`) |
| Zero-point energy | ω_e / 2, from the 2-qubit VQE curve |
| D_e | E(R_max = 8 Å) − E(minimum). It is negative when the separated fragments lie lower, i.e. the molecule is only metastable (`De_eV`) |
| Ionic character | q = −μ_z / R: about 1 for Li⁺X⁻ and about 0 for neutral atoms |
| Ionic–covalent crossing | R at which q drops below 0.5 (`crossing`) |
| Well features | Cubic-spline minimum and the first barrier after it (`well_features`) |

The polynomial fit (`curve_constants`) and the spline (`well_features`) locate the minimum slightly differently. For example, the zero-field LiF R_min is 1.564 Å from the fit and 1.588 Å from the spline. Each table uses one method consistently.

---

## 7. Field study

### 7.1 Curves in a field

Each curve is recomputed with fields of 0.44, 1.0, 1.5 and 2.0 V/Å in both directions, using the same fields for both molecules. VQE runs at every point with 2 qubits; in the full run, exact energies are also computed with 6 qubits. The orientation of a molecule in a real SEI is unknown, so both directions matter.

### 7.2 Critical fields (`critical_field`)

The **bond-breaking energy** depends on the field direction:
- **Towards Li:** the height of the barrier the ions must cross before the field pulls them apart.
- **Opposite:** D_e, the depth of the well below the separated neutral atoms.

The algorithm runs on exact active-space energies, which are cheaper than VQE:
1. Scan the field from 0 to 3.2 V/Å (towards Li) or 0 to 2.4 V/Å (opposite) in steps of 0.4 V/Å. If the energy has not crossed zero, extend the scan up to 4.8 V/Å.
2. Find the first sign change, refine by bisection to within 0.04 V/Å, then interpolate linearly.

A third threshold uses the same towards-Li scan. It records the field at which the remaining barrier drops below the zero-point vibrational energy (`field_at`).

### 7.3 Stability metrics (section 3.4, `verdict`)

The notebook fixes six metrics **before the results are inspected**. For every metric, a larger value means a more stable bond.

| Metric | What it measures |
|---|---|
| Critical field towards Li | Field at which the barrier holding the ions together disappears |
| Critical field, opposite | Field at which D_e = 0 |
| Critical field, most dangerous direction | The smaller of the two: the limit for a molecule of unknown orientation |
| Barrier = zero-point energy (towards Li) | Field at which the barrier drops below the zero-point vibrational energy |
| Bond-breaking energy at 0.44 V/Å, worst direction | Bond strength at the estimated interfacial field |
| Share of D_e(0) left at 1 V/Å, worst direction | The same, relative to the zero-field bond |

The `más_estable` ("more stable") column is computed from the numbers, not from the hypothesis. The verdict is evaluated separately for the 2-qubit and 6-qubit models.

---

## 8. Built-in consistency checks (cell 8)

The notebook checks both molecules before any production run. The saved log reports:

| Check | What it verifies | LiH (1.6 Å) | LiF (1.564 Å) |
|---|---|---|---|
| Origin invariance | Shift the molecule by 1.3 Å with the field on; the energy must not change | ΔE ≤ 1.1 × 10⁻¹⁰ Ha | ΔE ≤ 1.2 × 10⁻¹² Ha |
| Sign (Hellmann–Feynman) | Numerical dE/dF must equal −μ_HF | +2.33629 = +2.33629 a.u. | +2.56393 = +2.56393 a.u. |
| Integrals → qubits | Lowest eigenvalue of the 2-qubit operator plus constants must equal the exact energy | −8.04367267 Ha (both) | −106.97318145 Ha (both) |
| `FastUCCSD` vs Qiskit | Overlap with the Qiskit UCCSD circuit's statevector (6 qubits) | 1.0000000000 | 1.0000000000 |
| VQE vs exact | Single-point VQE error | ≈ 0 (2q, 6q) | 0 (2q), 0.041 mHa (6q) |

---

## 9. Hardware pathway

### 9.1 Resource estimate (section 2.1)

Each circuit is transpiled for `FakeFez`, a local snapshot of an IBM Heron-family device's coupling map and calibration, with `optimization_level = 3`. The resource table reports CZ count, depth and two quantities:
- **Estimated fidelity** (1 − ε_CZ)^N_CZ, where ε_CZ is the median CZ error of the backend (3.90 × 10⁻³ in the saved run). The notebook notes this is optimistic because it ignores single-qubit gates, idle errors and readout.
- **Shots needed for chemical accuracy**: (σ / 1.6 mHa)², where σ is summed over qubit-wise commuting groups assuming optimal shot allocation (`sigma_sum`).

### 9.2 Simulated noise study (section 2.2)

The 2-qubit circuits are evaluated at six bond lengths per molecule (LiH: 1.3, 1.6, 2.0, 2.6, 3.5, 5.0 Å; LiF: 1.4, 1.6, 1.9, 2.4, 3.2, 5.0 Å), at these levels:

| Level | Content |
|---|---|
| Exact | CASCI in the active space |
| Ideal | The VQE circuit on a statevector |
| Shot noise only | `BackendEstimatorV2` on a noiseless simulator, precision 0.004 per observable |
| Noisy chip | `AerSimulator.from_backend(FakeFez)`: gate errors, decoherence and readout errors |
| Noisy chip + ZNE | Zero-noise extrapolation: every CZ repeated ×1, ×3 and ×5 (CZ·CZ = I), with a quadratic fit to the zero-noise limit (`fold_cz`, `zne`) |

At each point, both the energy and the dipole are measured.

### 9.3 Real QPU (section 2.3; runs only with `TRUE_Hardware = True`)

The same circuits are sent as two sequential `EstimatorV2` jobs to `ibm_fez`, or to the least busy device the account can access:
- **Raw:** `resilience_level = 0`, precision 0.01.
- **Mitigated:** TREX readout mitigation, ZNE (noise factors 1, 3, 5; exponential and linear extrapolators), XpXm dynamical decoupling and gate twirling, precision 0.02.

Saved job IDs can be placed in `HW_JOB_IDS` so results are retrieved without resubmitting. Credentials are read from an account saved locally; the notebook explicitly says never to put a token in the notebook.

---

## 10. Classical tools and software

| Role | Library |
|---|---|
| Integrals, Hartree–Fock, CASSCF/CASCI | PySCF 2.15.1 |
| Fermionic operators, mapping, UCC ansätze | Qiskit Nature 0.8.0 |
| Circuits, transpilation, primitives | Qiskit 2.6.2 |
| Noisy simulation | Qiskit Aer 0.18.4 with `FakeFez` from Qiskit IBM Runtime 0.52.1 |
| Optimization, splines, sparse exponentials | SciPy |
| Data handling and plots | NumPy, pandas, Matplotlib |

`qiskit-algorithms` 0.4.0 is pinned in `requirements.txt` and used by the exploratory notebook (`VQE`, `NumPyMinimumEigensolver`, `SLSQP`). The final notebook does not import it.
