"""Estilo común y figuras del proyecto. Cada función devuelve la figura y, si se da `nombre`,
la guarda en results/figuras/<nombre>.png."""
import matplotlib.pyplot as plt
import numpy as np

from . import config
from .experimentos import curva_mediana, filtrar

# Paleta categórica en orden fijo (validada para daltonismo) y gris para referencias
AZUL, NARANJA, VERDE_AGUA, AMARILLO = "#257de0", "#f47230", "#00b894", "#f2a600"
GRIS, TINTA = "#666666", "#191919"
CATEGORICOS = [AZUL, NARANJA, VERDE_AGUA, AMARILLO]


def aplicar_estilo():
    plt.rcParams.update({
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": GRIS, "axes.labelcolor": TINTA,
        "xtick.color": GRIS, "ytick.color": GRIS,
        "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.8,
        "lines.linewidth": 2, "figure.dpi": 110,
    })


def guardar_figura(fig, nombre):
    if nombre:
        fig.savefig(config.FIG_DIR / f"{nombre}.png", dpi=150, bbox_inches="tight")
    return fig


def _linea_optimo(ax, E_min, x_texto):
    ax.axhline(E_min, color=GRIS, ls="--", lw=1)
    ax.annotate("óptimo", (x_texto, E_min), ha="right", va="bottom", color=GRIS, fontsize=9)


def fig_convergencia(historia, E_min, titulo, nombre=None):
    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.plot(historia, color=AZUL)
    _linea_optimo(ax, E_min, len(historia) * 0.98)
    ax.set_xlabel("Evaluación del optimizador (mejor arranque)")
    ax.set_ylabel(r"$\langle H \rangle$")
    ax.set_title(titulo, loc="left")
    fig.tight_layout()
    return guardar_figura(fig, nombre)


def fig_importancias(series, delta, titulo, nombre=None):
    """series: lista de (etiqueta, vector de importancias)."""
    fig, ax = plt.subplots(figsize=(7.5, 3.3))
    n = len(series[0][1])
    ancho = 0.8 / len(series)
    for k, (etiqueta, imp) in enumerate(series):
        desplaz = (k - (len(series) - 1) / 2) * ancho
        ax.bar(np.arange(n) + desplaz, imp, width=ancho * 0.95, color=CATEGORICOS[k], label=etiqueta)
    ax.axhline(delta, color=GRIS, ls="--", lw=1)
    ax.annotate(f"δ = {delta}", (n - 0.5, delta), ha="right", va="bottom", color=GRIS, fontsize=9)
    ax.set_xticks(range(n))
    ax.set_xlabel("Variable")
    ax.set_ylabel(r"Importancia $I_i$")
    ax.set_ylim(0, 1.05)
    ax.set_title(titulo, loc="left")
    if len(series) > 1:
        ax.legend(frameon=False, loc="upper right")
    fig.tight_layout()
    return guardar_figura(fig, nombre)


def fig_barrido_p(p_lista, series, claves=("P_casi_optimo", "P_factible", "r_factible"),
                  titulos=("P(casi óptimo)", "P(factible)", "r entre factibles"), nombre=None):
    """series: dict {etiqueta: lista de dicts de métricas (una por p)}."""
    fig, axs = plt.subplots(1, len(claves), figsize=(3.7 * len(claves), 3.3))
    axs = np.atleast_1d(axs)
    marcas = ["o", "s", "^", "D"]
    for ax, clave, titulo in zip(axs, claves, titulos):
        for k, (etiqueta, filas) in enumerate(series.items()):
            ax.plot(p_lista, [m[clave] for m in filas], marker=marcas[k], ms=7,
                    color=CATEGORICOS[k], label=etiqueta)
        ax.set_xticks(p_lista)
        ax.set_xlabel("Profundidad p")
        ax.set_ylim(0, 1.05)
        ax.set_title(titulo, loc="left")
    if len(series) > 1:
        axs[0].legend(frameon=False, loc="upper left")
    fig.tight_layout()
    return guardar_figura(fig, nombre)


def fig_barrido_lambda(filas, p, nombre=None):
    lambdas = [f["lam"] for f in filas]
    fig, ax = plt.subplots(figsize=(7, 3.4))
    ax.plot(lambdas, [f["P_factible"] for f in filas], marker="o", ms=7, color=AZUL, label="P(factible)")
    ax.plot(lambdas, [f["P_casi_optimo"] for f in filas], marker="s", ms=7, color=NARANJA,
            label="P(casi óptimo)")
    infact = [f["lam"] for f in filas if not f["optimo_factible"]]
    if infact:
        ax.axvspan(min(lambdas) * 0.8, max(infact) * 1.15, color="#e6e6e6", alpha=0.6, lw=0)
        ax.annotate("mínimo de H\nno factible", (min(lambdas) * 0.85, 0.95), fontsize=9,
                    color=GRIS, va="top")
    ax.set_xscale("log")
    ax.set_xlabel(r"Penalización $\lambda$")
    ax.set_ylim(0, 1.05)
    ax.set_title(f"Efecto de la penalización (mixer X, p = {p})", loc="left")
    ax.legend(frameon=False, loc="center right")
    fig.tight_layout()
    return guardar_figura(fig, nombre)


def fig_optimizadores_dispersion(filas, problemas, condiciones, optimizadores, presupuesto,
                                 nombre=None):
    colores = dict(zip(optimizadores, CATEGORICOS))
    fig, axs = plt.subplots(1, len(problemas), figsize=(6 * len(problemas), 3.8), sharey=True)
    axs = np.atleast_1d(axs)
    for ax, nombre_prob in zip(axs, problemas):
        for j, nombre_cond in enumerate(condiciones):
            for i, opt in enumerate(optimizadores):
                vals = [f["r_factible"] for f in filtrar(filas, problema=nombre_prob,
                                                         condicion=nombre_cond, optimizador=opt)]
                xpos = j * (len(optimizadores) + 1) + i
                jitter = np.random.default_rng(i + 10 * j).uniform(-0.15, 0.15, len(vals))
                ax.scatter(xpos + jitter, vals, s=28, color=colores[opt], alpha=0.75, lw=0,
                           label=opt if j == 0 else None)
                ax.hlines(np.median(vals), xpos - 0.3, xpos + 0.3, color=TINTA, lw=2)
        ax.set_xticks([(len(optimizadores) - 1) / 2 + j * (len(optimizadores) + 1)
                       for j in range(len(condiciones))])
        ax.set_xticklabels(list(condiciones))
        ax.set_title(nombre_prob, loc="left")
        ax.set_ylim(0, 1.0)
    axs[0].set_ylabel("r entre factibles (punto final)")
    axs[0].legend(frameon=False, loc="upper right", ncol=2)
    fig.suptitle(f"Cada punto es un arranque; la barra negra es la mediana "
                 f"(presupuesto: {presupuesto} evaluaciones de circuito)", x=0.01, ha="left",
                 fontsize=10, color=GRIS)
    fig.tight_layout()
    return guardar_figura(fig, nombre)


def fig_optimizadores_convergencia(filas, nombre_prob, condiciones, optimizadores, escala, E_min,
                                   presupuesto, nombre=None):
    colores = dict(zip(optimizadores, CATEGORICOS))
    rejilla = np.arange(0, presupuesto + 1)
    fig, axs = plt.subplots(1, len(condiciones), figsize=(6 * len(condiciones), 3.6), sharey=True)
    axs = np.atleast_1d(axs)
    for ax, nombre_cond in zip(axs, condiciones):
        for opt in optimizadores:
            trazas = [f["traza"] for f in filtrar(filas, problema=nombre_prob,
                                                  condicion=nombre_cond, optimizador=opt)]
            ax.plot(rejilla, curva_mediana(trazas, rejilla) * escala, color=colores[opt], label=opt)
        _linea_optimo(ax, E_min, presupuesto)
        ax.set_title(f"{nombre_prob}, {nombre_cond}", loc="left")
        ax.set_xlabel("Evaluaciones de circuito")
    axs[0].set_ylabel(r"$\langle H\rangle$ exacto (mediana)")
    axs[0].legend(frameon=False, loc="lower center", ncol=2)
    fig.tight_layout()
    return guardar_figura(fig, nombre)


def fig_cribado(m_lista, agregado, azar, E_min, shots, nombre=None):
    """agregado: dict {etiqueta: (curvas, m_min)}; azar: dict {M: energía mediana}."""
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    for k, (etiqueta, (curvas, _)) in enumerate(agregado.items()):
        color = CATEGORICOS[k]
        ax.fill_between(m_lista, np.nanpercentile(curvas, 25, axis=0),
                        np.nanpercentile(curvas, 75, axis=0), color=color, alpha=0.15, lw=0)
        ax.plot(m_lista, np.nanmedian(curvas, axis=0), marker="os"[k % 2], ms=7, color=color,
                label=f"QAOA {etiqueta}")
    ax.plot(m_lista, [azar[M] for M in m_lista], marker="^", ms=7, color=GRIS,
            label="M paneles factibles al azar")
    _linea_optimo(ax, E_min, m_lista[-1])
    ax.set_xscale("log")
    ax.set_xlabel("Candidatos examinados M (los más medidos)")
    ax.set_ylabel("Energía del mejor panel factible")
    ax.set_title(f"Cribado top-M: mediana y rango intercuartílico ({shots} disparos)",
                 loc="left", fontsize=10)
    ax.legend(frameon=False, loc="center left")
    fig.tight_layout()
    return guardar_figura(fig, nombre)
