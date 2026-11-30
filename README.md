# LiH vs LiF under Electric Fields: A VQE Study of Battery-Interface Bonds

**Team 13 · Qiskit Fall Fest Madrid 2026 · BasQ Track 1 (Quantum Chemistry)**

![Qiskit 2.6.2](https://img.shields.io/badge/Qiskit-2.6.2-6929C4)
![PySCF 2.15.1](https://img.shields.io/badge/PySCF-2.15.1-2E7D32)
![Python ≥ 3.11](https://img.shields.io/badge/Python-%E2%89%A5%203.11-3776AB)
![Hackathon project](https://img.shields.io/badge/status-hackathon%20project-lightgrey)

We ran the same Variational Quantum Eigensolver (VQE) workflow on two molecules found in lithium-metal battery anodes, lithium hydride (LiH) and lithium fluoride (LiF). The goal was to answer one question: **which of the two bonds holds up better under a strong electric field?** The workflow builds the field into the molecular Hamiltonian, checks every VQE energy against exact diagonalization, and estimates how the circuits would behave on IBM quantum hardware.

> **About this repository.** This project was built over a weekend at a hackathon (27–29 November 2026). The notebooks, results, figures and slides are kept exactly as the team submitted them. The README and the [`docs/`](docs) folder were added later to make the project easier to read. They describe the work and do not change it.

---

## At a glance

| | |
|---|---|
| **Question** | Under a uniform electric field along the bond, which is more stable: Li–H or Li–F? |
| **Method** | Finite-field Hamiltonian → CASSCF active space → parity mapping → VQE (UCCSD), compared with exact diagonalization (CASCI) at every point |
| **Model size** | 2 qubits for the main results (hardware-sized); 6 qubits as a cross-check |
| **Main observation** | In the saved full run, **LiF was more stable than LiH on all 6 pre-defined metrics**, with both the 2-qubit and the 6-qubit models |
| **Hardware study** | Simulated noise study on a local IBM Heron noise model (FakeFez), with and without zero-noise extrapolation; code for real IBM QPU runs is included |
| **Scope** | Isolated gas-phase molecules in small active spaces. This is a first molecular-level step, **not a simulation of a battery** |

---

## Hackathon context

- **Event:** Qiskit Fall Fest Madrid 2026, 27–29 November 2026, 42 Madrid – Fundación Telefónica. Organized by [Quantum Madrid](https://quantummadrid.github.io/) / Entangle as part of IBM's Qiskit Fall Fest programme.
- **Track:** BasQ Track 1 – Quantum Chemistry. The track's starting point was the official BasQ tutorial *Ground-State Energy of a Molecule with VQE* (B. Tirado).
- **Deliverables:** a self-contained notebook, a results folder, and a 12-slide presentation ([`presentation.pdf`](presentation.pdf), in Spanish).
- **Event rules:** [`BASES.md`](BASES.md) (terms) and [`PRIVACIDAD.md`](PRIVACIDAD.md) (privacy) are the organizers' documents and are kept unchanged.

---

## Motivation and problem statement

A lithium-metal anode is covered by a thin passivating film, the **solid–electrolyte interphase (SEI)**. Both LiH and nanocrystalline LiF have been identified in it (Nature Nanotechnology **16**, 549 (2021)). The SEI sits in the electrochemical double layer, where the potential drops by volts over nanometres. The resulting field in the compact layer is estimated at about **0.44 V/Å** (≈ 4.4 × 10⁹ V/m).

That leads to the question this project asks:

> Using one consistent quantum-chemistry model for both molecules, how much field does each bond withstand before it stops being bound, and which one is more robust?

**In plain terms.** A molecule's energy depends on the distance between its atoms. Plotting that energy against bond length gives a *potential energy curve*. A deep well in the curve means a strong bond. An electric field tilts this curve: pointing one way, it pulls the ions apart; pointing the other way, it pushes the electron back to lithium. We computed these curves on a (simulated) quantum computer for both molecules at increasing field strengths. Then we found the field at which each bond stops being held together.

---

## Approach

### Workflow

```mermaid
flowchart LR
    A["Molecule + field F<br/>(Li at z = 0, X at z = R)"] --> B["Finite-field Hartree–Fock<br/>PySCF, 6-31G<br/>h(F) = h + F·z"]
    B --> C["CASSCF σ orbitals<br/>re-optimized at every R and F"]
    C --> D["Exact reference<br/>CASCI in the same space"]
    C --> E["Active-space Hamiltonian<br/>+ dipole operator"]
    E --> F["Parity mapping<br/>with 2-qubit reduction"]
    F --> G["VQE · HF + UCCSD<br/>exact statevector, analytic gradients"]
    G --> H["Potential energy curves<br/>R_e, ω_e, D_e, dipole"]
    D --> H
    H --> I["Critical fields &<br/>6 stability metrics"]
    F --> J["Hardware-efficient circuit<br/>FakeFez noise · ZNE · IBM QPU"]
```

### Technical summary

| Component | Choice in the final notebook | Why |
|---|---|---|
| **Electric field** | Finite-field method: H(F) = H₀ − F·μ̂. The field enters the one-electron integrals *before* Hartree–Fock, and the R-dependent nuclear term −F·Σ Z_A z_A is added by hand | Orbitals relax in the field; the nuclear term changes the slope of the curve |
| **Basis set** | 6-31G | STO-3G gives LiF a dipole of 3.6 D against 6.28 D measured (much too covalent). 6-31G gives 6.52 D. The qubit count depends on the active space, not the basis |
| **Active space** | σ orbitals only (the field along the bond keeps cylindrical symmetry), with CASSCF orbitals | 2 qubits: the ionic Li⁺X⁻ / covalent Li·X· two-state model. 6 qubits: adds more σ orbitals as a check |
| **Qubit mapping** | `ParityMapper` with two-qubit reduction (Qiskit Nature) | 2 spatial orbitals → 2 qubits; 4 spatial orbitals → 6 qubits |
| **Ansatz** | Hartree–Fock + 1-layer UCCSD for the simulations; hardware-efficient RY + CX ansatz for circuits sent to hardware | UCCSD is exact in the 2-qubit space; the hardware-efficient ansatz needs fewer two-qubit gates |
| **Optimizer** | L-BFGS-B with adjoint (analytic) gradients on an exact statevector, warm-started along the curve | Fast and deterministic; checked against Qiskit's own circuit simulation (overlap = 1.0000000000) |
| **Reference** | CASCI (exact diagonalization) in the same active space, at every point | The best any VQE can do with those qubits, so it isolates the VQE error |
| **Noise study** | Shot noise → FakeFez noise model → ZNE with CZ folding (factors 1, 3, 5) | Measures how much error each layer of realism adds |

See [`docs/methodology.md`](docs/methodology.md) for the full methodology: equations, sign conventions, active-space definitions, the critical-field algorithm, the stability metrics and the built-in consistency checks.

---

## Results

All numbers below come from the saved full run in [`results/final/`](results/final). The total runtime recorded was 230 minutes, without a QPU. They are **classical simulations** of the quantum algorithms. See [Provenance of the results](#provenance-of-the-results) for an important caveat.

### 1 · Potential energy curves without a field

![Energy curves of LiH and LiF without a field](results/final/figuras/13_1_Curvas_de_energia_de_LiH_y_LiF.png)
<sub>*Top: energy curves (Hartree–Fock, exact and VQE, 2 and 6 qubits). Bottom: VQE error vs exact diagonalization, and ionic character q = −μ/R. Figure labels are in Spanish, as generated during the hackathon.*</sub>

| Molecule | Model | R_e (Å) | ω_e (cm⁻¹) | D_e to 8 Å (eV) | \|μ(R_e)\| (D) | max \|VQE − exact\| (mHa) |
|---|---|---|---|---|---|---|
| LiH | VQE, 2 qubits | 1.673 | 1274 | 1.82 | 5.65 | 0.000 |
| LiH | VQE, 6 qubits | 1.676 | 1277 | 1.86 | 5.66 | 0.000 |
| LiH | Experiment (NIST) | 1.595 | 1406 | 2.52 | 5.88 | — |
| LiF | VQE, 2 qubits | 1.564 | 1008 | 3.89 | 6.48 | 0.248 |
| LiF | VQE, 6 qubits | 1.582 | 968 | 4.04 | 6.58 | 3.395 |
| LiF | Experiment (NIST) | 1.564 | 911 | — | 6.28 | — |

- The 2-qubit VQE matches exact diagonalization within chemical accuracy (1.6 mHa) along both full curves.
- The 6-qubit, one-layer UCCSD misses chemical accuracy at one LiF point near the ionic–covalent crossing, where the electronic state changes character fastest.
- Differences from experiment come mainly from the small basis and active space. The VQE is judged against the exact answer *in the same model*, and the experimental values only give context.

### 2 · Critical fields: when does each bond stop being bound?

![Energy needed to break each bond vs field strength](results/final/figuras/28_3_3_Con_que_campo_se_rompe_cada_enlace.png)
<sub>*Energy needed to break the bond vs field strength. Left: field towards Li (the remaining barrier). Right: opposite field (well depth D_e). Shaded band: estimated interfacial fields (≤ 0.44 V/Å).*</sub>

| Molecule | Field towards Li (2q / 6q) | Opposite field (2q / 6q) | Most dangerous direction ÷ interfacial field (2q) |
|---|---|---|---|
| LiH | 2.35 / 2.40 V/Å | 1.48 / 1.45 V/Å | 3.4× |
| LiF | 3.12 / 3.10 V/Å | 1.79 / 1.85 V/Å | 4.1× |

- **Field towards Li** separates Li⁺ and X⁻; the critical field is where the barrier holding the ions together disappears.
- **Opposite field** pushes the electron back to Li; the critical field is where the separated atoms become lower in energy than the molecule (D_e = 0).
- Going from 2 to 6 qubits changes each critical field by at most 0.06 V/Å. That is much less than the gap between LiH and LiF (0.31 V/Å in the opposite direction, 0.70–0.77 V/Å towards Li).

### 3 · Stability comparison (metrics fixed before looking at the results)

| Metric (2-qubit model) | LiH | LiF | LiF / LiH |
|---|---|---|---|
| Critical field towards Li (V/Å) | 2.350 | 3.125 | 1.33 |
| Critical field, opposite (V/Å) | 1.48 | 1.79 | 1.21 |
| Critical field, most dangerous direction (V/Å) | 1.48 | 1.79 | 1.21 |
| Field at which the barrier drops below the zero-point energy (V/Å) | 2.23 | 2.96 | 1.33 |
| Bond-breaking energy at 0.44 V/Å, worst direction (eV) | 1.20 | 3.18 | 2.65 |
| Share of zero-field D_e left at 1 V/Å, worst direction (%) | 18.5 | 49.8 | 2.69 |

LiF came out more stable on **6 of 6 metrics** with the 2-qubit model and on **6 of 6** with the 6-qubit check. The notebook's context table suggests why. The two dipoles are similar, so the field pushes on both molecules with a similar force. What differs is the cost of breaking each bond: fluorine holds the extra electron far more strongly than hydrogen (electron affinity 3.40 eV vs 0.75 eV).

At the estimated interfacial field (0.44 V/Å), both isolated bonds remain bound in both directions in this model.

### 4 · Towards hardware: the simulated noise study

![Noise ladder on both curves](results/final/figuras/18_2_2_Escalera_de_ruido_sobre_las_dos_curvas_simulada_siempre_.png)
<sub>*Energy curve, energy error and dipole at each noise level, for six bond lengths per molecule (2-qubit circuits).*</sub>

| Molecule | Shot noise only | Noisy chip (FakeFez) | Noisy chip + ZNE |
|---|---|---|---|
| LiH, mean \|error\| (mHa) | 0.27 | 6.61 | 4.99 |
| LiF, mean \|error\| (mHa) | 0.38 | 14.68 | 10.58 |

- Each 2-qubit circuit needs only 2 CZ gates after compilation, with an estimated two-qubit-gate fidelity of about 0.99. The 6-qubit UCCSD circuits need 643 (LiH) and 1342 (LiF) CZ gates, so the project kept them on the simulator.
- Simulated device noise adds a bias above chemical accuracy. Zero-noise extrapolation removed about 25–28 % of it but did not reach chemical accuracy.
- Even so, the position of the energy minimum and the dipole near equilibrium stayed close to the exact values on the sampled grid.

More tables, including the ansatz comparison and the 6-qubit cross-check, are in [`docs/results.md`](docs/results.md).

### What these results do and do not show

| Supported by the saved run | Not claimed |
|---|---|
| Under one consistent model, the Li–F bond tolerates larger fields than Li–H in both directions | A breakdown voltage for a real SEI or battery |
| The conclusion is the same with 2 and 6 qubits | Any quantum advantage over classical methods (these active spaces are small enough to solve exactly, which is how the VQE was checked) |
| The 2-qubit circuits are small enough for current hardware | A result measured on a real IBM QPU (see below) |

### Provenance of the results

- The final notebook, [`LiH_LiF_campo_electrico_VQE.ipynb`](LiH_LiF_campo_electrico_VQE.ipynb), is stored **without cell outputs**. Its saved results are in [`results/final/`](results/final): figures, CSV tables, and the printed log `salida_texto.txt`.
- The saved results seem to come from a **slightly earlier revision** of the notebook. The saved resource table has no per-ansatz column, and the noise-study circuits use 2 CZ gates. The committed notebook instead sends a 1-CZ hardware-efficient circuit to hardware, and its own comments say that earlier runs used UCCSD circuits. The field and stability results come from noiseless UCCSD simulations and are not affected by this change, but they have not been re-run as part of this review.
- The log records that two IBM QPU jobs were submitted. **No QPU measurements are included in the saved tables**, so this repository does not report a hardware result.

---

## Notebooks

| Notebook | Language | Status | Content |
|---|---|---|---|
| [`LiH_LiF_campo_electrico_VQE.ipynb`](LiH_LiF_campo_electrico_VQE.ipynb) | Spanish | **Final submission.** Self-contained; outputs stored separately in `results/final/` | 0 Setup and checks · 1 Field-free curves · 2 Hardware (resources, noise study, QPU) · 3 Uniform fields (curves, 6-qubit check, critical fields, stability verdict) · 4 What to carry into the use case · Appendix A Ansatz comparison |
| [`lithium_battery_bonds_VQE.ipynb`](lithium_battery_bonds_VQE.ipynb) | English | **Earlier exploratory notebook** (STO-3G); only some cells have stored outputs | A HeH⁺ curve (and a particle-number pitfall in the tutorial's exact solver) · B LiH qubit/gate reduction · C Noise, ZNE, shot budgets · D LiF active spaces up to 13 qubits · E Nuclear wave-packet dynamics · F Field quench · G LiF in a constant field (an early version of the final study) |

Stored outputs in the exploratory notebook include the following:

- **Exact-solver pitfall.** Without a particle-number filter, the tutorial's exact solver returns a 3-electron state for HeH⁺ (−3.2542 Ha instead of −2.8247 Ha).
- **LiH resource reduction.** The LiH problem shrinks from 12 qubits / 8,460 CZ (UCCSD) to 4 qubits / 137 CZ. The best energy reachable in the reduced space stays within 1.25 mHa of the full exact energy.
- **LiF at 13 qubits.** A 2-layer UCCSD VQE for LiF on 13 qubits comes within 0.43 mHa of the full exact energy, at about 49,700 CZ (estimated).

---

## Repository structure

```text
.
├── README.md                          ← this file
├── LiH_LiF_campo_electrico_VQE.ipynb  ← final notebook (Spanish)
├── lithium_battery_bonds_VQE.ipynb    ← earlier exploratory notebook (English)
├── presentation.pdf                   ← hackathon slides (Spanish, 12 pages)
├── requirements.txt                   ← pinned dependencies used by the team
├── results/
│   ├── final/
│   │   ├── figuras/                   ← figures from the full run (PNG)
│   │   ├── tablas/                    ← tables from the full run (CSV)
│   │   └── salida_texto.txt           ← printed output of the full run
│   └── HeH/                           ← HeH⁺ curve from the exploratory notebook
├── submissions-equipo13/README.md     ← the team's original hackathon README (Spanish)
├── docs/
│   ├── methodology.md                 ← detailed methodology
│   ├── results.md                     ← all result tables in English + file index
│   └── limitations.md                 ← limitations, known issues and future work
├── BASES.md                           ← event terms (organizers)
└── PRIVACIDAD.md                      ← event privacy notice (organizers)
```

Result files are named after the notebook cell that produced them (for example, `28_3_3_...` is from cell 28, section 3.3). [`docs/results.md`](docs/results.md) gives an English translation of every file name.

---

## Installation and usage

> These instructions come from the team's original documentation. They were **not re-run** during this documentation review.

**Environment recorded by the team**

- The final notebook was tested with Python 3.14.6 on Windows 11. The team gives Python 3.11 as the minimum version.
- The exploratory notebook's metadata records Python 3.12.11 on a Linux/conda environment.
- [`requirements.txt`](requirements.txt) pins the quantum stack: `qiskit==2.6.2`, `qiskit-aer==0.18.4`, `qiskit-ibm-runtime==0.52.1`, `qiskit-nature==0.8.0`, `qiskit-algorithms==0.4.0` and `pyscf==2.15.1`. It sets minimum versions for `numpy`, `scipy`, `pandas` and `matplotlib`, and includes `jupyterlab`.

> **PySCF on Windows.** The original sources disagree here. The team's README says PySCF 2.15.1 installed natively on Windows, while the notebooks say it needs Linux, macOS or WSL. If installation fails on Windows, use WSL.

**Linux / macOS / WSL**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
jupyter lab LiH_LiF_campo_electrico_VQE.ipynb
```

**Windows (PowerShell)**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
jupyter lab LiH_LiF_campo_electrico_VQE.ipynb
```

**Run options** (first code cell of the final notebook)

| Variable | Default | Effect |
|---|---|---|
| `QUICK` | `False` | `True` runs a quick test with fewer points and no 6-qubit check (about 55 min instead of about 230 min, as measured by the team) |
| `TRUE_Hardware` | `False` | `True` sends the 2-qubit circuits of section 2 to an IBM QPU |
| `IBM_BACKEND` | `"ibm_fez"` | Target QPU; if your account doesn't have it, the notebook uses the least busy available device |
| `RUN_ANSATZ_APPENDIX` | `True` | `False` skips Appendix A |

To run on real IBM hardware, save your IBM Quantum credentials **once, outside the notebook**, with `QiskitRuntimeService.save_account(...)`. Never put a token in the notebook. The free plan gives 10 QPU minutes every 28 days. The notebook lets you submit the unmitigated job first and check the remaining quota before you send the mitigated one.

---

## Limitations

- **Isolated molecules, not a solid.** The real SEI is a nanocrystalline solid. Its electrical breakdown depends on band structure, defects, electron transport and mechanical cracking, none of which a gas-phase diatomic captures.
- **Small model.** The active spaces have 2 and 6 qubits, and 6-31G has no diffuse functions. Because of this, the ionic–covalent crossing appears too early for LiF (≈ 3.1 Å with 2 qubits, against roughly 7.4 Å in the literature).
- **Strong fields.** Above roughly 2–3 V/Å, real molecules start to lose electrons by tunnelling (field ionization), and a finite basis cannot describe this. The highest critical fields should be read with caution.
- **Simulation only.** All reported energies come from statevector emulation or a simulated noise model. No real-QPU measurements are included.
- **Reproducibility.** The final notebook is stored without outputs, and the saved results come from an earlier revision (see [Provenance](#provenance-of-the-results)).

The full list, including inconsistencies found during this review, is in [`docs/limitations.md`](docs/limitations.md).

## Future work (proposed, not implemented)

- Re-run the committed notebook end-to-end and regenerate `results/final/` so the code and the saved outputs match.
- Complete and archive a real-QPU run of the 2-qubit hardware-efficient circuits (unmitigated and mitigated) next to the simulated noise study.
- Add diffuse functions (e.g. 6-31+G or aug-cc-pVDZ) and larger active spaces to move the ionic–covalent crossing towards its reference position.
- Apply the same workflow to other SEI components (Li₂O, LiOH, solvent fragments). The team names these in section 4 of the notebook.
- Go beyond single molecules: small LiF/LiH clusters or embedded models, as the slides suggest.

---

## Team and acknowledgments

- **Team 13**, Qiskit Fall Fest Madrid 2026. This repository is maintained by [@alejandropastor03](https://github.com/alejandropastor03).
- The repository was created from the event template provided by the organizers (Quantum Madrid / Entangle). The template commits are theirs.
- The work builds on the official BasQ tutorial by **B. Tirado**, *Ground-State Energy of a Molecule with VQE* (BasQ Qiskit Fall Fest 2026; tutorial code under Apache-2.0).
- Thanks to Quantum Madrid, Entangle, BasQ, IBM Quantum and 42 Madrid – Fundación Telefónica for running the event.

## References

The final notebook cites the following sources. Its reference list ends at [14], and the full list is at the end of the notebook.

1. A. Kandala *et al.*, Hardware-efficient variational quantum eigensolver for small molecules and quantum magnets, *Nature* **549**, 242 (2017).
2. Q. Sun *et al.*, PySCF: the Python-based simulations of chemistry framework, arXiv:1701.08223.
3. H. D. Cohen and C. C. J. Roothaan, Electric dipole polarizability of atoms by the Hartree–Fock method, *J. Chem. Phys.* **43**, S34 (1965). The notebook marks this citation as unverified.
4. Multi-State Pair-Density Functional Theory, arXiv:2003.06744 (LiF ionic–covalent crossing near 7.4 Å).
5. Review of the Electrochemical Double Layer Theory and Its Applications in Battery Electrode Materials, arXiv:2503.18202 (≈ 4.4 × 10⁹ V/m in the compact layer).
6. A. Peruzzo *et al.*, A variational eigenvalue solver on a photonic quantum processor, *Nat. Commun.* **5**, 4213 (2014).
7. Identification of LiH and nanocrystalline LiF in the solid–electrolyte interphase of lithium metal anodes, *Nature Nanotechnology* **16**, 549 (2021).
8. SCM, AMS documentation, *External electric field* (1 a.u. = 51.42 V/Å).
9. Qiskit and Qiskit Nature documentation.
10. B. Tirado, *Ground-State Energy of a Molecule with VQE*, BasQ Qiskit Fall Fest (2026).
11. NIST Diatomic Spectral Database, CCCBDB and Chemistry WebBook (experimental constants, electron affinities, ionization energy of Li).
12. K. Temme, S. Bravyi and J. M. Gambetta, Error mitigation for short-depth quantum circuits, *Phys. Rev. Lett.* **119**, 180509 (2017).
13. A. Kandala *et al.*, Error mitigation extends the computational reach of a noisy quantum processor, *Nature* **567**, 491 (2019).
14. E. van den Berg, Z. K. Minev and K. Temme, Model-free readout-error mitigation for quantum expectation values, *Phys. Rev. A* **105**, 032620 (2022).

## License and provenance

- **License.** The repository has no LICENSE file. Under the event terms ([`BASES.md`](BASES.md), §5), each team owns its project, and submitting it publishes the project under an open license (Apache-2.0 by default).
- **Original Spanish README.** The team's original README is preserved, byte for byte, at [`submissions-equipo13/README.md`](submissions-equipo13/README.md).
- **How this documentation was written.** This README and `docs/` were rewritten after the event with AI assistance. The notebooks, code, results, figures and slides were not modified.
