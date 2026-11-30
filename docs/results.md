# Results

This document gives an English guide to everything in [`results/final/`](../results/final). It translates the file names, lists every table, and explains how to read each one. The values are copied from the CSV files and the printed log without changes; some are rounded for readability. The original files are in Spanish and have not been modified.

> **Provenance.** These outputs come from the team's full run of the final notebook (total 230.0 min, no QPU). Evidence in the files shows they were produced by a slightly earlier revision of the notebook than the one committed; see [`limitations.md`](limitations.md#1-provenance-and-reproducibility). All values are classical simulations of quantum algorithms. **No real-QPU measurements are included.**

Units: Ha = hartree; mHa = millihartree; chemical accuracy = 1.6 mHa; D = debye; 1 a.u. of field = 51.42 V/Å.

---

## File index

The number at the start of each file name is the notebook cell that produced it.

### Figures ([`results/final/figuras/`](../results/final/figuras))

| File | Section | English title |
|---|---|---|
| [`13_1_Curvas_de_energia_de_LiH_y_LiF.png`](../results/final/figuras/13_1_Curvas_de_energia_de_LiH_y_LiF.png) | 1 | Energy curves of LiH and LiF (no field) |
| [`18_2_2_Escalera_de_ruido_sobre_las_dos_curvas_simulada_siempre_.png`](../results/final/figuras/18_2_2_Escalera_de_ruido_sobre_las_dos_curvas_simulada_siempre_.png) | 2.2 | Noise ladder on both curves (simulated) |
| [`23_3_LiH_y_LiF_bajo_un_campo_electrico_uniforme.png`](../results/final/figuras/23_3_LiH_y_LiF_bajo_un_campo_electrico_uniforme.png) | 3.1 | LiH and LiF under a uniform electric field |
| [`28_3_3_Con_que_campo_se_rompe_cada_enlace.png`](../results/final/figuras/28_3_3_Con_que_campo_se_rompe_cada_enlace.png) | 3.3 | At what field does each bond break? |
| [`37_Apendice_A_Que_ansatz.png`](../results/final/figuras/37_Apendice_A_Que_ansatz.png) | App. A | Which ansatz? |
| [`../results/HeH/A1_HeH+_curva_energia.png`](../results/HeH/A1_HeH+_curva_energia.png) | Exploratory notebook, A.1 | HeH⁺ energy curve (STO-3G) |

### Tables ([`results/final/tablas/`](../results/final/tablas))

| File | Section | English title |
|---|---|---|
| `10_Por_que_6_31G.csv` | 0 | Why 6-31G? |
| `13_1_Curvas_de_energia_de_LiH_y_LiF.csv` | 1 | Spectroscopic constants from the field-free curves |
| `16_2_Las_dos_curvas_en_hardware_real_de_IBM.csv` | 2.1 | Hardware resources |
| `18_2_2_Escalera_de_ruido_sobre_las_dos_curvas_simulada_siempre_.csv` | 2.2 | Noise-ladder summary |
| `23_3_LiH_y_LiF_bajo_un_campo_electrico_uniforme.csv` | 3.1 | Curve features in a field |
| `26_3_2_Comprobacion_con_6_qubits.csv` | 3.2 | 6-qubit cross-check |
| `28_3_3_Con_que_campo_se_rompe_cada_enlace.csv` | 3.3 | Critical fields |
| `31_3_4_Cual_es_mas_estable_frente_al_campo.csv` | 3.4 | Stability verdict |
| `31_3_4_Cual_es_mas_estable_frente_al_campo_2.csv` | 3.4 | Context: why the verdict comes out this way |
| `34_4_Que_se_puede_salvar_para_el_caso_de_uso_entregable_de_apli.csv` | 4 | Summary numbers for the application deliverable |
| `37_Apendice_A_Que_ansatz.csv` | App. A | Ansatz comparison |

[`salida_texto.txt`](../results/final/salida_texto.txt) is the printed output of the run: consistency checks, timings, critical fields and the verdict.

### Common Spanish terms

| Spanish | English |
|---|---|
| *molécula, base, espacio, modelo* | molecule, basis, active space, model |
| *sin campo / hacia el Li / opuesto* | no field / field towards Li / opposite field |
| *exacto, ideal (statevector), solo ruido de disparo, chip ruidoso* | exact, ideal (statevector), shot noise only, noisy chip |
| *campo crítico, rotura, barrera, punto cero* | critical field, bond breaking, barrier, zero-point energy |
| *dipolo, carácter iónico, cruce* | dipole, ionic character, ionic–covalent crossing |
| *más estable, cociente* | more stable, ratio |
| *precisión química* | chemical accuracy |

---

## 0 · Basis-set justification (`10_Por_que_6_31G.csv`)

| Molecule | Basis | Basis functions | Dipole HF (D) | Dipole exact 2q (D) | Experiment (D) |
|---|---|---|---|---|---|
| LiH | STO-3G | 6 | 4.86 | 4.67 | 5.88 |
| LiH | 6-31G | 11 | 5.93 | 5.55 | 5.88 |
| LiF | STO-3G | 10 | 3.60 | 3.64 | 6.28 |
| LiF | 6-31G | 18 | 6.52 | 6.52 | 6.28 |

**Reading.** STO-3G gives LiF about 58 % of its measured dipole; 6-31G brings it within 4 %.

---

## 1 · Field-free curves (`13_1_...csv`)

| Molecule | Model | R_e (Å) | ω_e (cm⁻¹) | D_e to 8 Å (eV) | \|μ(R_e)\| (D) | q(R_e) | Crossing (Å) | max \|VQE − exact\| (mHa) |
|---|---|---|---|---|---|---|---|---|
| LiH | VQE 2q | 1.673 | 1273.7 | 1.824 | 5.647 | 0.703 | 2.512 | 0.000 |
| LiH | VQE 6q | 1.676 | 1277.0 | 1.863 | 5.661 | 0.703 | 2.524 | 0.000 |
| LiH | Experiment (NIST) | 1.595 | 1405.5 | 2.515 | 5.880 | — | — | — |
| LiF | VQE 2q | 1.564 | 1008.3 | 3.885 | 6.483 | 0.863 | 3.122 | 0.248 |
| LiF | VQE 6q | 1.582 | 968.4 | 4.042 | 6.584 | 0.866 | 3.393 | 3.395 |
| LiF | Experiment (NIST) | 1.564 | 910.6 | — | 6.284 | — | — | — |

The log reports that Hartree–Fock converged at all 27 LiH and 25 LiF geometries.

**Reading.**
- The 2-qubit VQE stays within chemical accuracy of the exact result along both curves.
- The 6-qubit, one-layer UCCSD exceeds chemical accuracy near the LiF crossing (max 3.4 mHa).
- The LiF crossing comes out at about 3.1–3.4 Å, much shorter than the ≈ 7.4 Å reference. The notebook attributes this to the lack of diffuse functions.

---

## 2.1 · Hardware resources (`16_2_...csv`)

| Molecule | Space | Qubits | Pauli terms | Measurement groups | Parameters | CZ | Depth | Est. fidelity | Shots for chem. acc. |
|---|---|---|---|---|---|---|---|---|---|
| LiH | 2q | 2 | 9 | 4 | 3 | 2 | 11 | 0.9922 | 27,243 |
| LiH | 6q | 6 | 319 | 70 | 15 | 643 | 1706 | 0.0809 | 3,732,228 |
| LiF | 2q | 2 | 9 | 4 | 3 | 2 | 11 | 0.9922 | 2 † |
| LiF | 6q | 6 | 325 | 70 | 26 | 1342 | 3553 | 0.0053 | 3,943,785 |

Median CZ error of `FakeFez` in this run: 3.90 × 10⁻³. The estimated fidelity, (1 − ε_CZ)^N_CZ, is optimistic because it counts only two-qubit gates.

† The value of 2 shots for LiF 2q is far out of line with the other rows. It is reported as stored and has not been explained; see [`limitations.md`](limitations.md#3-anomalies-and-inconsistencies-noted-during-the-review).

**Reading.** The 2-qubit models fit comfortably on current hardware. The 6-qubit UCCSD circuits, with hundreds to over a thousand CZ gates, do not.

---

## 2.2 · Noise ladder (`18_2_2_...csv`)

Six bond lengths per molecule; 2-qubit circuits with 2 CZ each.

| Molecule | Level | Mean \|error\| (mHa) | Max \|error\| (mHa) | Apparent D_e (eV) | R of minimum (Å) | Dipole near R_e (D) |
|---|---|---|---|---|---|---|
| LiH | Exact | 0.000 | 0.000 | 1.796 | 1.6 | −5.554 |
| LiH | Ideal (statevector) | 0.000 | 0.000 | 1.796 | 1.6 | −5.554 |
| LiH | Shot noise only | 0.268 | 0.493 | 1.800 | 1.6 | −5.568 |
| LiH | Noisy chip (FakeFez) | 6.608 | 10.197 | 1.714 | 1.6 | −5.534 |
| LiH | Noisy chip + ZNE | 4.987 | 7.637 | 1.752 | 1.6 | −5.545 |
| LiF | Exact | 0.000 | 0.000 | 3.884 | 1.6 | −6.607 |
| LiF | Ideal (statevector) | 0.030 | 0.179 | 3.889 | 1.6 | −6.607 |
| LiF | Shot noise only | 0.384 | 0.724 | 3.874 | 1.6 | −6.605 |
| LiF | Noisy chip (FakeFez) | 14.676 | 26.758 | 3.436 | 1.6 | −6.588 |
| LiF | Noisy chip + ZNE | 10.582 | 18.752 | 3.616 | 1.6 | −6.593 |

The "apparent D_e" here is the energy difference between the last sampled point (5.0 Å) and the lowest sampled point, so it is not the same quantity as D_e in section 1.

**Reading.**
- Shot noise alone stays below chemical accuracy.
- Simulated device noise adds a bias above chemical accuracy. ZNE removes about 25 % (LiH) and 28 % (LiF) of the mean error but does not reach chemical accuracy.
- The position of the minimum on the grid and the near-equilibrium dipole are almost unaffected.
- The apparent LiF well depth is underestimated by about 0.45 eV on the noisy chip, and by about 0.27 eV after ZNE.

---

## 3.1 · Curves in a field (`23_3_...csv`, 2-qubit VQE)

| Molecule | Direction | Field (V/Å) | R_min (Å) | Well depth to first barrier (eV) | D_e (eV) | Breaking energy (eV) | Dipole at R_min (D) | max VQE err (mHa) |
|---|---|---|---|---|---|---|---|---|
| LiH | none | 0.00 | 1.673 | 1.824 | 1.824 | 1.824 | 5.646 | 0.000 |
| LiH | towards Li | 0.44 | 1.703 | 2.225 | 2.225 | 2.225 | 6.221 | 0.000 |
| LiH | towards Li | 1.00 | 1.763 | 1.918 | 0.476 | 1.918 | 6.871 | 0.000 |
| LiH | towards Li | 1.50 | 1.845 | 0.806 | −2.776 | 0.806 | 7.504 | 0.000 |
| LiH | towards Li | 2.00 | 1.989 | 0.187 | −5.955 | 0.187 | 8.336 | 0.000 |
| LiH | opposite | 0.44 | 1.661 | 1.199 | 1.199 | 1.199 | 4.755 | 0.000 |
| LiH | opposite | 1.00 | 1.767 | 0.338 | 0.338 | 0.338 | 0.409 | 0.021 |
| LiH | opposite | 1.50 | 2.308 | 0.188 | −0.143 | −0.143 | −6.458 | 0.081 |
| LiH | opposite | 2.00 | 2.399 | 0.229 | −4.753 | −4.753 | −7.620 | 0.156 |
| LiF | none | 0.00 | 1.588 | 3.885 | 3.885 | 3.885 | 6.575 | 0.248 |
| LiF | towards Li | 0.44 | 1.608 | 4.688 | 4.447 | 4.688 | 6.771 | 0.000 |
| LiF | towards Li | 1.00 | 1.665 | 2.716 | 0.756 | 2.716 | 7.153 | 0.000 |
| LiF | towards Li | 1.50 | 1.662 | 1.613 | −2.523 | 1.613 | 7.288 | 0.000 |
| LiF | towards Li | 2.00 | 1.719 | 0.865 | −5.718 | 0.865 | 7.571 | 0.000 |
| LiF | opposite | 0.44 | 1.552 | 3.176 | 3.175 | 3.175 | 6.275 | 0.442 |
| LiF | opposite | 1.00 | 1.545 | 1.937 | 1.936 | 1.936 | 6.106 | 0.412 |
| LiF | opposite | 1.50 | 1.527 | 0.869 | 0.727 | 0.727 | 5.864 | 1.011 |
| LiF | opposite | 2.00 | 1.535 | 0.333 | −0.521 | −0.521 | 5.674 | 0.933 |

**Reading.**
- **Weak fields towards Li strengthen the bond.** At 0.44 V/Å the breaking energy rises above the zero-field value for both molecules: LiH from 1.82 to 2.23 eV, LiF from 3.89 to 4.69 eV. The field stabilizes the ionic form more than the neutral atoms.
- **The opposite field is the more damaging direction for both molecules.**
- The VQE stays within chemical accuracy of the exact result at every field (max 1.0 mHa).

![LiH and LiF under a uniform field](../results/final/figuras/23_3_LiH_y_LiF_bajo_un_campo_electrico_uniforme.png)

---

## 3.2 · 6-qubit cross-check (`26_3_2_...csv`)

| Molecule | Direction | Field (V/Å) | Model | R_min (Å) | Breaking energy (eV) | D_e (eV) | max VQE err (mHa) | Points above chem. acc. |
|---|---|---|---|---|---|---|---|---|
| LiH | none | 0.0 | 2q | 1.673 | 1.824 | 1.824 | 0.000 | 0 |
| LiH | none | 0.0 | 6q | 1.676 | 1.863 | 1.863 | 0.000 | 0 |
| LiH | towards Li | 1.0 | 2q | 1.763 | 1.918 | 0.476 | 0.000 | 0 |
| LiH | towards Li | 1.0 | 6q | 1.766 | 1.928 | 0.519 | 0.000 | 0 |
| LiH | opposite | 1.0 | 2q | 1.767 | 0.338 | 0.338 | 0.021 | 0 |
| LiH | opposite | 1.0 | 6q | 1.748 | 0.371 | 0.371 | 0.017 | 0 |
| LiF | none | 0.0 | 2q | 1.588 | 3.885 | 3.885 | 0.248 | 0 |
| LiF | none | 0.0 | 6q | 1.584 | 4.042 | 4.042 | 3.395 | 1 |
| LiF | towards Li | 1.0 | 2q | 1.665 | 2.716 | 0.756 | 0.000 | 0 |
| LiF | towards Li | 1.0 | 6q | 1.638 | 2.722 | 0.768 | 0.078 | 0 |
| LiF | opposite | 1.0 | 2q | 1.545 | 1.936 | 1.936 | 0.412 | 0 |
| LiF | opposite | 1.0 | 6q | 1.545 | 2.265 | 2.265 | 1.613 | 1 |

**Reading.**
- Going from 2 to 6 qubits moves R_min by at most 0.027 Å and the breaking energy by at most 0.33 eV (LiF, opposite field).
- At every field, LiF's breaking energy exceeds LiH's by at least 0.79 eV in both models, so the 2-to-6-qubit change does not reverse the ordering.

---

## 3.3 · Critical fields (`28_3_3_...csv`)

| Molecule | Space | Critical, towards Li (V/Å) | Critical, opposite (V/Å) | Barrier = zero-point energy (V/Å) |
|---|---|---|---|---|
| LiH | 2q | 2.35 | 1.48 | 2.23 |
| LiH | 6q | 2.40 | 1.45 | 2.25 |
| LiF | 2q | 3.12 | 1.79 | 2.96 |
| LiF | 6q | 3.10 | 1.85 | 2.96 |

---

## 3.4 · Stability verdict (`31_3_4_...csv`)

| Space | Metric | LiH | LiF | More stable | LiF / LiH |
|---|---|---|---|---|---|
| 2q | Critical field towards Li (V/Å) | 2.350 | 3.125 | LiF | 1.330 |
| 2q | Critical field, opposite (V/Å) | 1.484 | 1.791 | LiF | 1.206 |
| 2q | Critical field, most dangerous direction (V/Å) | 1.484 | 1.791 | LiF | 1.206 |
| 2q | Barrier = zero-point energy, towards Li (V/Å) | 2.231 | 2.958 | LiF | 1.326 |
| 2q | Breaking energy at 0.44 V/Å, worst direction (eV) | 1.199 | 3.175 | LiF | 2.647 |
| 2q | Share of D_e(0) left at 1 V/Å, worst direction (%) | 18.5 | 49.8 | LiF | 2.690 |
| 6q | Critical field towards Li (V/Å) | 2.400 | 3.100 | LiF | 1.292 |
| 6q | Critical field, opposite (V/Å) | 1.453 | 1.850 | LiF | 1.273 |
| 6q | Critical field, most dangerous direction (V/Å) | 1.453 | 1.850 | LiF | 1.273 |
| 6q | Barrier = zero-point energy, towards Li (V/Å) | 2.247 | 2.957 | LiF | 1.316 |
| 6q | Breaking energy at 0.44 V/Å, worst direction (eV) | 1.240 | 3.304 | LiF | 2.664 |
| 6q | Share of D_e(0) left at 1 V/Å, worst direction (%) | 19.9 | 56.1 | LiF | 2.819 |

Printed verdict: *"2q: LiF is more stable in 6 of 6 metrics, LiH in 0. 6q: LiF is more stable in 6 of 6 metrics, LiH in 0."*

### Context table (`31_3_4_..._2.csv`)

| Molecule | D_e, no field, 2q (eV) | Dipole at R_e, 2q (D) | q(R_e), 2q | Electron affinity of X (eV) | Cost of Li⁺X⁻ → Li + X at infinite separation (eV) |
|---|---|---|---|---|---|
| LiH | 1.824 | 5.647 | 0.703 | 0.754 | 4.638 |
| LiF | 3.885 | 6.483 | 0.863 | 3.401 | 1.991 |

**Reading (the notebook's interpretation).** The two dipoles are similar, so the field pushes on both molecules with a similar force. LiF's advantage comes from how much it costs to break each bond, which is tied to fluorine's much higher electron affinity.

---

## 4 · Summary for the application deliverable (`34_4_...csv`)

| Quantity | LiH | LiF |
|---|---|---|
| R_e, VQE 2q (Å) | 1.673 | 1.564 |
| ω_e, VQE 2q (cm⁻¹) | 1273.7 | 1008.3 |
| D_e, no field, 2q (eV) | 1.824 | 3.885 |
| Dipole at R_e, 2q (D) | 5.647 | 6.483 |
| CZ in the hardware circuit | 2 | 2 |
| Mean error, noisy chip (mHa) | 6.608 | 14.676 |
| Mean error, + ZNE (mHa) | 4.987 | 10.582 |
| Mean error, mitigated QPU (mHa) | *not available* | *not available* |
| Critical field towards Li, 2q (V/Å) | 2.350 | 3.125 |
| Critical field, opposite, 2q (V/Å) | 1.484 | 1.791 |
| Most dangerous critical field ÷ interfacial field (0.44 V/Å) | 3.37 | 4.07 |

The mitigated-QPU row is empty (`NaN`) in the saved file. The log shows that two QPU jobs were submitted, but their results were not merged into the saved tables.

---

## Appendix A · Ansatz comparison (`37_Apendice_A_Que_ansatz.csv`)

Errors are relative to the exact active-space energy at the zero-field equilibrium geometry. "Noisy" means the `FakeFez` noise model without mitigation.

| Molecule | Space | Ansatz | Params | CZ | Ideal err (mHa) | Noisy err (mHa) |
|---|---|---|---|---|---|---|
| LiH | 2q | uccsd | 3 | 2 | 0.000 | 7.948 |
| LiH | 2q | uccsd2 | 6 | 2 | 0.000 | 8.030 |
| LiH | 2q | uccd | 1 | 2 | 1.199 | 9.115 |
| LiH | 2q | puccd | 1 | 2 | 1.199 | 9.115 |
| LiH | 2q | hea1 | 4 | 1 | 0.000 | 6.322 |
| LiH | 2q | hea2 | 6 | 2 | 0.000 | 7.921 |
| LiH | 2q | hea3 | 8 | 3 | 0.000 | 8.770 |
| LiH | 2q | kandala3 | 24 | 3 | 0.000 | 9.692 |
| LiH | 6q | uccsd | 15 | 643 | 0.000 | 1488.5 |
| LiH | 6q | uccsd2 | 30 | 1045 | 0.000 | 1865.6 |
| LiH | 6q | uccd | 9 | 619 | 1.225 | 1465.1 |
| LiH | 6q | puccd | 3 | 206 | 7.577 | 769.0 |
| LiH | 6q | hea1 | 12 | 5 | 18.554 | 101.5 |
| LiH | 6q | hea2 | 18 | 10 | 1.808 | 117.7 |
| LiH | 6q | hea3 | 24 | 15 | 1.501 | 142.2 |
| LiH | 6q | kandala3 | 72 | 15 | 6.853 | 156.7 |
| LiF | 2q | uccsd | 3 | 2 | 0.000 | 6.685 |
| LiF | 2q | uccsd2 | 6 | 2 | 0.000 | 6.589 |
| LiF | 2q | uccd | 1 | 2 | 0.000 | 6.672 |
| LiF | 2q | puccd | 1 | 2 | 0.000 | 6.672 |
| LiF | 2q | hea1 | 4 | 1 | 0.000 | 4.929 |
| LiF | 2q | hea2 | 6 | 2 | 0.000 | 5.898 |
| LiF | 2q | hea3 | 8 | 3 | 0.000 | 9.241 |
| LiF | 2q | kandala3 | 24 | 3 | 0.000 | 8.335 |
| LiF | 6q | uccsd | 26 | 1342 | 0.043 | 4044.3 |
| LiF | 6q | uccsd2 | 52 | 2615 | 0.029 | 4341.9 |
| LiF | 6q | uccd | 18 | 1304 | 0.712 | 4016.3 |
| LiF | 6q | puccd | 4 | 317 | 18.773 | 2214.5 |
| LiF | 6q | hea1 | 12 | 5 | 26.353 | 238.3 |
| LiF | 6q | hea2 | 18 | 10 | 12.834 | 276.9 |
| LiF | 6q | hea3 | 24 | 15 | 7.872 | 328.6 |
| LiF | 6q | kandala3 | 72 | 15 | 5.615 | 348.9 |

**Reading.**
- **2 qubits.** Every ansatz except UCCD/pUCCD on LiH is exact in the ideal case. The one-layer hardware-efficient ansatz (`hea1`, 1 CZ) gives the lowest noisy error for both molecules. This supports the notebook's choice of it for hardware.
- **6 qubits.** This shows the expected trade-off. UCC ansätze are accurate but need hundreds to thousands of CZ gates, so their noisy errors are in the hartree range. Hardware-efficient ansätze are cheap, but in the ideal case only LiH `hea3` (1.50 mHa) reaches chemical accuracy.

![Ansatz comparison](../results/final/figuras/37_Apendice_A_Que_ansatz.png)
