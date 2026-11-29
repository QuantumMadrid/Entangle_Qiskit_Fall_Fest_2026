"""Cribado previo de variables (función del equipo, `cribadoIM.py`).

Reduce N variables a `n_keep` puntuando cada una por su recompensa individual más la mejor
pareja y la mejor tripleta en que participa, y reindexa los coeficientes a qubits 0..n_keep-1.

Cambios respecto al original (la lógica de cribado es idéntica):
- el mapeo se guarda en `ruta_json` (por defecto results/mapeo_variables.json) en vez de en el
  directorio de trabajo;
- no se ejecuta nada al importar el módulo;
- se añade `panel_a_original` para traducir el resultado del QAOA a las variables originales.
"""
import json

import numpy as np

from . import config


def cribar_variables(a, b, c, N, n_keep=15, alpha=1.0, beta=1.0, nombres_originales=None,
                     ruta_json=None):
    # 1. Puntuación individual
    score_ind = np.array([a[i] for i in range(N)])

    # 2. Mejor puntuación por parejas
    score_pair = np.zeros(N)
    for (i, j), valor in b.items():
        score_pair[i] = max(score_pair[i], valor)
        score_pair[j] = max(score_pair[j], valor)

    # 3. Mejor puntuación por tripletas
    score_triple = np.zeros(N)
    for (i, j, k), valor in c.items():
        for idx in (i, j, k):
            score_triple[idx] = max(score_triple[idx], valor)

    # 4. Puntuación total
    score = score_ind + alpha * score_pair + beta * score_triple

    # 5. Elegir variables y conservar su orden original
    ranking = np.argsort(-score, kind="stable")
    seleccionadas = sorted(ranking[:n_keep].tolist())

    # 6. Guardar correspondencia de índices
    mapa = {original: nuevo for nuevo, original in enumerate(seleccionadas)}
    descartadas = [i for i in range(N) if i not in mapa]

    # 7. Reconstruir coeficientes con nuevos índices
    a_red = {mapa[i]: a[i] for i in seleccionadas}
    b_red = {(mapa[i], mapa[j]): valor for (i, j), valor in b.items()
             if i in mapa and j in mapa}
    c_red = {(mapa[i], mapa[j], mapa[k]): valor for (i, j, k), valor in c.items()
             if i in mapa and j in mapa and k in mapa}

    # 8. Información necesaria para recuperar las variables originales tras QAOA
    info = {
        "N_original": N,
        "N_reducido": len(seleccionadas),
        "qubit_a_indice_original": seleccionadas,
        "indices_descartados": descartadas,
    }
    if nombres_originales is not None:
        info["qubit_a_nombre_original"] = [str(nombres_originales[i]) for i in seleccionadas]

    # 9. Guardar mapeo en disco
    ruta_json = config.RESULTS_DIR / "mapeo_variables.json" if ruta_json is None else ruta_json
    with open(ruta_json, "w") as f:
        json.dump(info, f, indent=4)

    return a_red, b_red, c_red, info, score


def panel_a_original(panel_qubits, info):
    """Índices de qubit del problema reducido -> índices (y nombres) de las variables originales."""
    originales = [info["qubit_a_indice_original"][q] for q in panel_qubits]
    nombres = ([info["qubit_a_nombre_original"][q] for q in panel_qubits]
               if "qubit_a_nombre_original" in info else None)
    return originales, nombres


def recuperar_vector_original(s_red, info):
    """Vector de selección del problema reducido (un bit por qubit) -> vector sobre las N variables
    originales (ceros en las descartadas). Aportada por Arturo (antes en `hamiltoniano_red.py`)."""
    s_red = np.asarray(s_red, dtype=int)
    if len(s_red) != info["N_reducido"]:
        raise ValueError("Tamaño incorrecto del vector reducido")
    s_original = np.zeros(info["N_original"], dtype=int)
    for qubit, indice_original in enumerate(info["qubit_a_indice_original"]):
        s_original[indice_original] = s_red[qubit]
    return s_original
