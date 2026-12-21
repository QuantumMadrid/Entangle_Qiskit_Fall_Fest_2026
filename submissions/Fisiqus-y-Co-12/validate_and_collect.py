"""Run from the challenge repository after extracting this bundle there."""
import argparse,json,time
from pathlib import Path
import numpy as np
import pandas as pd
import refinery as rf
from easy_model import EasyProblem
ROOT=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--collect-resources',action='store_true')
args=parser.parse_args()
instance=rf.load_instance('easy')
for n in (10,12,14):
    reference=np.load(ROOT/'benchmark_completion'/f'easy_{n}_reference.npz')
    for index in range(2**n):
        bits=f'{index:0{n}b}'+'0'*(14-n)
        result=rf.evaluate(instance,rf.decode(instance,bits))
        assert bool(result.feasible)==bool(reference['feasible'][index]),bits
        np.testing.assert_allclose(result.margin,reference['margin'][index],rtol=0,atol=1e-7)
(ROOT/'official_validation.json').write_text(json.dumps({'states_checked':21504,'passed':True},indent=2))
print('Official validation passed for all 21,504 restricted/full states.')
if args.collect_resources:
    from classiq import synthesize,get_transpiled_circuit_metrics
    rows=[]
    for n in (10,12,14):
        problem=EasyProblem(n);problem.validate()
        for p in (1,2):
            row={'n':n,'p':p,'status':'pending'}
            try:
                start=time.perf_counter()
                program=synthesize(problem.classiq_model(p))
                metrics=get_transpiled_circuit_metrics(program)
                data=metrics.model_dump() if hasattr(metrics,'model_dump') else dict(metrics)
                row.update(data)
                two={'cx','cz','cy','ch','swap','iswap','ecr','rzz','rxx','ryy','cp','crx','cry','crz','cu','cu1','cu3','dcx','csx'}
                one={'id','i','x','y','z','h','s','sdg','t','tdg','sx','sxdg','rx','ry','rz','p','u','u1','u2','u3','reset','measure','barrier','delay','global_phase'}
                ops={k.lower():v for k,v in data.get('count_ops',{}).items()}
                unknown=set(ops)-two-one
                row['two_qubit_gates']=None if unknown else sum(int(v) for k,v in ops.items() if k in two)
                row['unclassified_operations']=sorted(unknown)
                row['status']='measured' if data.get('width') is not None and data.get('depth') is not None and ops and not unknown else 'partial'
                row['synthesis_and_metrics_seconds']=time.perf_counter()-start
            except Exception as error:
                row['status']='failed';row['error']=str(error)
            rows.append(row)
            (ROOT/'classiq_resources.json').write_text(json.dumps(rows,indent=2,default=str))
    print('Resource requests finished. Inspect every status in classiq_resources.json.')
