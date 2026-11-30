"""Replay and optionally time a simultaneous closure of both Union passages."""
import argparse
import json
import platform
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from uuid import uuid4

from fastapi.testclient import TestClient

from .config import ROOT, dataset_hash
from .main import create_app

DATASET = ROOT/'data/datasets/north-campus-union-v6.json'
REPORT = ROOT/'data/experiments/union-passage-closures.json'
ORIGIN, DESTINATION = 'knox-g-lecture-20', 'lockwood-services'
PASSAGES = ('knox-union-g-l1', 'union-lockwood-l3-l2')
LEVELS = ['knox:G', 'student_union:1', 'student_union:2', 'student_union:3', 'lockwood:2']
WARMUPS = 3


def replay(client):
    def post(path, **fields):
        response = client.post(path, json={'requestId': str(uuid4()), **fields})
        response.raise_for_status()
        snapshot = response.json()
        assert snapshot['record']['agreement']
        return snapshot

    def update(snapshot, **fields):
        return post('/api/graph/updates', sessionId=snapshot['sessionId'],
                    expectedRevision=snapshot['revision'], **fields)

    def closure(snapshot, edges, closed):
        return update(snapshot, edgeUpdates=[{'edgeId': edge, 'closed': closed} for edge in edges])

    initial = post('/api/routes', origin=ORIGIN, destination=DESTINATION, preferences={'avoidStairs': True})
    snow = update(initial, weather='snow')
    tunnel = closure(snow, PASSAGES[:1], True)
    bridge = closure(closure(tunnel, PASSAGES[:1], False), PASSAGES[1:], True)
    opened = closure(bridge, PASSAGES[1:], False)
    both = closure(opened, PASSAGES, True)
    final = closure(both, PASSAGES, False)
    stages = {
        'normal': snow, 'tunnelClosed': tunnel, 'bridgeClosed': bridge, 'bothClosed': both, 'bothReopened': final,
    }
    closed_edges = {'tunnelClosed': PASSAGES[:1], 'bridgeClosed': PASSAGES[1:], 'bothClosed': PASSAGES}
    assert {change['id'] for change in both['record']['changes']} == set(PASSAGES)
    results = {}
    for stage, snapshot in stages.items():
        results[stage] = {}
        for method, result in snapshot['record']['results'].items():
            path = result['edges']
            floors = [group['floorId'] for group in result['levelItinerary']]
            assert result['cost'] is not None and result['summary']['stairsSegments'] == 0
            assert set(closed_edges.get(stage, ())).isdisjoint(path)
            if stage in ('normal', 'bothReopened'):
                assert [edge for edge in path if edge in PASSAGES] == list(PASSAGES) and floors == LEVELS
                assert result['summary']['outdoorM'] == 0
            results[stage][method] = {
                'cost': round(result['cost'], 3), 'edges': path, 'floors': floors,
                'outdoorM': round(result['summary']['outdoorM'], 3), 'action': result['action'],
                'expanded': result['expanded'], 'relaxations': result['relaxations'],
            }
    costs = {name: stage['dijkstra']['cost'] for name, stage in results.items()}
    assert costs['normal'] == costs['bothReopened']
    assert costs['normal'] < costs['tunnelClosed'] <= costs['bothClosed']
    assert costs['normal'] < costs['bridgeClosed'] <= costs['bothClosed']
    assert results['bothClosed']['dijkstra']['outdoorM'] > 0
    timings = {name: item['runtimeMs'] for name, item in both['record']['results'].items()}
    return results, timings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--repeats', type=int, default=1)
    parser.add_argument('--timing-output', type=Path)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error('--repeats must be positive.')
    samples = []
    with TemporaryDirectory() as directory, TestClient(
        create_app(Path(directory)/'case.sqlite3', dataset_path=DATASET)
    ) as client:
        for _ in range(WARMUPS if args.timing_output else 0):
            replay(client)
        results, sample = replay(client)
        samples.append(sample)
        for _ in range(args.repeats-1):
            _, sample = replay(client)
            samples.append(sample)

    report = {'datasetSha256': dataset_hash(DATASET), 'origin': ORIGIN, 'destination': DESTINATION,
              'preferences': {'avoidStairs': True}, 'weather': 'snow', 'passages': list(PASSAGES), 'stages': results}
    if args.write:
        REPORT.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8', newline='\n')
    elif json.loads(REPORT.read_text(encoding='utf-8')) != report:
        raise SystemExit('Union passage results differ from the recorded baseline.')
    if args.timing_output:
        timing = {'datasetSha256': report['datasetSha256'], 'measurement': 'backend method runtimeMs for bothClosed',
                  'platform': platform.system(), 'architecture': platform.machine(),
                  'python': platform.python_version(), 'warmups': WARMUPS, 'repeats': args.repeats,
                  'methods': {}}
        for method in samples[0]:
            values = [sample[method] for sample in samples]
            timing['methods'][method] = {'medianMs': round(median(values), 6), 'samplesMs': values,
                                         'expanded': results['bothClosed'][method]['expanded']}
        args.timing_output.write_text(json.dumps(timing, indent=2)+'\n', encoding='utf-8', newline='\n')
    print({name: stage['dijkstra']['cost'] for name, stage in results.items()})


if __name__ == '__main__':
    main()
