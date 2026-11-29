"""Referencias clásicas, medidas con la misma métrica que los métodos cuánticos.

Métrica: consultas hasta evaluar el óptimo, y el número de consultas con el que >= 90 % de las
ejecuciones independientes lo han encontrado (percentil 90).
"""

import math
import random

import numpy as np


def q90(hits):
    return float(np.quantile(hits, 0.9))


def random_order_hits(N, opt_index, runs, rng):
    """Enumeración en orden aleatorio: posición del óptimo en una permutación aleatoria (teoría: 0,9·N)."""
    return np.array([int(np.flatnonzero(rng.permutation(N) == opt_index)[0]) + 1 for _ in range(runs)])


def random_search_hits(N, n_opt, runs, rng):
    """Muestreo uniforme con reemplazo hasta que aparece un óptimo (teoría: ln(10)·N/m)."""
    return rng.geometric(n_opt / N, size=runs)


def simulated_annealing_hits(energy, nbits, opt_set, L, T0, runs, seed0, cap):
    """Simulated annealing sobre bitstrings (voltear un bit), enfriamiento geométrico T0 -> T0/100, con reinicios.

    energy: lista indexada por el entero del bitstring (menor es mejor; los infactibles, penalizados).
    Devuelve las evaluaciones hasta evaluar un óptimo (inf si se alcanza el tope).
    """
    out = []
    for r in range(runs):
        rnd = random.Random(seed0 + r)
        total, found = 0, False
        while total < cap and not found:
            idx = rnd.randrange(2 ** nbits)
            e = energy[idx]
            total += 1
            if idx in opt_set:
                found = True
                break
            T, ratio = T0, 0.01 ** (1 / max(L - 1, 1))
            for _ in range(L - 1):
                nidx = idx ^ (1 << rnd.randrange(nbits))
                total += 1
                if nidx in opt_set:
                    found = True
                    break
                d = energy[nidx] - e
                if d <= 0 or rnd.random() < math.exp(-d / T):
                    idx, e = nidx, energy[nidx]
                T *= ratio
        out.append(total if found else np.inf)
    return np.array(out, float)


def tuned_simulated_annealing(energy, nbits, opt_set, grid, tune_runs=60, final_runs=300, cap_factor=20):
    """Elige la configuración del SA con unas semillas y la mide con semillas nuevas (sin ajustar sobre los datos de prueba)."""
    cap = cap_factor * 2 ** nbits
    scores = {cfg: q90(simulated_annealing_hits(energy, nbits, opt_set, *cfg, tune_runs, 10_000, cap)) for cfg in grid}
    best = min(scores, key=scores.get)
    hits = simulated_annealing_hits(energy, nbits, opt_set, *best, final_runs, 900_000, cap)
    return best, hits
