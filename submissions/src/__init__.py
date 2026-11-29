"""Selección de variables diagnósticas con QAOA sobre un Hamiltoniano HUBO.

Módulos, en el orden en que se usan:

- config        rutas y parámetros por defecto
- datos         carga del CSV o generación del dataset sintético XOR3
- informacion   entropía e información mutua
- hamiltoniano  coeficientes HUBO, penalización, polinomio -> SparsePauliOp, energías
- referencia    óptimo exacto por fuerza bruta y utilidades de paneles
- circuitos     mixers (X, XY), estado de Dicke, reescalado, rampa de parámetros
- simulador     simulación exacta y rápida para Hamiltonianos diagonales
- qaoa          ProblemaQAOA, ejecutar_qaoa, probabilidades, muestreo, verificación
- metricas      P(óptimo), P(casi óptimo), P(factible), r, importancias del paper
- optimizadores COBYLA, Powell, SPSA, QNSPSA con contabilidad de circuitos
- cribado       top-M + evaluación exacta + refinamiento local
- experimentos  barridos, comparación de optimizadores, cribado agregado
- graficos      estilo y figuras (se guardan en results/figuras)
- resultados    guardado/carga en results/ (pickle y CSV)
- pipeline      preparar_problema(): todo lo anterior en una llamada
- prompts       extensión exploratoria a compresión de prompts (notebook 06)
- hardware      instancias para IBM, transpilación, recursos, conexión con alternativa local
- cribado_variables  cribado del equipo a 15 variables y mapeo cúbit -> variable original
- gallstone     dataset real de cálculos biliares: carga, discretización, HUBO del equipo
- penalizacion  cota exacta de la penalización λ y QAOA de referencia en numpy (notebook 07)
- clasificador  validación clínica del panel (notebook 08)
- vqe           VQE con real_amplitudes y de peso fijo, SPSA/QNSPSA con CVaR (notebooks 10 y 11)
- clasicos      métodos clásicos: voraz, recocido, ramificación y acotación, selección (notebook 12)
- dcqo          DCQO contradiabático, exploratorio (notebook 13)
"""
