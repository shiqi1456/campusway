"""Replay the Commons-to-Furnas closure and Bell elevator cases."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from fastapi.testclient import TestClient

from .config import ROOT, dataset_hash
from .main import create_app

DATASET = ROOT/'data/datasets/north-campus-spine-v7.json'
REPORT = ROOT/'data/experiments/spine-expansion-closures.json'
ORIGIN, DESTINATION = 'ub-commons-1-place', 'furnas-2-study'
PASSAGES = ('union-commons-l2', 'union-bell-l2', 'bell-furnas-l3-l2')
LEVELS = ['ub-commons:2', 'student_union:2', 'bell:2', 'bell:3', 'furnas:2']
LIFT, STAIRS = 'bell-2-3-lift', 'bell-2-3-stairs'


def run():
    with TemporaryDirectory() as directory, TestClient(
        create_app(Path(directory)/'case.sqlite3', dataset_path=DATASET)
    ) as client:
        def post(path, **fields):
            response = client.post(path, json={'requestId': str(uuid4()), **fields})
            response.raise_for_status()
            snapshot = response.json()
            assert snapshot['record']['agreement']
            return snapshot

        def update(**fields):
            nonlocal state
            state = post('/api/graph/updates', sessionId=state['sessionId'],
                         expectedRevision=state['revision'], **fields)
            return state['record']

        def close(edges, closed=True):
            record = update(edgeUpdates=[{'edgeId': edge, 'closed': closed} for edge in edges])
            assert {change['id'] for change in record['changes']} == set(edges)
            return record

        state = post('/api/routes', origin=ORIGIN, destination=DESTINATION, preferences={'avoidStairs': True})
        records = {}
        records['normal'] = update(weather='snow')
        records['passagesClosed'] = close(PASSAGES)
        records['passagesReopened'] = close(PASSAGES, closed=False)
        records['liftOutage'] = close([LIFT])
        records['liftOutageStairsAllowed'] = update(preferences={'avoidStairs': False})
        stages = {}
        for stage, record in records.items():
            stages[stage] = {}
            for method, result in record['results'].items():
                path = result['edges']
                levels = [group['floorId'] for group in result['levelItinerary']]
                has_indoor_route = stage in ('normal', 'passagesReopened', 'liftOutageStairsAllowed')
                uses_stairs = stage == 'liftOutageStairsAllowed'
                assert result['cost'] is not None
                assert result['summary']['stairsSegments'] == int(uses_stairs)
                assert (result['summary']['outdoorM'] == 0) == has_indoor_route
                if has_indoor_route:
                    assert tuple(edge for edge in path if edge in PASSAGES) == PASSAGES
                    assert levels == LEVELS
                    assert (STAIRS if uses_stairs else LIFT) in path
                else:
                    assert set(PASSAGES).isdisjoint(path)
                    assert LIFT not in path and STAIRS not in path
                stages[stage][method] = {'cost': round(result['cost'], 3), 'path': path, 'levels': levels,
                    'outdoorM': round(result['summary']['outdoorM'], 3), 'expanded': result['expanded']}
        costs = {stage: methods['dijkstra']['cost'] for stage, methods in stages.items()}
        assert costs['normal'] == costs['passagesReopened'] < costs['passagesClosed']
        return {'datasetSha256': dataset_hash(DATASET), 'origin': ORIGIN, 'destination': DESTINATION,
                'weather': 'snow', 'passages': list(PASSAGES), 'results': stages}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    report = run()
    if parser.parse_args().write:
        REPORT.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8', newline='\n')
    elif json.loads(REPORT.read_text(encoding='utf-8')) != report:
        raise SystemExit('Spine expansion results differ from the recorded baseline.')
    print({stage: methods['dijkstra']['cost'] for stage, methods in report['results'].items()})


if __name__ == '__main__':
    main()
