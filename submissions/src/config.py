"""Rutas del proyecto y valores por defecto de todos los parámetros.

Los notebooks importan estos valores y pueden sobrescribirlos localmente; las funciones de `src`
reciben siempre los parámetros de forma explícita, así que no dependen de este módulo salvo
para los valores por defecto.
"""
from pathlib import Path

# --- Rutas ---
RAIZ = Path(__file__).resolve().parents[1]
DATA_DIR = RAIZ / "data"
RESULTS_DIR = RAIZ / "results"
FIG_DIR = RESULTS_DIR / "figuras"
TAB_DIR = RESULTS_DIR / "tablas"
EJEC_DIR = RESULTS_DIR / "ejecuciones"

ARCHIVO_CSV = "pacientes_ficticios_xor3_1000.csv"  # dataset del equipo (formato de Basics)
ARCHIVO_SINTETICO = "sintetico_xor3_1000.csv"       # se genera si falta el anterior

SEMILLA = 42

# --- Problema ---
K = 4                 # nº de variables a seleccionar
LAMBDA = 2.0          # penalización lambda*(sum s_i - K)^2, relativa al mayor coeficiente de datos
UMBRAL_BITS = 0.0     # se descartan coeficientes con |coef| < UMBRAL_BITS (en bits, antes de normalizar)
NORMALIZAR = True     # divide los coeficientes de datos por el mayor |coef|
VERSION_H = "basics"  # "basics" (sinergia) | "paper" (relevancia - redundancia + tripletas)
PESOS_PAPER = dict(w1=1.0, w2=0.5, w3=1.0)

# --- QAOA ---
P_BASE = 2
N_REINICIOS = 5
MAXITER = 300
SHOTS = 10_000
RHO = 0.25            # fracción de muestras de menor energía para las importancias (paper)
DELTA = 0.5           # umbral de importancia (paper)
TOL_CASI = 0.02       # "casi óptimo": a menos de este % del rango factible del óptimo

# --- Comparación de optimizadores ---
OPTIMIZADORES = ["COBYLA", "Powell", "SPSA", "QNSPSA"]
PRESUPUESTO = 600     # evaluaciones de circuito por ejecución
N_SEMILLAS_OPT = 8
SHOTS_OPT = 1000

for _d in (DATA_DIR, FIG_DIR, TAB_DIR, EJEC_DIR):
    _d.mkdir(parents=True, exist_ok=True)
