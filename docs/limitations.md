# Limitations, Known Issues and Future Work

This project was built in a weekend hackathon, and its code and results are kept as submitted. This document lists the limits of what the results can support and the issues found during a later documentation review. It also lists improvements that are **proposed only**. None of the issues below has been fixed in the original files, on purpose.

---

## 1. Provenance and reproducibility

| Issue | Evidence | Consequence |
|---|---|---|
| The final notebook is stored **without outputs** | Every code cell in `LiH_LiF_campo_electrico_VQE.ipynb` has `execution_count = null`. The opening markdown still says the notebook "has not been executed yet" | The results have to be read from `results/final/` and cannot be seen in the notebook |
| `results/final/` came from an **earlier revision** of the notebook | (a) The saved resource table (`16_2_...csv`) has no `ansatz` column, but the committed cell 16 writes UCCSD and HEA rows separately. (b) The saved noise-ladder circuits have 2 CZ gates (`CZ_max = 2`), but the committed notebook uses a 1-CZ hardware-efficient circuit there (Appendix A: `hea1` → 1 CZ). (c) The committed cell 20 notes that "IDs from earlier runs with UCCSD do not apply: the circuits have changed". (d) The committed cell 18 prints a line that does not appear in `salida_texto.txt` | Sections 1 and 3 (noiseless UCCSD) use logic that does not seem to depend on the hardware change, but this has **not** been checked by re-running. The noise-study numbers correspond to the earlier circuits |
| **No real-QPU data** | `salida_texto.txt` lists two job IDs (raw and mitigated), but the mitigated-QPU row in `34_4_...csv` is `NaN`, and no table contains QPU measurements | The repository does not report a hardware result |
| The environment is **not verified** | The team's README records Python 3.14.6 on Windows 11. The exploratory notebook's metadata records Python 3.12.11 on Linux/conda. Exact pins exist only for the quantum stack | Installation and run times were not reproduced during the documentation review |
| Platform guidance is **inconsistent** | The team's README says PySCF 2.15.1 installs natively on Windows. Both notebooks say PySCF needs Linux, macOS or WSL | Use WSL if a native Windows installation fails |
| `.gitignore` was **missing** | The team's README says ".venv/ is already in .gitignore", but no such file was committed | Fixed in the documentation pass by adding a `.gitignore`; no tracked file is affected |

## 2. Scientific scope

- **Gas-phase molecules, not a solid.** The SEI is a nanocrystalline solid. Its electrical breakdown depends on band structure, defects, electron transport and mechanical stress. A single diatomic molecule in a uniform field with a fixed orientation **does not give a battery's limiting voltage**. The notebook's own section 4 says this explicitly.
- **Small models.** There are two active spaces: 2 qubits (a two-state ionic/covalent model) and 6 qubits. Absolute bond energies and frequencies differ from experiment (for example, LiH D_e is 1.82 eV here against 2.52 eV measured). The study is a *relative* comparison under one consistent model.
- **Basis set.** 6-31G has no diffuse functions, so the F⁻ anion is too high in energy. The LiF ionic–covalent crossing appears at about 3.1–3.4 Å instead of the ≈ 7.4 Å reference. For weak fields, the barrier height near this crossing is therefore uncertain.
- **Field ionization.** Above roughly 2–3 V/Å, real molecules can lose electrons by tunnelling, which a finite Gaussian basis cannot describe. The towards-Li critical field of LiF (≈ 3.1 V/Å) lies in this regime.
- **Fixed nuclei.** The curves are Born–Oppenheimer potential energy surfaces. Vibrational effects enter only through one threshold based on the zero-point energy.
- **One-layer UCCSD at 6 qubits.** It exceeds chemical accuracy at one point on two of the six 6-qubit curves (max 3.4 mHa, near the LiF crossing).
- **No quantum-advantage claim.** These active spaces are small enough to diagonalize exactly, and that is how every VQE energy was checked. The project shows a working, validated quantum-chemistry workflow and how its cost grows toward hardware. It does not show a speed-up over classical methods.

## 3. Anomalies and inconsistencies noted during the review

These are recorded as found. None was changed.

1. **Shot estimate for LiF 2q.** `16_2_...csv` lists 2 shots for chemical accuracy for LiF 2q, against 27,243 for LiH 2q, even though both Hamiltonians have 9 Pauli terms in 4 groups. The cause was not investigated. The value should not be quoted without checking.
2. **Reference numbering.** The final notebook cites "[15]" for TREX readout mitigation, but its reference list ends at [14]. The TREX paper is [14].
3. **Two minimum-finding methods.** The zero-field LiF minimum is 1.564 Å in table `13_1` (polynomial fit) and 1.588 Å in tables `23_3` and `26_3_2` (cubic spline). Both are correct for their method, but they should not be mixed.
4. **Slides vs notebooks.** Some statements in `presentation.pdf` go beyond what the notebooks show:
   - It mentions an advantage over classical methods for out-of-equilibrium systems. No such comparison was made.
   - It describes the mapping as "parity mapping with Jordan–Wigner", but the code uses `ParityMapper`.
   - It says LiF stability is "verified". The notebooks support this only within the model described above.
5. **Exploratory notebook prose vs stored outputs.** In `lithium_battery_bonds_VQE.ipynb`, many markdown cells quote numbers (for example, "`hea3` wins: 9 CZ instead of 137") from cells that have no stored output. Only setup, Part A, table B.1 and table D.3 have saved outputs.
6. **Removed duplicates.** The submission originally included `submissions-equipo13/`, a byte-identical copy of the root deliverable (notebook, slides, requirements, results), and an empty `submissions/README.md` from the organizers' template. Both were removed during the documentation pass; the root originals are unchanged, and the removed copies remain in the Git history. Only `submissions-equipo13/README.md`, the team's original Spanish README, was kept.
7. **Slide metadata.** The metadata of `presentation.pdf` includes a Canva template title and a personal name in the *Author* field. The PDF is unchanged; this note is only so the maintainer is aware of it.

## 4. Future work (proposed, not implemented)

**Reproducibility**
- Re-run the committed notebook from start to finish, then regenerate `results/final/` together with an environment lock file (`pip freeze`) and the platform used.
- Fix the platform guidance (Windows vs WSL) after testing.
- If a stored QPU run is wanted, retrieve or re-run the 2-qubit hardware-efficient jobs and save the raw and mitigated results next to the simulated noise ladder.

**Science**
- Larger and more flexible models: diffuse basis functions (6-31+G, aug-cc-pVDZ), bigger active spaces, and two-layer UCCSD where one layer falls short.
- Treat field ionization explicitly, or restrict conclusions to fields below its onset.
- Other SEI components: Li₂O, LiOH and solvent fragments, which the notebook names as direct reuse cases for `solve_point` and `critical_field`.
- Beyond single molecules: small clusters or embedding schemes, closer to the solid SEI (the slides' "scalability and future" section).

**Hardware**
- Run on a real QPU with error bars, and compare the unmitigated result with the FakeFez prediction to test how representative the noise model is.
- Compare ZNE with other mitigation strategies at the same shot budget.
