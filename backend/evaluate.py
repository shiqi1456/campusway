"""Repeated, seeded kernel evaluation with separate timing/memory replays."""
import argparse
import csv
import hashlib
import json
import math
import platform
import random
import statistics
import subprocess
import tracemalloc
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from .config import ROOT
from .routing import Graph, HybridPlanner, LPAStar, equal_cost, fresh_search, valid_route
from .trials import Random, grid_dataset

METHODS = ('dijkstra','astar','lpa','hybrid')


def workload(size, seed, updates, fraction):
    data=grid_dataset(size,Random(seed))
    rng=random.Random(seed)
    batches=[]
    target=None
    for index in range(updates):
        kind=index%4
        if kind==0:
            target=rng.choice(data['edges'])
            batch=[{'id':target['id'],'cost':math.inf}]
            label='local-closure'
        elif kind==1:
            edge=rng.choice([e for e in data['edges'] if e['id']!=target['id']])
            batch=[{'id':edge['id'],'cost':edge['baseTimeS']+40}]
            label='local-congestion'
        elif kind==2:
            batch=[{'id':target['id'],'cost':target['baseTimeS']}]
            label='reopening'
        else:
            selected=rng.sample(data['edges'],max(1,math.ceil(len(data['edges'])*fraction)))
            batch=[{'id':e['id'],'cost':e['baseTimeS']+20} for e in selected]
            label='distributed-cost-change'
        batches.append((label,batch))
    return data,batches


def run_method(data, batches, method, *, validate=True, collect=True):
    graph=Graph(data)
    start,goal=data['nodes'][0]['id'],data['nodes'][-1]['id']
    planner=None
    records=[]
    for index,(scenario,batch) in enumerate([('initial',[])]+batches):
        before=perf_counter()
        changes=graph.update(batch)
        graph_ms=(perf_counter()-before)*1000
        before=perf_counter()
        if method in ('dijkstra','astar'):
            result=fresh_search(graph,start,goal,astar=method=='astar')
        elif method=='lpa':
            if index==0:
                planner=LPAStar(graph,start,goal)
            else:
                planner.notify(changes)
            result=planner.compute()
        else:
            if index==0:
                planner=HybridPlanner(graph,start,goal)
            result=planner.run(changes,initial=index==0)
        kernel_ms=(perf_counter()-before)*1000
        if validate:
            oracle=fresh_search(graph,start,goal,full=True)
            if not equal_cost(result.cost,oracle.cost) or not valid_route(graph,start,goal,result):
                raise AssertionError(f'{method} failed correctness at event {index}')
        if collect:
            records.append({'scenario':scenario,'changedEdges':len(changes),'kernelMs':kernel_ms,
                            'graphUpdateMs':graph_ms,'expanded':result.expanded,
                            'cost':result.cost if math.isfinite(result.cost) else None})
    return records


def evaluate(sizes, seeds, fractions, repeats, updates, warmups):
    runs=[]
    for size in sizes:
        for seed in seeds:
            for fraction in fractions:
                data,batches=workload(size,seed,updates,fraction)
                signature=hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
                for repeat in range(repeats):
                    order=list(METHODS)
                    random.Random(seed+repeat).shuffle(order)
                    for method in order:
                        for _ in range(warmups):
                            run_method(data,batches,method,collect=False)
                        records=run_method(data,batches,method)
                        # An isolated replay avoids contaminating timing with
                        # tracemalloc overhead or oracle memory allocations.
                        tracemalloc.start()
                        try:
                            run_method(data,batches,method,validate=False,collect=False)
                            _,peak=tracemalloc.get_traced_memory()
                        finally:
                            tracemalloc.stop()
                        runs.append({'size':size,'nodes':len(data['nodes']),'edges':len(data['edges']),
                                     'seed':seed,'fraction':fraction,'repeat':repeat,'method':method,
                                     'workloadSha256':signature,'peakTracedPythonBytes':peak,
                                     'initialMs':records[0]['kernelMs'],
                                     'medianUpdateMs':statistics.median(r['kernelMs'] for r in records[1:]),
                                     'totalExpanded':sum(r['expanded'] for r in records),
                                     'correctnessPassed':True,'records':records})
    return {'schema':'campusway-evaluation/v1','recordedAt':datetime.now(timezone.utc).isoformat(),
            'environment':{'python':platform.python_version(),'os':platform.system(),'machine':platform.machine()},
            'configuration':{'sizes':sizes,'seeds':seeds,'fractions':fractions,'repeats':repeats,'updates':updates,'warmups':warmups},
            'correctnessPassed':all(r['correctnessPassed'] for r in runs),'runs':runs,
            'limitations':['Synthetic grids; no measured campus travel claims.',
                          'Timed Dijkstra and A* both stop at the goal; the untimed oracle builds a full Dijkstra tree.',
                          'Kernel timing includes planner initialization/maintenance/search/path extraction; graph-update time is separate.',
                          'Correctness oracle and HTTP/SQLite/UI are outside kernel timing.',
                          'Memory is a separate replay of traced Python allocations including Graph/planner construction; excludes input data, native memory and process RSS.',
                          'Method order is seeded and shuffled per repetition; no general speedup claim.',
                          'Distributed update fractions are requested selection sizes; actual changed-edge counts are recorded.']}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sizes',type=int,nargs='+',default=[8,16])
    parser.add_argument('--seeds',type=int,nargs='+',default=[7,19])
    parser.add_argument('--fractions',type=float,nargs='+',default=[.05,.3])
    parser.add_argument('--repeats',type=int,default=2)
    parser.add_argument('--updates',type=int,default=12)
    parser.add_argument('--warmups',type=int,default=1)
    parser.add_argument('--output',type=Path,default=ROOT/'data/experiments/evaluation-baseline.json')
    args=parser.parse_args()
    if (not all(2<=s<=40 for s in args.sizes) or not all(1<=s<=2147483647 for s in args.seeds)
            or not all(0<f<=1 for f in args.fractions) or not 1<=args.repeats<=20
            or not 4<=args.updates<=80 or not 0<=args.warmups<=10):
        parser.error('Invalid or excessive evaluation configuration.')
    report=evaluate(args.sizes,args.seeds,args.fractions,args.repeats,args.updates,args.warmups)
    report['sourceCommit']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    report['workingTreeDirty']=bool(subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).strip())
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    columns=['size','seed','fraction','repeat','method','initialMs','medianUpdateMs','peakTracedPythonBytes','totalExpanded','correctnessPassed']
    with args.output.with_suffix('.csv').open('w',newline='',encoding='utf-8') as stream:
        writer=csv.DictWriter(stream,fieldnames=columns,extrasaction='ignore')
        writer.writeheader()
        writer.writerows(report['runs'])
    print(json.dumps({'file':str(args.output),'runs':len(report['runs']),'correctnessPassed':report['correctnessPassed']},indent=2))


if __name__=='__main__':
    main()
