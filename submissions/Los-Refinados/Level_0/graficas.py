"""Level 0 · Gráficas para el README y la presentación (results/fig*.png).

Requiere haber ejecutado antes parte_a, parte_b y parte_c.
Ejecutar desde la carpeta Level_0:  py graficas.py
"""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import RESULTS

# Paleta (validada: los 3 primeros huecos categóricos pasan CVD en todos los pares)
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE, AQUA, GRAY = "#2a78d6", "#eb6834", "#1baf7a", "#a3a29c"
SEQ = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "font.size": 11,
    "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "legend.frameon": False, "lines.linewidth": 2,
})
DPI = 160


def es(v):
    """Formato español: 16.892"""
    return f"{v:,.0f}".replace(",", ".")


cont = pd.read_csv(RESULTS / "resumen_continuo.csv")
heur = pd.read_csv(RESULTS / "heuristicas.csv")
curves = json.load(open(RESULTS / "curvas_exito.json", encoding="utf-8"))
slopes = json.load(open(RESULTS / "pendientes.json", encoding="utf-8"))
enum14 = pd.read_csv(RESULTS / "enumeracion_N2_14.csv", dtype={"bits": str})
METHODS = [("Enumeración (orden aleatorio)", GRAY), ("Búsqueda aleatoria", ORANGE),
           ("Simulated annealing", BLUE)]

# --- Fig 1: los tres escalones y el gap de discretización ------------------------
fig, ax = plt.subplots(figsize=(8, 3.4))
labels = ["Discreto\n(14 bits)", "Mixed-integer\n(8 bits + LP)", "Continuo\n(todo libre)"]
vals = cont.margen_keur.values
colors = [BLUE, AQUA, ORANGE]
bars = ax.barh(labels[::-1], vals[::-1], color=colors[::-1], height=0.55, edgecolor=SURFACE, linewidth=2)
for b, v, g in zip(bars, vals[::-1], cont.gap_vs_continuo_pct.values[::-1]):
    txt = f"{es(v)} kEUR" + (f"   (−{g:.1f} % vs continuo)" if g > 0.01 else "   (cota superior)")
    ax.text(v + 150, b.get_y() + b.get_height() / 2, txt, va="center", color=INK, fontsize=10)
ax.set_xlim(0, vals.max() * 1.42)
ax.set_xlabel("Margen del plan óptimo (kEUR por 30 días)")
ax.set_title("Cuánto se pierde por discretizar: 12 % de gap")
ax.grid(axis="y", visible=False)
fig.tight_layout()
fig.savefig(RESULTS / "fig1_escalones.png", dpi=DPI)

# --- Fig 2: curvas de éxito en N = 2^14 -----------------------------------------
fig, ax = plt.subplots(figsize=(8, 4.4))
c = curves["N=2^14"]
for name, col in METHODS:
    ax.plot(c["budgets"], c[name], color=col, label=name)
    q = heur[(heur["size"] == "N=2^14") & (heur.method == name)].q90_evals.iloc[0]
    ax.plot([q], [0.9], "o", color=col, markersize=8, markeredgecolor=SURFACE, markeredgewidth=2)
    off = {"Simulated annealing": (0, 10), "Enumeración (orden aleatorio)": (-8, -18),
           "Búsqueda aleatoria": (8, -18)}[name]
    ax.annotate(es(q), (q, 0.9), xytext=off, textcoords="offset points",
                ha="right" if off[0] < 0 else ("left" if off[0] > 0 else "center"), color=INK, fontsize=10)
ax.axhline(0.9, color=INK2, linewidth=1, linestyle=(0, (4, 3)))
ax.text(1.3, 0.92, "objetivo: 90 %", color=INK2, fontsize=9)
ax.axvline(16384, color=GRID, linewidth=1.5)
ax.text(16384 * 1.08, 0.05, "N = 16.384\n(todos los planes)", color=INK2, fontsize=9)
ax.set_xscale("log")
ax.set_ylim(0, 1.05)
ax.set_xlabel("Evaluaciones de planes (escala logarítmica)")
ax.set_ylabel("Probabilidad de haber\nencontrado el óptimo")
ax.set_title("¿Cuántas evaluaciones hacen falta? (N = 2¹⁴, 300–2000 ejecuciones)")
ax.legend(loc="center left", bbox_to_anchor=(0.0, 0.55))
fig.tight_layout()
fig.savefig(RESULTS / "fig2_curvas_exito.png", dpi=DPI)

# --- Fig 3: escalado log-log -----------------------------------------------------
fig, ax = plt.subplots(figsize=(8, 4.8))
Ns = np.array(sorted(heur.N.unique()))
for name, col in METHODS:
    d = heur[heur.method == name].sort_values("N")
    ax.plot(d.N, d.q90_evals, "-o", color=col, markersize=8, markeredgecolor=SURFACE,
            markeredgewidth=2, label=f"{name}  (pendiente {slopes[name]:.2f})")
ref = (np.pi / 4) * np.sqrt(Ns)
ax.plot(Ns, ref, color=INK2, linewidth=1.5, linestyle=(0, (4, 3)),
        label="(π/4)·√N  referencia teórica de Grover (no medida aún)")
ax.set_xscale("log", base=2)
ax.set_yscale("log")
ax.set_xticks(Ns, [r"$2^{10}$", r"$2^{12}$", r"$2^{14}$"])
ax.set_xlabel("Tamaño del espacio de búsqueda N (nº de planes)")
ax.set_ylabel("Evaluaciones para 90 % de éxito")
ax.set_title("Escalado: consultas ∝ N^pendiente")
ax.legend(loc="upper left", fontsize=9)
fig.tight_layout()
fig.savefig(RESULTS / "fig3_escalado.png", dpi=DPI)

# --- Fig 4: paisaje de márgenes -----------------------------------------------------
fig, ax = plt.subplots(figsize=(8, 4.2))
binsz = np.linspace(enum14.margin_keur.min(), enum14.margin_keur.max(), 70)
ax.hist(enum14[~enum14.feasible].margin_keur, bins=binsz, color=GRAY, label="Infactibles (13.200)",
        edgecolor=SURFACE, linewidth=0.6)
ax.hist(enum14[enum14.feasible].margin_keur, bins=binsz, color=BLUE, label="Factibles (3.184)",
        edgecolor=SURFACE, linewidth=0.6)
ax.set_ylim(0, 480)
n0 = int((enum14.margin_keur.abs() < 300).sum())
ax.annotate(f"{es(n0)} planes casi sin crudo\n(margen ≈ 0, barra recortada)", (0, 470), xytext=(1500, 440),
            color=INK2, fontsize=9, va="top", arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
for v, col, lab, dy in [(vals[0], BLUE, "óptimo discreto\n16.892", 0.93), (vals[2], ORANGE, "óptimo continuo\n19.196", 0.70)]:
    ax.axvline(v, color=col, linewidth=1.5, linestyle=(0, (4, 3)))
    ax.text(v + 300, ax.get_ylim()[1] * dy, lab, color=INK, fontsize=9, va="top")
ax.set_xlabel("Margen del plan (kEUR), sin mirar si cumple las especificaciones")
ax.set_ylabel("Nº de planes")
ax.set_title("Los 16.384 planes: los más rentables incumplen las especificaciones")
ax.legend(loc="upper right")
fig.tight_layout()
fig.savefig(RESULTS / "fig4_paisaje.png", dpi=DPI)

# --- Fig 5: mapa de calor crudo A × crudo C -----------------------------------------
from matplotlib.colors import ListedColormap

enum14["lvA"] = enum14.bits.str[0:2].apply(lambda b: int(b, 2))
enum14["lvC"] = enum14.bits.str[2:4].apply(lambda b: int(b, 2))
best = enum14[enum14.feasible].groupby(["lvC", "lvA"]).margin_keur.max().unstack()
best = best.reindex(index=range(4), columns=range(4))
fig, ax = plt.subplots(figsize=(6.4, 5))
im = ax.imshow(best.values, cmap=ListedColormap(SEQ), origin="lower", aspect="auto")
for i in range(4):
    for j in range(4):
        v = best.values[i, j]
        if np.isnan(v):
            ax.text(j, i, "sin plan\nfactible", ha="center", va="center", color=INK2, fontsize=8)
        else:
            dark = v > np.nanpercentile(best.values, 60)
            star = " ★" if abs(v - vals[0]) < 0.01 else ""
            ax.text(j, i, f"{es(v)}{star}", ha="center", va="center", fontsize=9,
                    color=SURFACE if dark else INK, fontweight="bold" if star else "normal")
ax.set_xticks(range(4), ["0", "60", "120", "180"])
ax.set_yticks(range(4), ["0", "80", "160", "240"])
ax.set_xlabel("Crudo A comprado (kt)")
ax.set_ylabel("Crudo C comprado (kt)")
ax.grid(False)
ax.set_title("Mejor margen factible (kEUR) por compra de crudos")
cb = fig.colorbar(im, ax=ax, shrink=0.85)
cb.set_label("kEUR", color=INK2)
cb.outline.set_visible(False)
fig.tight_layout()
fig.savefig(RESULTS / "fig5_mapa_crudos.png", dpi=DPI)

print("Gráficas guardadas en", RESULTS)
