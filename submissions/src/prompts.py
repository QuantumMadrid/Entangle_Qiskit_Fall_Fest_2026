"""Compresión de prompts como selección de palabras (prototipo).

Cada palabra del prompt es una variable binaria (s_i = 1: se conserva). El objetivo es que el
prompt comprimido produzca la misma salida que el original, medido con la divergencia de
Kullback-Leibler entre las distribuciones del siguiente token:

    E(s) = KL( p(· | prompt completo) || p(· | prompt comprimido s) )   [bits]

Modelo: GPT-2 small en ONNX, ejecutado con onnxruntime (no requiere PyTorch). Es un modelo
pequeño y débil: sirve para estudiar el método, no como modelo objetivo realista.
"""
import json
import urllib.request
from itertools import combinations
from pathlib import Path

import numpy as np

from . import config

DIR_MODELO = config.RAIZ / "modelos" / "gpt2"
URLS_GPT2 = {
    # ONNX Model Zoo (GPT-2 small con cabeza de lenguaje) y vocabulario BPE original de GPT-2
    "gpt2-lm-head-10.onnx": "https://media.githubusercontent.com/media/onnx/models/main/validated/"
                            "text/machine_comprehension/gpt-2/model/gpt2-lm-head-10.onnx",
    "encoder.json": "https://raw.githubusercontent.com/rasbt/LLMs-from-scratch/main/ch02/"
                    "02_bonus_bytepair-encoder/gpt2_model/encoder.json",
    "vocab.bpe": "https://raw.githubusercontent.com/rasbt/LLMs-from-scratch/main/ch02/"
                 "02_bonus_bytepair-encoder/gpt2_model/vocab.bpe",
}
BOS = 50256  # <|endoftext|>, se antepone siempre para que el prompt vacío esté definido


def descargar_gpt2(destino=DIR_MODELO):
    """Descarga los tres archivos (~650 MB) si no están ya en `destino`."""
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    for nombre, url in URLS_GPT2.items():
        ruta = destino / nombre
        if not ruta.exists():
            print(f"Descargando {nombre} ...")
            urllib.request.urlretrieve(url, ruta)
    return destino


class ModeloLM:
    """GPT-2 en ONNX: distribución del siguiente token y log-probabilidades por token."""

    def __init__(self, directorio=DIR_MODELO):
        import onnxruntime as ort
        from tokenizers import ByteLevelBPETokenizer

        d = Path(directorio)
        self.tok = ByteLevelBPETokenizer(str(d / "encoder.json"), str(d / "vocab.bpe"))
        self.sesion = ort.InferenceSession(str(d / "gpt2-lm-head-10.onnx"),
                                           providers=["CPUExecutionProvider"])
        self.n_llamadas = 0

    def ids(self, texto):
        return [BOS] + (self.tok.encode(texto).ids if texto else [])

    def _logits(self, ids):
        self.n_llamadas += 1
        out = self.sesion.run(["output1"], {"input1": np.array([[ids]], dtype=np.int64)})[0]
        return out[0, 0].astype(np.float64)  # (longitud, vocabulario)

    def distribucion(self, texto):
        """p(siguiente token | texto)."""
        lg = self._logits(self.ids(texto))[-1]
        p = np.exp(lg - lg.max())
        return p / p.sum()

    def autoinformacion_palabras(self, palabras):
        """-log2 p de cada palabra dado lo anterior (suma sobre sus tokens), con UNA llamada.

        Es la puntuación de Selective Context / LLMLingua: las palabras predecibles aportan
        poca información y son las primeras candidatas a eliminarse.
        """
        trozos = [self.tok.encode(w if i == 0 else " " + w).ids for i, w in enumerate(palabras)]
        ids = [BOS] + [t for tr in trozos for t in tr]
        lg = self._logits(ids)
        logp = lg - lg.max(axis=1, keepdims=True)
        logp = logp - np.log(np.exp(logp).sum(axis=1, keepdims=True))
        info, pos = [], 1
        for tr in trozos:
            info.append(-sum(logp[pos - 1 + k, t] for k, t in enumerate(tr)) / np.log(2))
            pos += len(tr)
        return np.array(info)

    def top(self, p, k=5):
        idx = np.argsort(-p)[:k]
        return [(self.tok.decode([int(i)]), float(p[i])) for i in idx]


def kl_bits(p, q, eps=1e-12):
    return float(np.sum(p * (np.log2(p + eps) - np.log2(q + eps))))


def texto_de_mascara(palabras, mascara):
    """Palabras conservadas (bit i de `mascara` = palabra i), en su orden original."""
    return " ".join(w for i, w in enumerate(palabras) if (mascara >> i) & 1)


# ---------------------------------------------------------------------------
# Función objetivo con caché y recuento de llamadas al modelo
# ---------------------------------------------------------------------------
class ObjetivoCompresion:
    """E(máscara) = KL(p_completo || p_comprimido) en bits, con caché.

    `llamadas` cuenta las consultas al modelo distintas que se han hecho: es el coste real del
    método, porque con un modelo comercial cada consulta se paga.
    """

    def __init__(self, modelo, palabras):
        self.modelo, self.palabras, self.n = modelo, list(palabras), len(palabras)
        self.p_ref = modelo.distribucion(" ".join(palabras))
        self.respuesta = int(np.argmax(self.p_ref))
        self.cache = {}

    def evaluar(self, mascara):
        mascara = int(mascara)
        if mascara not in self.cache:
            q = self.modelo.distribucion(texto_de_mascara(self.palabras, mascara))
            self.cache[mascara] = (kl_bits(self.p_ref, q), float(q[self.respuesta]),
                                   int(np.argmax(q)) == self.respuesta)
        return self.cache[mascara]

    def __call__(self, mascara):
        return self.evaluar(mascara)[0]

    @property
    def llamadas(self):
        return len(self.cache)

    def todas(self):
        """Evalúa las 2^n máscaras. Devuelve arrays (KL, P(respuesta), misma respuesta)."""
        res = [self.evaluar(m) for m in range(2**self.n)]
        return tuple(np.array(c) for c in zip(*res))


# ---------------------------------------------------------------------------
# Estructura de interacciones de la función objetivo
# ---------------------------------------------------------------------------
def walsh(f):
    """Coeficientes de Walsh-Hadamard f(s) = sum_T fhat_T prod_{i∈T} (1 - 2 s_i)."""
    h = np.array(f, float).copy()
    n = int(np.log2(len(h)))
    for i in range(n):
        b = 1 << i
        for m in range(len(h)):
            if not m & b:
                a, c = h[m], h[m | b]
                h[m], h[m | b] = a + c, a - c
    return h / len(h)


def varianza_por_orden(f):
    """Fracción de la varianza de f explicada por las interacciones de cada orden |T|."""
    fh = walsh(f)
    n = int(np.log2(len(fh)))
    orden = np.array([bin(m).count("1") for m in range(len(fh))])
    var = np.array([np.sum(fh[orden == k] ** 2) for k in range(1, n + 1)])
    return var / var.sum()


def walsh_truncado_a_poli(f, orden_max=3):
    """Mejor aproximación (mínimos cuadrados sobre los 2^n estados) con interacciones de orden
    <= orden_max, convertida a polinomio binario {(i, j, ...): coef}."""
    fh = walsh(f)
    n = int(np.log2(len(fh)))
    poli = {}
    for m in range(len(fh)):
        T = [i for i in range(n) if (m >> i) & 1]
        if len(T) > orden_max or abs(fh[m]) < 1e-15:
            continue
        for r in range(len(T) + 1):  # prod (1 - 2 s_i) = sum_U (-2)^|U| prod_{i∈U} s_i
            for U in combinations(T, r):
                poli[U] = poli.get(U, 0.0) + fh[m] * (-2) ** r
    return poli


def ajuste_polinomico_factible(valores, n, K, orden_max=3):
    """Ajuste por mínimos cuadrados de un polinomio de orden <= orden_max usando SOLO paneles
    con K palabras. `valores`: dict {máscara: energía}. Devuelve (poli, nº de parámetros)."""
    monomios = [T for r in range(orden_max + 1) for T in combinations(range(n), r)]
    mascaras = list(valores)
    A = np.array([[float(all((m >> i) & 1 for i in T)) for T in monomios] for m in mascaras])
    coef, *_ = np.linalg.lstsq(A, np.array([valores[m] for m in mascaras]), rcond=None)
    return {T: c for T, c in zip(monomios, coef) if abs(c) > 1e-12}, len(monomios)


# ---------------------------------------------------------------------------
# Baselines clásicos
# ---------------------------------------------------------------------------
def mascara_de(indices):
    return int(sum(1 << i for i in indices))


def seleccion_autoinformacion(modelo, palabras, K):
    """Estilo Selective Context / LLMLingua: conservar las K palabras más informativas."""
    info = modelo.autoinformacion_palabras(palabras)
    return sorted(np.argsort(-info)[:K].tolist()), info


def greedy_borrado(objetivo, K):
    """Borrar, una a una, la palabra cuya eliminación menos aumenta la KL, hasta quedar K."""
    actual = list(range(objetivo.n))
    while len(actual) > K:
        actual.remove(min(actual, key=lambda i: objetivo(mascara_de([j for j in actual if j != i]))))
    return actual


def guardar_cache(objetivo, ruta):
    with open(ruta, "w") as fh:
        json.dump({"palabras": objetivo.palabras,
                   "cache": {str(k): v for k, v in objetivo.cache.items()}}, fh)


def cargar_cache(objetivo, ruta):
    ruta = Path(ruta)
    if ruta.exists():
        datos = json.load(open(ruta))
        if datos["palabras"] == objetivo.palabras:
            objetivo.cache.update({int(k): tuple(v) for k, v in datos["cache"].items()})
    return objetivo


class ContadorLlamadas:
    """Envuelve un objetivo y cuenta cuántos prompts DISTINTOS consulta un método concreto."""

    def __init__(self, objetivo):
        self.objetivo, self.n, self.vistos = objetivo, objetivo.n, set()

    def __call__(self, mascara):
        self.vistos.add(int(mascara))
        return self.objetivo(mascara)

    @property
    def llamadas(self):
        return len(self.vistos)


def refinamiento_local_funcion(mascara, f, n):
    """Búsqueda local por intercambios (conserva el nº de palabras) con una función objetivo
    arbitraria `f(máscara)`, p. ej. un ContadorLlamadas sobre el modelo real."""
    actual, E = int(mascara), f(mascara)
    while True:
        dentro = [i for i in range(n) if (actual >> i) & 1]
        fuera = [i for i in range(n) if not (actual >> i) & 1]
        vecinos = [actual ^ (1 << i) ^ (1 << j) for i in dentro for j in fuera]
        mejor = min(vecinos, key=f)
        if f(mejor) >= E - 1e-12:
            return actual, E
        actual, E = mejor, f(mejor)


# ---------------------------------------------------------------------------
# Evaluación por lotes (prompts con el mismo nº de tokens se evalúan juntos)
# ---------------------------------------------------------------------------
def distribuciones_lote(modelo, textos, lote=32):
    """p(siguiente token | texto) para una lista de textos, agrupando por longitud en tokens."""
    from collections import defaultdict

    ids = [modelo.ids(t) for t in textos]
    salida = [None] * len(textos)
    grupos = defaultdict(list)
    for k, s in enumerate(ids):
        grupos[len(s)].append(k)
    for idx in grupos.values():
        for i in range(0, len(idx), lote):
            parte = idx[i:i + lote]
            x = np.array([[ids[k]] for k in parte], dtype=np.int64)  # (lote, 1, longitud)
            lg = modelo.sesion.run(["output1"], {"input1": x})[0][:, 0, -1].astype(np.float64)
            modelo.n_llamadas += len(parte)
            p = np.exp(lg - lg.max(axis=1, keepdims=True))
            p /= p.sum(axis=1, keepdims=True)
            for k, fila in zip(parte, p):
                salida[k] = fila
    return salida


def evaluar_lote(objetivo, mascaras, lote=32):
    """Rellena la caché de `objetivo` para todas las `mascaras` que falten, por lotes."""
    faltan = [int(m) for m in mascaras if int(m) not in objetivo.cache]
    for i in range(0, len(faltan), 2048):
        parte = faltan[i:i + 2048]
        qs = distribuciones_lote(objetivo.modelo, [texto_de_mascara(objetivo.palabras, m) for m in parte], lote)
        for m, q in zip(parte, qs):
            objetivo.cache[m] = (kl_bits(objetivo.p_ref, q), float(q[objetivo.respuesta]),
                                 int(np.argmax(q)) == objetivo.respuesta)
    return objetivo
