"""Seeded synthetic workloads executed in a separate Python worker process."""
import os
import platform
import statistics
from datetime import datetime, timezone

from .routing import Graph, RoutingExperiment


class Random:
    """Same explicit 32-bit LCG as the original JS fixture generator."""
    def __init__(self, seed):
        self.state = seed & 0xffffffff

    def __call__(self):
        self.state = (self.state * 1664525 + 1013904223) & 0xffffffff
        return self.state / 4294967296


def grid_dataset(size, random):
    nodes = [{'id': f'{x}:{y}', 'x': x, 'y': y} for y in range(size) for x in range(size)]
    edges = []
    def add(a, b):
        edges.append({'id': f'{a}|{b}', 'a': a, 'b': b, 'baseTimeS': 8 + int(random() * 7),
                      'direction': 'both', 'outdoorM': 12 if random() < 0.4 else 0})
    for y in range(size):
        for x in range(size):
            if x + 1 < size:
                add(f'{x}:{y}', f'{x+1}:{y}')
            if y + 1 < size:
                add(f'{x}:{y}', f'{x}:{y+1}')
    return {'id': f'synthetic-grid-{size}', 'nodes': nodes, 'edges': edges}


def run_trial(seed=7, size=20, updates=40):
    if not (isinstance(seed, int) and 1 <= seed <= 2147483647 and 2 <= size <= 40 and 1 <= updates <= 80):
        raise ValueError('Invalid trial configuration.')
    random = Random(seed)
    data = grid_dataset(size, random)
    graph = Graph(data)
    experiment = RoutingExperiment(graph, '0:0', f'{size-1}:{size-1}')
    records = [experiment.initialize() | {'scenario': 'initial'}]
    for index in range(updates):
        kind = index % 4
        if kind == 3:
            penalty = [0, 0.5, 1, 2][int(random() * 4)]
            batch = [{'id': edge['id'], 'cost': edge['baseTimeS'] + penalty * edge['outdoorM']}
                     for edge in data['edges'] if edge['outdoorM']]
            scenario = f'global-outdoor-{penalty}'
        else:
            edge = data['edges'][int(random() * len(data['edges']))]
            cost = float('inf') if kind == 0 else edge['baseTimeS'] + 30 + int(random() * 60) if kind == 1 else edge['baseTimeS']
            batch = [{'id': edge['id'], 'cost': cost}]
            scenario = ['local-closure', 'congestion-increase', 'reopen-or-decrease'][kind]
        records.append(experiment.update(batch) | {'scenario': scenario})
    summary = {}
    for method in ('dijkstra', 'astar', 'lpa', 'hybrid'):
        update_times = [r['results'][method]['runtimeMs'] for r in records[1:]]
        summary[method] = {'initialMs': records[0]['results'][method]['runtimeMs'],
                           'medianUpdateMs': statistics.median(update_times), 'totalUpdateMs': sum(update_times),
                           'totalExpanded': sum(r['results'][method]['expanded'] for r in records),
                           'maxStoredEntries': max(r['results'][method]['stateEntries'] for r in records)}
    return {'schema': 'campusway-synthetic-trial/v1', 'recordedAt': datetime.now(timezone.utc).isoformat(),
            'engine': {'language': 'Python', 'pid': os.getpid(), 'version': platform.python_version()},
            'seed': seed, 'size': size, 'nodes': len(data['nodes']), 'edges': len(data['edges']), 'updates': updates,
            'correctnessPassed': all(r['agreement'] for r in records), 'workload': data,
            'query': {'start': experiment.start, 'goal': experiment.goal},
            'policy': {'restartFraction': 0.25, 'minRestartEdges': 3}, 'summary': summary, 'records': records,
            'notes': ['Synthetic grid; not campus data.', 'Computed by a separate Python worker process.',
                      'Initialization, cache maintenance and path extraction are included in algorithm timers.',
                      'HTTP, rendering and correctness validation are outside algorithm timers.',
                      'Logical entry counts are not peak-memory measurements.',
                      'One seed is diagnostic, not evidence of a general speedup.']}
