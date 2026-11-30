"""Replay the Clemens-to-Slee bridge detours through the normal routing API."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from fastapi.testclient import TestClient

from .config import ROOT, dataset_hash
from .main import create_app

DATASET = ROOT/'data/datasets/north-campus-arts-v8.json'
REPORT = ROOT/'data/experiments/arts-passage-closures.json'
ORIGIN, DESTINATION = 'clemens-2-hall', 'slee-l2-stage-approach'
CLEMENS, SLEE = 'clemens-baird-l2', 'baird-slee-l2'
LEVELS = ['clemens:2', 'baird:2', 'slee:2']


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
            return state['record']['results']

        def close(*edges, closed=True):
            return update(edgeUpdates=[{'edgeId': edge, 'closed': closed} for edge in edges])

        state = post('/api/routes', origin=ORIGIN, destination=DESTINATION, preferences={'avoidStairs': True})
        stages = {
            'normal': update(weather='snow'),
            'clemensClosed': close(CLEMENS),
            'bothClosed': close(SLEE),
            'reopened': close(CLEMENS, SLEE, closed=False),
        }
        expected = {'normal': [CLEMENS, SLEE], 'clemensClosed': [SLEE], 'bothClosed': [], 'reopened': [CLEMENS, SLEE]}
        results = {}
        for stage, methods in stages.items():
            results[stage] = {}
            for name, result in methods.items():
                path = result['edges']
                levels = [group['floorId'] for group in result['levelItinerary']]
                outdoor = result['summary']['outdoorM']
                assert result['cost'] is not None and result['summary']['stairsSegments'] == 0
                assert [edge for edge in path if edge in (CLEMENS, SLEE)] == expected[stage]
                if stage in ('normal', 'reopened'):
                    assert levels == LEVELS and outdoor == 0
                else:
                    assert outdoor > 0
                results[stage][name] = {'cost': round(result['cost'], 3), 'outdoorM': round(outdoor, 3),
                                        'levels': levels, 'edges': path, 'expanded': result['expanded']}
        costs = {stage: methods['dijkstra']['cost'] for stage, methods in results.items()}
        assert costs['reopened'] == costs['normal'] < costs['clemensClosed'] < costs['bothClosed']
        return {'datasetSha256': dataset_hash(DATASET), 'origin': ORIGIN, 'destination': DESTINATION,
                'weather': 'snow', 'avoidStairs': True, 'stages': results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    report = run()
    if parser.parse_args().write:
        REPORT.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8', newline='\n')
    elif json.loads(REPORT.read_text(encoding='utf-8')) != report:
        raise SystemExit('Arts passage results differ from the recorded baseline.')
    print({stage: methods['dijkstra']['cost'] for stage, methods in report['stages'].items()})


if __name__ == '__main__':
    main()
