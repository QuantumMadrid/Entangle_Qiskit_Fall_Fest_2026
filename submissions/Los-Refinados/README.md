# Los Refinados · Reto Moeve × Classiq: planificación de una refinería

**Equipo:** Los Refinados · **Reto:** Moeve × Classiq, *Refinery Planning* · **Diapositivas:** [slides.pdf](slides.pdf)

> **+1,6 M€ al mes con un 18 % menos de qubits.**
> En un ordenador cuántico la pregunta no es cuántos qubits usas, sino cuáles.

## La idea en 30 segundos

Planificar la refinería es una cadena de decisiones: qué crudos comprar, a qué temperatura destilarlos, cuánto
desulfurar el diésel (HDS) y cómo repartirlo entre productos. Pasar todas esas decisiones a bits, como propone el
reto, ya pierde un **8,7 %** del margen antes de ejecutar ningún algoritmo.

Nosotros **partimos la refinería por el tanque de mezcla**: todo lo que pasa después del tanque depende solo de tres
números (masa, azufre y cetano) y tiene una **fórmula exacta**, 67 veces más rápida que el optimizador oficial y con
0 errores. Así, cada variable va a su sitio:

| Variable | Dónde se decide |
|---|---|
| Importación | regla analítica (siempre al tope) |
| Reparto Premium / Standard | fórmula exacta |
| Severidad del HDS (continua) | búsqueda clásica en una dimensión |
| Crudos, temperaturas y destiladora | **qubits** (QAOA y Grover en Classiq) |

## Resultados

Error de **discretización** (lo que pierde la codificación) y error de **optimización** (lo que pierde el algoritmo)
siempre por separado. En todas nuestras ejecuciones el error de optimización es **0 %**.

| Nivel | Método | Qubits | Pérdida frente al óptimo continuo |
|---|---|---|---|
| 1 · `easy` | QAOA en Classiq | 14 | 12 % (todo de la codificación; 26× más probable que el azar) |
| 2 · `intermediate` | Vía 2a, Grover / Dürr-Høyer | 15 | 9,8 % |
| 2 · `intermediate` | Vía 2b oficial, QAOA + LP | 11 | 8,7 % |
| 2 · `intermediate` | **Vía 2b con la fórmula, QAOA** | **9** | **1,6 %** (+7,8 % de margen) |
| 3a · `full_on` | Codificaciones del reto | 16 / 22 | 5,5 % / 13,9 % |
| 3a · `full_on` | **Nuestra formulación** | **14** | **1,1 %** (−80 % de pérdida) |

- **Hallazgo:** el 82 % de la pérdida venía de la severidad del HDS. Su mejor valor (≈ 0,68) no estaba en la rejilla {0; 0,5; 1}.
- **Grover** necesita un 98,8 % menos de consultas que buscar al azar, pero cada consulta cuesta unas 40.000 puertas.
- **Clásico frente a cuántico, con honestidad:** a este tamaño lo clásico es más rápido (0,3 s frente a ~75 min en el
  simulador). Nuestra aportación es la formulación: menos qubits, mucha menos pérdida y una parte (el estado del tanque)
  que ya se calcula dentro del circuito.

## Estructura

```
Los-Refinados/
├── slides.pdf            presentación
├── refinery.py, data/    modelo y datos oficiales del reto
├── Level_0/              referencias clásicas: enumeración, óptimo continuo, heurísticas
├── Level_1/              QAOA (1 y 2 fases), Grover y comparativa en la instancia easy
├── Level_2/              dos cuadernos: vía 2a (Grover) y vía 2b (fórmula + QAOA), con library/ compartida
└── Level_3/              3a: planta grande (3 crudos, 14 qubits)
```

Cada nivel tiene su propio `README.md`, explicado desde cero.

## Cómo ejecutarlo

```bash
pip install classiq numpy scipy pandas matplotlib
```

Los cuadernos cargan las ejecuciones de Classiq guardadas en `results/cache/`, así que reproducen todas las tablas
en segundos. Con `RUN_CLASSIQ = True` vuelven a sintetizar y ejecutar los circuitos en Classiq (necesita cuenta).

## Créditos, código de terceros e IA

- `refinery.py` y `data/` son el modelo y los datos oficiales del reto Moeve × Classiq (caso ficticio *Refinery Horizon*).
- Circuitos sintetizados y ejecutados con el SDK de [Classiq](https://www.classiq.io/).
- Hemos usado asistentes de IA (Claude Code) para escribir código, documentación y la presentación.
- Licencia: Apache-2.0, según las bases del evento.
