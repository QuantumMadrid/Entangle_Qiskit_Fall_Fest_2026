Combinaciones iniciales:

Circuito inicial sin box modifications

Execution inicial

job ID: dc5bs3inj2vs73dl9jcg
Resultado: 
<Z6 Z7> = 0.6190 (|error| = 0.076313). Score: 13.7/100. Beating the baseline; stack another mitigation layer (ZNE or PEC on top of TREX + twirling) and raise default_shots to push |error| lower.
You scored 13.74225028269334 on this exercise.


TREX -> Hugo -> A solas no hace efecto, hay que aplicarlo como añadido a otros
ZNE -> Nahuel -> Quita ruido con relativo poco gasto de QPU pero no es muy fiable la reducción (mucha variabilidad)
PEC -> Luis
+------------------------------+-----------------------+----------------+------------------------------------+---------------+
| Estrategia                   | Valor estimado <Z6Z7> | Error absoluto | Variacion del error frente al base | Score (0-100) |
+------------------------------+-----------------------+----------------+------------------------------------+---------------+
| Base                         | 0.6190                | 0.0763         | n/a                                | 13.7          |
| PEC v1                       | 0.5760 +- 0.0271      | 0.1193         | +56 % (peor)                       | 0             |
| PEC v1 + lectura (/0.9312)   | 0.6185 +- 0.0291      | 0.0768         | ~ igual (+0.6 %)                   | 13.5          |
| PEC v2                       | 0.6370                | 0.0583         | -24 %                              | 22.3          |
| PEC v2 + lectura (/0.9312)   | 0.6840                | 0.0113         | -85 %                              | 59.3          |
+------------------------------+-----------------------+----------------+------------------------------------+---------------+

Inyección de ruido uniform_modification: una escala común por referencia individual_modification: una escala por caja (noise_scales.m0…)
Medida measure_annotations="twirl", solo base Z measure_annotations="all", con bases de get_measurement_bases
Cálculo de γ manual: exp(2·Σ tasas·n) gamma_from_noisy_boxes
Post-proceso función propia zz_pec executor_expectation_values
    
SLC -> Daniel
PNA -> Leo
Dynamical decoupling -> Fiona -> A solas no es efectivo, hay que aplicarlo como añadido

FIX TO noise_learned_options:
noise_learner_options = {
    "num_randomizations": 64,
    "shots_per_randomization": 128,
    "layer_pair_depths": [1, 2, 4, 8, 16],
    "bit_flip_checks": {
        "post_circuit": {
            "enable": True,
            "strategy": "edge",
            "x_pulse_type": "rx",
        }
    }
}

ibm_kingston

   Method                                |         <Z6 Z7>              |      |error|   |        Mirror     |   Gasto QPU  
+----------------------------------------+------------------------------+----------------+-------------------+---------------+
Sin mitigar                                 0.5754                           0.1199              -                  5
ZNE + TREX, 40k shots (3 runs)              0.6658 (range 0.640-0.696)       0.0296          0.87-0.91              78
NoiseLearner + PNA + PS + TREX (2 runs)     0.7030 (range 0.700-0.706)       0.0077           1.025                 128
Sin mitigar                                 0.6190                           0.0763                                  5
PEC v1                                      0.5760                           0.1193                                  5 
PEC v1 + lectura (/0.9312)                  0.6185                           0.0768                                  5
PEC v2                                      0.6370                           0.0583                                  5
PEC v2 + lectura (/0.9312)                  0.6840                           0.0113                                  5
PNA + PS +TREX (30000)                      0.6541                           0.041                                  47
PNA + PS (30000)                            0.6987                           0.003                                  236
PNA + PS (60000)                            0.6961                           0.0007                                 236
PNA + PS (60000)                            0.7126                           0.017                                  117
SLC + TREX                                  0.6807                           0.01654                                226
Jordan                                      0.6958                           0.000536                               270
Jordan                                      0.6982                           0.002900                               270
Jordan                                                                       0.002415                               270
Jordan                                                                       0.000873                               270