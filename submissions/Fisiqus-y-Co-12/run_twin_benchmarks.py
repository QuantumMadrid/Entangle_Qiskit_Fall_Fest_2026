import ast,json,time,math
from pathlib import Path
import numpy as np,pandas as pd
from scipy.optimize import minimize
root=Path(__file__).resolve().parent;out=root/'benchmark_completion';out.mkdir(exist_ok=True)
n=json.loads((root/'evidence/easy_qaoa_benchmark.ipynb').read_text())
s=next(''.join(c['source']) for c in n['cells'] if 'class EasyProblem:' in ''.join(c['source']))
# Load the existing classical encoding without importing the unavailable repository module.
from functools import reduce
from operator import and_,or_
from sympy import And,Not,Or,SOPform,false,symbols,true
ns=globals();tree=ast.parse(s)
for node in tree.body:
 if isinstance(node,(ast.FunctionDef,ast.ClassDef)) and node.name in ['expand_bits','levels','process_quantities','margin','_cubes','_predicate','EasyProblem']:
  exec(compile(ast.Module(body=[node],type_ignores=[]),'existing_easy_encoding','exec'),ns)
RUNS=100;BUDGET=1000000;TRAIN=100;FINAL=1000;EVALS=12
allrows=[];histrows=[]
def mix(psi,beta,n):
 c,s=np.cos(beta/2),-1j*np.sin(beta/2)
 for j in range(n):
  a=psi.reshape(2**j,2,-1)
  psi=np.stack([c*a[:,0]+s*a[:,1],s*a[:,0]+c*a[:,1]],axis=1).reshape(-1)
 return psi
for bits in [10,12,14]:
 problem=object.__new__(EasyProblem);problem.n=bits;problem.build_constraints()
 states=np.array([[int(b) for b in f'{i:014b}'] for i in range(2**14)],dtype=np.int8)[::2**(14-bits)]
 feasible=np.array([bool(problem.feasible(x.tolist())) for x in states])
 margins=np.array([margin(levels(x.tolist())) for x in states])
 optimum=margins[feasible].max();optimal=feasible&np.isclose(margins,optimum,rtol=0,atol=1e-7)
 assert feasible.sum()=={10:115,12:460,14:3184}[bits]
 assert np.isclose(optimum,{10:15778,12:15778,14:16892.3333333333}[bits])
 reward=np.where(feasible,(margins+50000)/100000,0.)
 np.savez_compressed(out/f'easy_{bits}_reference.npz',margin=margins,feasible=feasible,reward=reward,optimal=optimal)
 for p in [1,2]:
  start=time.perf_counter()
  def probabilities(params):
   psi=np.full(2**bits,2**(-bits/2),complex)
   for layer in range(p):psi=mix(psi*np.exp(1j*params[layer]*reward),params[p+layer],bits)
   pr=abs(psi)**2;return pr/pr.sum()
  for seed in range(RUNS):
   rng=np.random.default_rng(seed);spent=0;hit=None;history=[]
   def evaluate(theta):
    global spent,hit
    pr=probabilities(theta);sample=rng.choice(len(pr),TRAIN,p=pr)
    spent+=TRAIN
    if hit is None and optimal[sample].any():hit=spent
    cost=-reward[sample].mean();history.append((cost,np.array(theta).copy()))
    return cost
   initial=np.r_[rng.uniform(0,2*np.pi,p),rng.uniform(0,np.pi,p)]
   minimize(evaluate,initial,method='COBYLA',options={'maxiter':EVALS,'rhobeg':.8,'tol':.03})
   params=min(history,key=lambda v:v[0])[1];pr=probabilities(params)
   actualtraining=spent
   f=rng.choice(len(pr),FINAL,p=pr);spent+=FINAL
   if hit is None and optimal[f].any():hit=spent
   # Parameters are now fixed. Geometric waiting has exactly the distribution
   # of independent Born measurements of the optimal-state event. It is used
   # only by this ideal-simulator measurement harness, never by the optimizer.
   if hit is None:
    target_probability=float(pr[optimal].sum())
    remaining=BUDGET-spent
    waiting=int(rng.geometric(target_probability)) if target_probability>0 else BUDGET+1
    if waiting<=remaining:hit=spent+min(math.ceil(waiting/FINAL)*FINAL,remaining)
   spent=BUDGET
   good=f[feasible[f]]
   allrows.append({'n':bits,'N':2**bits,'p':p,'seed':seed,'source':'exact statevector twin','max_budget':BUDGET,
    'training_shots':actualtraining,'training_evaluations':len(history),'first_success_batch_end':hit,
    'final_sample_shots':len(f),'final_P_feasible':float(feasible[f].mean()),'final_P_optimal':float(optimal[f].mean()),
    'final_best_margin':float(margins[good].max()) if len(good) else None,
    'final_gap':float((optimum-margins[good].max())/optimum) if len(good) else None,
    'model_P_optimal':float(pr[optimal].sum()),'reference_optimum':float(optimum),
    'table_preprocessing_evaluations':2**bits})
   if (seed+1)%25==0:print(f'n={bits} p={p} runs={seed+1}/{RUNS}',flush=True)
  pd.DataFrame(allrows).to_csv(out/'repeated_runs.csv',index=False)
  print(f'Completed n={bits} p={p} in {time.perf_counter()-start:.1f}s',flush=True)
# Censored runs remain failures; do not compute a success-only quantile.
rows=[];rng=np.random.default_rng(2401)
for (n,p),group in pd.DataFrame(allrows).groupby(['n','p']):
 hits=group.first_success_batch_end.fillna(np.inf).to_numpy()
 q=lambda x:float(np.quantile(x,.9,method='higher'))
 threshold=q(hits);boot=np.array([q(rng.choice(hits,len(hits),replace=True)) for _ in range(1000)])
 rows.append({'n':n,'N':2**n,'p':p,'runs':len(group),'successes':int(np.isfinite(hits).sum()),
  'Q90':threshold if np.isfinite(threshold) else None,
  'bootstrap_low':float(np.quantile(boot,.025,method='nearest')),
  'bootstrap_high':float(np.quantile(boot,.975,method='nearest')),
  'mean_final_P_feasible':group.final_P_feasible.mean(),'mean_final_P_optimal':group.final_P_optimal.mean(),
  'mean_final_gap':group.final_gap.mean(),'table_preprocessing_evaluations':2**n})
pd.DataFrame(rows).to_csv(out/'benchmark_summary.csv',index=False)
print(pd.DataFrame(rows).to_string(index=False),flush=True)
