"""Experimentos reutilizables: barridos, comparación de optimizadores y cribado agregado."""
import time

import numpy as np

from . import config
from .cribado import M_minimo, cribado_top_m, refinamiento_local
from .hamiltoniano import construir_polinomio, energia_paneles, energias_todas, polinomio_a_pauli
from .metricas import metricas
from .qaoa import ejecutar_qaoa, muestrear_rapido, probabilidades
from .referencia import bits_a_indice, bits_a_panel, referencia_exacta


# ---------------------------------------------------------------------------
# Barridos de QAOA
# ---------------------------------------------------------------------------
def barrido_profundidad(H, E, ref, p_lista, verbose=True, **kw_qaoa):
    """Optimiza el QAOA para cada p y devuelve las métricas (y el resultado) de cada uno."""
    filas = []
    for p in p_lista:
        res = ejecutar_qaoa(H, p, **kw_qaoa)
        m = metricas(probabilidades(res), E, ref)
        m.update(p=p, tiempo=res["tiempo"], resultado=res)
        filas.append(m)
        if verbose:
            print(f"p={p}: P(óptimo)={m['P_optimo']:.3f}  P(casi óptimo)={m['P_casi_optimo']:.3f}  "
                  f"P(factible)={m['P_factible']:.3f}  r={m['r_factible']:.3f}  ({m['tiempo']:.1f} s)")
    return filas


def barrido_lambda(prob, lambdas, p, verbose=True, **kw_qaoa):
    """Reconstruye el Hamiltoniano con cada lambda y optimiza el QAOA con mixer X."""
    filas = []
    for lam in lambdas:
        _, poli_l = construir_polinomio(prob.MI, prob.N, prob.K, lam,
                                        version=prob.parametros["version"],
                                        umbral=prob.parametros["umbral"],
                                        normalizar=prob.parametros["normalizar"], X=prob.X, y=prob.y)
        E_l, _ = energias_todas(poli_l, prob.N)
        ref_l = referencia_exacta(E_l, prob.BITS, prob.K)
        res = ejecutar_qaoa(polinomio_a_pauli(poli_l, prob.N), p, **kw_qaoa)
        m = metricas(probabilidades(res), E_l, ref_l)
        m.update(lam=lam, optimo_factible=ref_l["optimo_factible"],
                 panel_minimo_global=bits_a_panel(prob.BITS[np.argmin(E_l)]))
        filas.append(m)
        if verbose:
            print(f"λ={lam:<5}: mínimo global de H {m['panel_minimo_global']!s:<14} "
                  f"(factible: {m['optimo_factible']!s:<5})  P(casi)={m['P_casi_optimo']:.3f}  "
                  f"P(factible)={m['P_factible']:.3f}  r={m['r_factible']:.3f}")
    return filas


# ---------------------------------------------------------------------------
# Comparación de optimizadores
# ---------------------------------------------------------------------------
def comparar_optimizadores(problemas, condiciones, optimizadores=config.OPTIMIZADORES,
                           presupuesto=config.PRESUPUESTO, n_semillas=config.N_SEMILLAS_OPT,
                           semilla_x0=1000):
    """problemas: {nombre: dict(problema=ProblemaQAOA, E=energías, ref=referencia)}.
    condiciones: {nombre: shots o None}. Mismos puntos iniciales para todos los optimizadores.
    """
    from .optimizadores import correr_optimizador

    filas = []
    t0 = time.perf_counter()
    for nombre_prob, cfg in problemas.items():
        prob = cfg["problema"]
        x0s = [np.random.default_rng(semilla_x0 + s).uniform(0, np.pi, prob.n_params)
               for s in range(n_semillas)]
        for nombre_cond, shots in condiciones.items():
            for opt in optimizadores:
                for s, x0 in enumerate(x0s):
                    r = correr_optimizador(opt, prob, x0, presupuesto=presupuesto, shots=shots,
                                           semilla=s)
                    m = metricas(prob.sim.probabilidades(r["x"]), cfg["E"], cfg["ref"])
                    filas.append(dict(problema=nombre_prob, condicion=nombre_cond, optimizador=opt,
                                      semilla=s, x=r["x"], **m, n_eval=r["n_eval"],
                                      traza=r["traza"], tiempo=r["tiempo"]))
    print(f"{len(filas)} ejecuciones en {time.perf_counter() - t0:.0f} s")
    return filas


def filtrar(filas, **criterios):
    return [f for f in filas if all(f[k] == v for k, v in criterios.items())]


def tabla_optimizadores(filas, umbral_exito=0.3):
    """Resumen por (problema, condición, optimizador): medianas, cuartiles y tasa de éxito."""
    claves = []
    for f in filas:
        k = (f["problema"], f["condicion"], f["optimizador"])
        if k not in claves:
            claves.append(k)
    tabla = []
    for prob_, cond, opt in claves:
        sub = filtrar(filas, problema=prob_, condicion=cond, optimizador=opt)
        r = np.array([f["r_factible"] for f in sub])
        pc = np.array([f["P_casi_optimo"] for f in sub])
        tabla.append(dict(problema=prob_, condicion=cond, optimizador=opt,
                          r_mediana=float(np.median(r)), r_q1=float(np.percentile(r, 25)),
                          r_q3=float(np.percentile(r, 75)), P_casi_mediana=float(np.median(pc)),
                          exito=float(np.mean(pc > umbral_exito)),
                          evals_mediana=float(np.median([f["n_eval"] for f in sub])),
                          tiempo_mediana=float(np.median([f["tiempo"] for f in sub]))))
    return tabla


def imprimir_tabla_optimizadores(tabla):
    print(f"{'Problema':<24}{'Condición':<15}{'Optimizador':<12}{'r mediana [Q1-Q3]':<22}"
          f"{'P(casi) med.':<14}{'éxito*':<8}{'evals':<7}")
    anterior = None
    for t in tabla:
        if anterior and t["problema"] != anterior:
            print()
        anterior = t["problema"]
        print(f"{t['problema']:<24}{t['condicion']:<15}{t['optimizador']:<12}"
              f"{t['r_mediana']:.2f} [{t['r_q1']:.2f}-{t['r_q3']:.2f}]{'':<6}"
              f"{t['P_casi_mediana']:<14.3f}{t['exito']:<8.0%}{t['evals_mediana']:<7.0f}")
    print("* éxito: fracción de arranques con P(casi óptimo) > 0,3")


def curva_mediana(trazas, rejilla):
    """Mediana entre ejecuciones del coste exacto en función de las evaluaciones gastadas."""
    curvas = []
    for t in trazas:
        idx = np.searchsorted(t[:, 0], rejilla, side="right") - 1
        curvas.append(t[np.clip(idx, 0, None), 1])
    return np.median(np.array(curvas), axis=0)


def mejor_ejecucion(filas, problema, condicion="exacto"):
    """La ejecución con menor <H>: lo que elegiría alguien que no conoce la solución."""
    return min(filtrar(filas, problema=problema, condicion=condicion), key=lambda f: f["E_esperada"])


# ---------------------------------------------------------------------------
# Cribado
# ---------------------------------------------------------------------------
def energias_cribado(dist, poli_caso, poli_datos, K, n, m_lista):
    """Energía (de datos, sin penalización) del mejor panel factible del top-M, para cada M."""
    salida = []
    for M in m_lista:
        c = cribado_top_m(dist, poli_caso, K, M, n)
        salida.append(energia_paneles(poli_datos, c["mejor_bits"])[0]
                      if c["mejor_bits"] is not None else np.nan)
    return salida


def cribado_agregado(filas, nombre_prob, problema, poli_caso, poli_datos, casi, K, m_lista,
                     shots=config.SHOTS, semilla=config.SEMILLA, condicion="exacto"):
    """Cribado sobre todas las ejecuciones de un problema (muestreo rápido de la distribución
    exacta). Devuelve (curvas de energía frente a M, M mínimo hasta un casi óptimo)."""
    rng = np.random.default_rng(semilla)
    curvas, m_min = [], []
    for fila in filtrar(filas, problema=nombre_prob, condicion=condicion):
        dist = muestrear_rapido(problema.sim.probabilidades(fila["x"]), shots, rng)
        curvas.append(energias_cribado(dist, poli_caso, poli_datos, K, problema.n, m_lista))
        m_min.append(M_minimo(dist, casi))
    return np.array(curvas), np.array(m_min, float)


def azar_mejor_de_M(E_datos, ref, m_lista, repeticiones=2000, semilla=config.SEMILLA):
    """Mediana de la mejor energía al elegir M paneles factibles al azar (sin reemplazo)."""
    E_fact = np.sort(E_datos[ref["factibles"]])
    rng = np.random.default_rng(semilla)
    return {M: float(np.median([E_fact[rng.choice(len(E_fact), M, replace=False)].min()
                                for _ in range(repeticiones)])) for M in m_lista}


def azar_M_hasta_casi(ref, casi, repeticiones=2000, semilla=config.SEMILLA + 1):
    """Nº de paneles factibles al azar (sin reemplazo) hasta encontrar un casi óptimo."""
    rng = np.random.default_rng(semilla)
    fact = np.flatnonzero(ref["factibles"])
    return np.array([np.flatnonzero(np.isin(rng.permutation(fact), casi))[0] + 1
                     for _ in range(repeticiones)])


def refinamiento_desde_todos(poli_datos, bits, ref, casi):
    """Búsqueda local desde cada panel factible: ¿qué fracción llega al óptimo / a un casi óptimo?"""
    casi = set(int(c) for c in casi)
    llega_opt, llega_casi, evals = [], [], []
    for b in np.flatnonzero(ref["factibles"]):
        rl = refinamiento_local(bits[b], poli_datos)
        llega_opt.append(bool(np.isclose(rl["E"], ref["E_min"])))
        llega_casi.append(bits_a_indice(rl["bits"]) in casi)
        evals.append(rl["n_eval"])
    p_casi = float(np.mean(llega_casi))
    return dict(n_puntos=len(llega_opt), frac_optimo=float(np.mean(llega_opt)), frac_casi=p_casi,
                evals_mediana=float(np.median(evals)),
                reinicios_99=int(np.ceil(np.log(0.01) / np.log(1 - p_casi))) if 0 < p_casi < 1 else 1)


# ---------------------------------------------------------------------------
# Configuraciones compartidas entre notebooks
# ---------------------------------------------------------------------------
def problemas_estandar(prob, p_xy=3, p_x=2):
    """Los dos QAOA de referencia: mixer XY + Dicke (sin penalización) y mixer X + penalización."""
    from .circuitos import MixerXY, estado_dicke
    from .qaoa import ProblemaQAOA

    return {
        f"XY + Dicke (p={p_xy})": dict(
            problema=ProblemaQAOA(prob.H_datos, p_xy, estado_inicial=estado_dicke(prob.N, prob.K),
                                  mixer=MixerXY.completo(prob.N)),
            E=prob.E_datos, ref=prob.REF_XY, poli=prob.poli_datos),
        f"X + penalización (p={p_x})": dict(
            problema=ProblemaQAOA(prob.H, p_x), E=prob.E_todas, ref=prob.REF, poli=prob.poli),
    }


def nombre_cache(base, prob, **extra):
    """Nombre de archivo de resultados que incluye los parámetros del problema."""
    pr = prob.parametros
    partes = [base, pr["version"], f"K{pr['K']}", f"lam{pr['lam']}", f"umb{pr['umbral']}"]
    partes += [f"{k}{v}" for k, v in extra.items()]
    return "_".join(str(p) for p in partes)


def ranking_por_combinaciones(poli, n, K, top=10):
    """Energía exacta de los C(n, K) paneles factibles (sin recorrer 2^n): sirve para n grande
    mientras C(n, K) sea manejable (p. ej. C(38, 4) = 73 815). Devuelve los `top` mejores."""
    from itertools import combinations

    paneles = np.array(list(combinations(range(n), K)))
    bits = np.zeros((len(paneles), n), dtype=np.int8)
    bits[np.arange(len(paneles))[:, None], paneles] = 1
    E = energia_paneles(poli, bits)
    orden = np.argsort(E)[:top]
    return [(tuple(int(i) for i in paneles[j]), float(E[j])) for j in orden], E


# ---------------------------------------------------------------------------
# Control del ruido de estimación por permutación de etiquetas
# ---------------------------------------------------------------------------
def coeficientes_nulos(X, y, n_perm=5, correccion=None, semilla=config.SEMILLA):
    """Coeficientes a, b, c calculados con etiquetas barajadas (sin señal real).

    Su distribución es el nivel de ruido de estimación: un coeficiente real comparable a ella
    no se distingue del azar. Devuelve {1: valores a, 2: valores b, 3: valores c}.
    """
    from .hamiltoniano import coeficientes_abc
    from .informacion import calcular_mi

    rng = np.random.default_rng(semilla)
    nulos = {1: [], 2: [], 3: []}
    for _ in range(n_perm):
        a, b, c = coeficientes_abc(calcular_mi(X, rng.permutation(y), correccion=correccion),
                                   X.shape[1])
        nulos[1] += list(a.values())
        nulos[2] += list(b.values())
        nulos[3] += list(c.values())
    return {k: np.array(v) for k, v in nulos.items()}


def seleccion_greedy_mi(X, y, K, correccion="miller-madow"):
    """Baseline clásico estándar: selección hacia delante maximizando I(X_S; Y) conjunta."""
    from .informacion import informacion_mutua

    S = []
    for _ in range(K):
        resto = [j for j in range(X.shape[1]) if j not in S]
        S.append(max(resto, key=lambda j: informacion_mutua(X[:, S + [j]], y, correccion)))
    return sorted(S)
