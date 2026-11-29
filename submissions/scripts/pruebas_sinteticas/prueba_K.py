"""¿Cuántos análisis hacen falta? Curva AUC frente a K con HUBO + Random Forest.
Datos SINTÉTICOS (XOR de los análisis 0,1,2 con 5 % de ruido). Reutiliza prueba_conjunto.py."""
import numpy as np
from sklearn.model_selection import StratifiedShuffleSplit
from sklearn.metrics import roc_auc_score
from prueba_conjunto import seleccion_hubo, rf

rng = np.random.default_rng(1)
X = rng.integers(0, 2, size=(1000, 10))
y = X[:, 0] ^ X[:, 1] ^ X[:, 2]
y = np.where(rng.random(1000) < 0.05, 1 - y, y)

sss = StratifiedShuffleSplit(n_splits=10, test_size=0.3, random_state=0)
print(f"{'K':>2s}  {'AUC prueba':>15s}  paneles elegidos (primeros 3 repartos)")
for K in range(1, 7):
    aucs, pan = [], []
    for tr, te in sss.split(X, y):
        S = list(seleccion_hubo(X[tr], y[tr], K))
        m = rf().fit(X[tr][:, S], y[tr])
        aucs.append(roc_auc_score(y[te], m.predict_proba(X[te][:, S])[:, 1]))
        pan.append(tuple(S))
    print(f"{K:>2d}  {np.mean(aucs):.3f} ± {np.std(aucs):.3f}  {pan[:3]}")
