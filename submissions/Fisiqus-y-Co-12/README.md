# Submission benchmark completion

## What was missing

The required Easy quantum benchmark lacked repeated first-hit results at 10, 12 and 14 bits, a three-size scaling plot and fit, quality versus layer count, and synthesized resources for each size. The Level 2 CSV points had not been integrated into a plot. A 17-qubit quantum run and Level 3 are optional, not prerequisites for selecting Level 2b. A new fixed-budget QAOA-versus-VQE run is useful but is separate from these required metrics.

## Work completed now

We ran 100 independent ideal state-vector trials for every combination of n=10,12,14 and p=1,2: 600 trials. We computed first-hit Q90 with censoring retained, bootstrap intervals, final-sample feasibility/optimality/gap, and fitted the Easy slopes. We integrated the existing Level 2 points as isolated markers, excluded from those fits. All numeric outputs and the simulation code are included.

The simulator uses the reward function and feasibility predicates from the previously officially validated Easy notebook. Counts and optima reproduce the recorded references. Because the challenge JSON files are absent here, fresh official validation remains a separate gate; this reconstruction is explicitly disclosed.

## Protocol

Each trial uses COBYLA with at most 12 evaluations and 100 shots per training evaluation, followed by an independent 1,000-shot quality sample. The best observed training angles are fixed thereafter. Additional measurements at those fixed angles estimate first-hit effort, with a total cap of 1,000,000 logical shots per trial. The initial 50,000-shot pilot did not reach 90% success at 14 bits, so we extended the cap uniformly and report the extended protocol explicitly. This is not the earlier 6,000-shot matched pilot.

For the fixed-angle tail, a geometric waiting-time draw from the exact Born optimum probability is distributionally equivalent to independent measurements of the optimum event. Success is rounded to the end of a 1,000-shot batch. That probability is used only by the simulation harness, never by parameter updates. Tail histograms are not reconstructed. The first quality histogram and the finite-shot training loop use ordinary sampled bitstrings. The exact probabilities and reward table are ideal-simulator shortcuts, not an efficient executable oracle.

Each trial has an independent seed. Two runs remain censored at the one-million cap for n=14,p=2; they remain failures in the percentile and bootstrap calculations. An empirical Q90 and its bootstrap interval do not certify a true 90% success probability. Logical shots and evaluator calls have different computational costs.

## Results

| Bits | Layers | Runs | Successes by cap | Q90 shots | Bootstrap interval |
|---|---|---|---|---|---|
| 10 | 1 | 100 | 100 | 2,200 | 2,200 to 3,200 |
| 10 | 2 | 100 | 100 | 2,200 | 2,200 to 3,200 |
| 12 | 1 | 100 | 100 | 15,200 | 10,200 to 21,200 |
| 12 | 2 | 100 | 100 | 12,200 | 8,200 to 18,200 |
| 14 | 1 | 100 | 100 | 108,200 | 79,200 to 156,200 |
| 14 | 2 | 100 | 98 | 286,200 | 173,200 to 387,200 |

The Easy log-log slopes are **1.41 for p=1** and **1.76 for p=2**. They describe these three restricted instances and this fixed training protocol, not asymptotic complexity. At 14 bits both methods use more samples than uniform random search's theoretical 37,725-draw Q90. Feasibility improves with depth, but optimum sampling does not. These negative results must stay in the submission.

![Scaling](scaling.png)

![Quality](quality_vs_layers.png)

The existing Intermediate point uses a different normalization, CVaR training and warm-start protocol. Its better performance cannot be attributed to size scaling. Neither fitted curve demonstrates a quantum advantage. Table preprocessing already enumerates each Easy search space.

## Remaining external gates

1. Copy the supplied challenge `data` folder beside `refinery.py`, then run `python validate_and_collect.py` to recheck all 21,504 states against the official evaluator.
2. In the authenticated Classiq event environment, run `python validate_and_collect.py --collect-resources`. This synthesizes the existing table-phase model at all six size/layer combinations and records actual metrics or explicit failures. Apply the event SDK/host settings from the project README first. It does not submit sampling jobs.
3. Open `completion_report.ipynb` after these checks. Its status cell reads the validation and resource files and refuses to label the remaining gates complete when files or measurements are missing. Current status is **benchmarks computed on an ideal twin; official revalidation and fresh synthesized-resource measurements pending**.

No account token or instance JSON has been invented. Existing compiled metrics from a different phase encoding are not reused. Optional Level 2a quantum execution and Level 3 remain extensions.
