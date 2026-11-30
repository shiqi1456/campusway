"""Recompute all exported events and validate their saved path/cost sequences."""
import argparse
import json
import math
from pathlib import Path

from .routing import Graph, RoutingExperiment, SearchResult, equal_cost, valid_route


def replay(file):
    saved = json.loads(Path(file).read_text(encoding='utf-8'))
    if saved.get('schema') != 'campusway-session/v1':
        raise ValueError('Not a CampusWay session export.')
    graph, experiment = Graph(saved['dataset']), None
    for index, event in enumerate(saved['records']):
        updates = [{'id': c['id'], 'cost': math.inf if c['cost'] is None else c['cost']} for c in event['costSnapshot']]
        if event['phase'] == 'initial':
            graph.update(updates)
            experiment = RoutingExperiment(graph, event['origin'], event['destination'])
            actual = experiment.initialize()
        else:
            if experiment is None or (experiment.start, experiment.goal) != (event['origin'], event['destination']):
                raise ValueError('Update lacks matching query initialization.')
            actual = experiment.update(updates)
        for method, output in actual['results'].items():
            expected = event['results'][method]
            expected_cost = math.inf if expected['cost'] is None else expected['cost']
            actual_cost = math.inf if output['cost'] is None else output['cost']
            path = SearchResult(expected_cost, expected['nodes'], expected['edges'])
            if not equal_cost(expected_cost, actual_cost) or not valid_route(graph, event['origin'], event['destination'], path):
                raise ValueError(f'Event {index}, {method}: saved cost or path is invalid.')
    return {'file': str(file), 'replayedEvents': len(saved['records']), 'allCostsAndRecordedPathsValid': True}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('file')
    print(json.dumps(replay(parser.parse_args().file), indent=2))
