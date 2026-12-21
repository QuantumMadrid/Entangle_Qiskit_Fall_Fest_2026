# Level 2 submission — Intermediate mixed-integer refinery

## Scope and main result

We completed the **Level 2b mixed-integer experiment** using an 11-qubit shallow CVaR-VQE circuit with classical downstream completion. The measured upstream string `11100100111` completes to an officially feasible plan with margin **20,612.119647 kEUR**, matching the optimum found by enumerating all 2,048 mixed-integer encodings. Both uniform random search and simulated annealing also reached that optimum under a 6,000-candidate budget.

The 17-qubit Level 2a formulation was enumerated classically. A 17-qubit quantum experiment was **not** performed. This submission therefore selects the Level 2b route, with a classical 2a/2b formulation comparison. Scope follows the challenge overview's “2a and/or 2b”; additional README requirements cannot be certified from the files provided.

## 1. Formulation and encoding

| Formulation | Plan qubits | Encoded choices | Feasible choices | Best margin (kEUR) | Optimal string |
|---|---:|---:|---:|---:|---|
| 2a: fully discrete | 17 | 131,072 | 20,616 | 20,375.426464 | `11100100111010011` |
| 2b: mixed-integer | 11 | 2,048 | 1,349 | 20,612.119647 | `11100100111` |

The mixed register encodes the discrete choices handled by the repository's mixed-integer encoding. After measuring a candidate, `complete_plan(instance, bits)` selects the continuous downstream blend/import variables. Its public call count is reported; the number of internal LP solves is not available. Each feasible completion is independently checked with `evaluate`.

The mixed formulation uses six fewer qubits and 64 times fewer encoded discrete choices. Its best margin is 236.693183 kEUR (1.162%) above the fully discrete reference because it permits continuous downstream decisions. This gain is a formulation effect, independent of using a quantum solver. Mixed-reference optimality assumes the supplied completion routine optimally solves each downstream subproblem.

## 2. Quantum algorithm and objective

The parameterized circuit uses an RY layer, a nearest-neighbor CX chain and a second RY layer: **22 angles and 10 logical CX gates** for 11 qubits. Initial angles are sampled around an approximately uniform distribution, without using the optimal bitstring.

For feasible margin m, minimize `c(m) = -(1/2 + atan(m/100000)/pi)`; infeasible candidates have cost zero. The monotone bounded transformation makes feasible candidates preferable without importing an Easy-specific offset or consulting the optimum. It changes the variational objective relative to the earlier Easy notebook; no cross-instance learning-performance claim is made.

Training minimizes empirical CVaR at alpha = 0.20: the weighted mean of the lowest-cost 20% of each histogram. Fractional boundary weights are included. SPSA uses two perturbed batches per step; eight steps are followed by independent confirmation of two candidates and a fresh final sample. All measurement outcomes count, including those outside the CVaR tail.

Reference: Barkoutsos et al., *Improving Variational Quantum Optimization using CVaR*, Quantum 4, 256 (2020), https://doi.org/10.22331/q-2020-04-20-256. The paper motivates CVaR aggregation; it does not establish an advantage for this instance.

## 3. Experimental protocol and accounting

- Instance: `intermediate`; mixed register: 11 qubits; one entangling layer; alpha = 0.20; seed = 7.
- Training: 8 × 2 × 200 = 3,200 shots.
- Confirmation: 2 × 400 = 800 shots.
- Final sample: 2,000 shots.
- Matched quantum search budget: **6,000 shots**. A separate smoke experiment used 300 additional shots: **6,300 quantum shots recorded across smoke and matched runs**.
- Each classical search used 6,000 logical evaluations, with repeats charged. Its cache evaluated/completed only unseen candidates.
- Each method had a separate initially empty scoring cache. Reference enumeration did not supply a reward table, initial state, search move or parameter update to the optimizers. The known optimum was used only to score results.
- Annealing used single-bit moves, a fixed bounded-cost penalty and geometric cooling. It is not the tuned Easy annealer with the previously reported 322-evaluation threshold.

Equal candidate counts do not mean equal computational work. Quantum execution, classical completion, validation, synthesis and reference enumeration have separate costs. Correlated annealing visits and adaptive quantum batches are not identically distributed independent trials.

Recorded environment: Classiq 1.38.0.dev14, NumPy 2.5.5, pandas 2.3.3, SciPy 1.18.1. The provided output does not record the execution backend identity; no physical-QPU demonstration is claimed.

## 4. Matched-budget results

| Method and reporting scope | Search budget | Outcomes in scope | Feasible fraction | Optimal outcomes | Best margin (kEUR) | Gap |
|---|---:|---:|---:|---:|---:|---:|
| Uniform random, all | 6,000 evaluations | 6,000 | 65.4833% | 2 | 20,612.119647 | 0% |
| Simulated annealing, all | 6,000 evaluations | 6,000 | 83.4167% | 10 | 20,612.119647 | 0% |
| CVaR-VQE, all | 6,000 shots | 6,000 | 65.5833% | 2 | 20,612.119647 | 0% |
| CVaR-VQE, final sample | 6,000 shots total | 2,000 | 69.2000% | 1 | 20,612.119647 | 0% |

The final row benefits from the preceding 4,000 training/confirmation shots; it is not a standalone 2,000-shot optimization experiment. The optimum was first observed in the quantum batch ending at 3,000 cumulative shots, and appeared again in the final sample. This is a single observed run, not a 3,000-shot success-probability threshold.

The uniform feasible fraction of the enumerated search space is 65.8691%. The quantum all-outcome feasible fraction is close to that reference; the final sample's 69.2% is higher, but one run does not establish a reproducible improvement. With one optimal upstream string, independent uniform draws have theoretical probability `1-(1-1/2048)^6000` = 94.66% of finding it in 6,000 draws. Finding the optimum once is therefore not strong evidence of search advantage.

## 5. Classical costs and circuit resources

| Method, all-outcome scope | Distinct completion calls | External validation calls | Reported pipeline time (s) |
|---|---:|---:|---:|
| Uniform random | 1,929 | 1,277 | 4.911 |
| Simulated annealing | 1,646 | 1,240 | 4.192 |
| CVaR-VQE | 1,762 | 1,172 | 28.347 |

The completion counts include infeasible upstream choices; only feasible completions received the additional external evaluator check. Calls performed internally by `complete_plan` are not included in the external-validation column. Repeated visits still consume logical budget despite cache hits.

Mixed reference enumeration took **5.266 s**, with 2,048 completion calls and 1,349 external validations. Discrete enumeration took **7.141 s**, with 131,072 external evaluator calls. These timings are machine-specific saved outputs. They are reference computations, not part of the 6,000-shot variational search. The 2,048-state mixed reference is a particularly strong practical classical comparator.

For the matched VQE circuit, the saved resource report gives **width 11, depth 12, and 10 two-qubit gates**. Synthesis took 1.748 s. The reported VQE pipeline time includes model construction, synthesis and sampling/scoring, but excludes the optional metrics request and reference enumeration. Classical pipeline time covers their cached search/scoring loops. No hardware-versus-simulator speed comparison is made.

![Matched-budget comparison](level2_comparison.png)

## 6. Validated completed refinery plan

| Decision | Selected value |
|---|---|
| Crude A | 180 kt |
| Crude C | 160 kt |
| Cut alpha A / C | 1/3 / 0 |
| Crude C allocation | CDU-2 |
| CDU loads | CDU-1: 180 kt; CDU-2: 160 kt |
| Premium / standard pool shares | 0.1980084867 / 0.8019915133 |
| Import | 50 kt |
| HDS severity | 1.0 |
| Hydrocracker share | 0 |

The recorded official check passed. The measured plan's HDS sulphur output is approximately 0.249451%, premium sulphur is 0.070000%, premium cetane is 59.260820, and HDS loss is 1.8708 kt. Product-stream and economic-breakdown outputs remain in the notebook. The near-binding premium sulphur specification illustrates why continuous completion is useful: it can choose a blend between discrete grid levels.

## 7. Interpretation, limitations and conclusion

The hybrid implementation successfully solves the measured Level 2b experiment to the mixed-integer reference optimum with an 11-qubit circuit. It demonstrates correct decoding, completion, finite-shot variational training, official feasibility validation and resource reporting.

It does **not** demonstrate quantum advantage. All three methods found the same best plan. Annealing made fewer distinct completion calls and had a shorter recorded pipeline time than VQE; random search was also faster in this experiment. This is one seed and cannot rank algorithms reliably across instances or establish a 90%-success certificate. Optimum frequencies in adaptive/correlated samples are descriptive visit frequencies, not repeated-run success probabilities.

Level 2a has only a classical reference here. No 17-qubit quantum result, hardware identity, internal LP count or complete timing of all optional requests is fabricated. The method evaluates the objective after measurement; it is not a coherent cost oracle. Any additional oracle-specific challenge requirement must be checked against the actual README.

## 8. Reproducibility and deliverables

The companion notebook preserves all supplied execution outputs and adds a standalone recorded-results summary, comparisons and interpretation. Expensive rerun switches default to false. In the original repository, rerun the method cells to regenerate raw histograms, summary JSONs, references and plan validation.

The submission bundle contains the final notebook, this report, summary CSVs, the completed plan, a resource summary, a comparison figure and evidence notes. Raw result-directory files were not attached to this conversation; the CSVs in this bundle are transcribed summaries, not reconstructed per-shot data. The original executed notebook is also included as an evidence snapshot.
