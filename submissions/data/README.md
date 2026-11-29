# Datos

| Archivo | Qué es | Origen | Lo usan |
|---|---|---|---|
| `dataset-uci.csv` | Dataset **Gallstone** original: 319 pacientes, 38 variables (demográficas, bioimpedancia y laboratorio) y el diagnóstico (`Gallstone Status`) en la **primera** columna. | UCI Machine Learning Repository (ver abajo). Licencia CC BY 4.0. | 07, 08, 10, 11 |
| `gallstone_discreta.csv` | El mismo dataset con las 38 variables discretizadas (categóricas, «ceros + mediana» o terciles), diagnóstico en la primera columna. | Derivado de `dataset-uci.csv` con `src/gallstone.py` (idéntico al que genera el notebook 07). | 05, 09 |
| `pacientes_ficticios_xor3_1000.csv` | Dataset sintético del equipo: 1000 pacientes, 10 análisis binarios; el diagnóstico es la XOR de los análisis 0, 1 y 2 con ≈ 4 % de etiquetas invertidas. | Generado por el equipo (no son pacientes reales). | 01–04, 12 |
| `sintetico_xor3_1000.csv` | Versión equivalente generada con `src/datos.py` (semilla 42). Solo se usa si falta el anterior. | Generado. | — |
| `toy_features.csv` | 8 variables continuas de juguete (informativas, redundantes, XOR y ruido). | Lo genera el notebook 13. | 13 |

Formato de los CSV de 10 análisis: cabecera; primera columna, identificador del paciente;
columnas intermedias, indicadores binarios; última columna, diagnóstico binario.

## Fuente del dataset real

Esen, I., Arslan, H., Aktürk, S., Gülşen, M., Kültekin, N. y Özdemir, O. (2024). *Gallstone*
[Dataset]. UCI Machine Learning Repository. https://doi.org/10.1097/md.0000000000037258 ·
https://archive.ics.uci.edu/dataset/1150/gallstone-1

Artículo de presentación: Esen, I. et al. (2024). *Early prediction of gallstone disease with a
machine learning-based method from bioimpedance and laboratory data*. Medicine.

Datos de 319 personas del ambulatorio de Medicina Interna del hospital VM Medical Park de Ankara
(junio de 2022 a junio de 2023), 161 de ellas con cálculos biliares; con aprobación ética del
comité del Ankara City Hospital (E2-23-4632). Sin valores ausentes.
