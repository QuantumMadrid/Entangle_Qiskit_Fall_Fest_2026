# Pruebas con datos sintéticos (Arturo)

Scripts independientes: generan sus propios datos (XOR de los análisis 0, 1 y 2 con un 5 % de ruido,
1000 pacientes, 10 análisis binarios) y no usan `src/`.

- `prueba_conjunto.py`: HUBO + Random Forest frente a métodos *wrapper* que eligen panel y
  clasificador a la vez (exhaustivo sobre los 210 paneles y voraz hacia delante), con K = 4 y
  10 repartos 70/30.
- `prueba_K.py`: curva de AUC frente a K con HUBO + Random Forest (reutiliza `prueba_conjunto.py`).

Ejecutar desde esta carpeta: `python prueba_K.py`.
