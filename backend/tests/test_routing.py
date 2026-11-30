import itertools
import json
import math
import random
import unittest
from pathlib import Path

from backend.config import ROOT, load_dataset
from backend.routing import Graph, LPAStar, RoutingExperiment, equal_cost, fresh_search, safe_reuse
from backend.trials import run_trial


def floyd(graph, start, goal):
    ids = list(graph.nodes)
    distances = {a: {b: 0.0 if a == b else math.inf for b in ids} for a in ids}
    for a, arcs in graph.outgoing.items():
        for b, edge_id in arcs:
            distances[a][b] = min(distances[a][b], graph.costs[edge_id])
    for k in ids:
        for a in ids:
            for b in ids:
                distances[a][b] = min(distances[a][b], distances[a][k] + distances[k][b])
    return distances[start][goal]


class RoutingTests(unittest.TestCase):
    def test_all_729_small_graph_configurations(self):
        data = {'nodes': [{'id': str(i), 'x': i % 2, 'y': i // 2} for i in range(4)], 'edges': []}
        for a, b in itertools.combinations(range(4), 2):
            data['edges'].append({'id': f'{a}-{b}', 'a': str(a), 'b': str(b), 'baseTimeS': 1})
        graph = Graph(data)
        experiment = RoutingExperiment(graph, '0', '3')
        experiment.initialize()
        for costs in itertools.product((1, 5, math.inf), repeat=6):
            record = experiment.update([{'id': e['id'], 'cost': cost} for e, cost in zip(data['edges'], costs)])
            self.assertTrue(record['agreement'])
            actual = record['results']['hybrid']['cost']
            self.assertTrue(equal_cost(math.inf if actual is None else actual, floyd(graph, '0', '3')))

    def test_30_seeds_80_batches_against_floyd(self):
        for seed in range(30):
            rng = random.Random(seed)
            data = {'nodes': [{'id': str(i), 'x': rng.random()*10, 'y': rng.random()*10} for i in range(12)], 'edges': []}
            for a, b in itertools.combinations(range(12), 2):
                if b == a+1 or rng.random() < 0.2:
                    data['edges'].append({'id': f'{a}:{b}', 'a': str(a), 'b': str(b), 'baseTimeS': rng.randint(1, 5),
                                          'direction': 'forward' if rng.random() < 0.15 else 'both'})
            graph, experiment = Graph(data), None
            experiment = RoutingExperiment(graph, '0', '11')
            experiment.initialize()
            for index in range(80):
                selected = rng.sample(data['edges'], min(len(data['edges']), rng.randint(1, 5)))
                record = experiment.update([{'id': e['id'], 'cost': math.inf if rng.random() < .2 else e['baseTimeS'] + rng.random()*20} for e in selected])
                self.assertTrue(record['agreement'], (seed, index))
                actual = record['results']['lpa']['cost']
                self.assertTrue(equal_cost(math.inf if actual is None else actual, floyd(graph, '0', '11')))

    def test_zero_cycles_directed_parallel_and_reopening(self):
        data = {'nodes': [{'id': i, 'x': n, 'y': 0} for n, i in enumerate('sabt')], 'edges': [
            {'id': 'sa', 'a': 's', 'b': 'a', 'baseTimeS': 0, 'direction': 'forward'},
            {'id': 'ab', 'a': 'a', 'b': 'b', 'baseTimeS': 0},
            {'id': 'bt', 'a': 'b', 'b': 't', 'baseTimeS': 2, 'direction': 'forward'},
            {'id': 'st', 'a': 's', 'b': 't', 'baseTimeS': 10},
            {'id': 'st2', 'a': 's', 'b': 't', 'baseTimeS': 12}]}
        graph = Graph(data)
        experiment = RoutingExperiment(graph, 's', 't')
        self.assertEqual(experiment.initialize()['results']['lpa']['cost'], 2)
        closed = experiment.update([{'id': i, 'cost': math.inf} for i in ('bt', 'st', 'st2')])
        self.assertIsNone(closed['results']['hybrid']['cost'])
        self.assertEqual(experiment.update([{'id': 'bt', 'cost': 3}])['results']['hybrid']['cost'], 3)
        self.assertTrue(RoutingExperiment(graph, 's', 's').initialize()['agreement'])
        disconnected = experiment.update([{'id': 'sa', 'cost': math.inf}])
        self.assertIsNone(disconnected['results']['lpa']['cost'])
        self.assertEqual(disconnected['results']['lpa']['action'], 'recompute')

    def test_stale_state_and_reuse_then_repair(self):
        graph = Graph(load_dataset())
        experiment = RoutingExperiment(graph, 'cp-lobby', 'l-lobby')
        first = experiment.initialize()
        used = set(first['results']['hybrid']['edges'])
        off_route = next(e for e in graph.edges if e not in used)
        reused = experiment.update([{'id': off_route, 'cost': graph.costs[off_route]+60}])
        self.assertEqual(reused['results']['hybrid']['action'], 'reuse')
        self.assertEqual(reused['results']['hybrid']['expanded'], 0)
        on_route = first['results']['hybrid']['edges'][3]
        repaired = experiment.update([{'id': on_route, 'cost': math.inf}])
        self.assertEqual(repaired['results']['hybrid']['action'], 'repair')
        changes = graph.update([{'id': on_route, 'cost': graph.edges[on_route]['baseTimeS']}])
        with self.assertRaisesRegex(RuntimeError, 'stale'):
            experiment.lpa.compute()
        experiment.lpa.notify(changes)
        self.assertTrue(equal_cost(experiment.lpa.compute().cost, fresh_search(graph, 'cp-lobby', 'l-lobby').cost))

    def test_saved_javascript_session_is_a_migration_oracle(self):
        saved = json.loads((ROOT/'data/experiments/ui-session-navigation-v1.json').read_text(encoding='utf-8'))
        graph, experiment = Graph(saved['dataset']), None
        for event in saved['records']:
            updates = [{'id': c['id'], 'cost': math.inf if c['cost'] is None else c['cost']} for c in event['costSnapshot']]
            if event['phase'] == 'initial':
                graph.update(updates)
                experiment = RoutingExperiment(graph, event['origin'], event['destination'])
                actual = experiment.initialize()
            else:
                actual = experiment.update(updates)
            for method in ('dijkstra', 'astar', 'lpa', 'hybrid'):
                expected = event['results'][method]['cost']
                output = actual['results'][method]['cost']
                self.assertTrue(equal_cost(math.inf if output is None else output, math.inf if expected is None else expected))

    def test_seeded_trial_reproducible(self):
        a, b = run_trial(42, 8, 20), run_trial(42, 8, 20)
        self.assertEqual(a['workload'], b['workload'])
        self.assertEqual([r['changes'] for r in a['records']], [r['changes'] for r in b['records']])
        self.assertTrue(a['correctnessPassed'])


if __name__ == '__main__':
    unittest.main()
