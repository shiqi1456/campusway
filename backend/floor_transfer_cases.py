"""Replay the v5 floor passage and outdoor stairs scenarios through the API."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from fastapi.testclient import TestClient

from .config import ROOT, dataset_hash
from .main import create_app

DATASET = ROOT/'data/datasets/north-campus-transfers-v5.json'
REPORT = ROOT/'data/experiments/floor-transfer-closures.json'
BALDY = 'baldy-lockwood-l1'
CLEMENS = 'lockwood-clemens-l2'
STAIRS = 'osm-extension-97047578-6044321529-6044321528'


def run():
    with TemporaryDirectory() as directory, TestClient(
        create_app(Path(directory)/'cases.sqlite3', dataset_path=DATASET)
    ) as client:
        def post(path, **fields):
            response = client.post(path, json={'requestId': str(uuid4()), **fields})
            response.raise_for_status()
            snapshot = response.json()
            assert snapshot['record']['agreement']
            return snapshot

        def route(origin, destination, avoid_stairs=True):
            return post('/api/routes', origin=origin, destination=destination,
                        preferences={'avoidStairs': avoid_stairs})

        def change(snapshot, edges, closed=True):
            return post('/api/graph/updates', sessionId=snapshot['sessionId'], expectedRevision=snapshot['revision'],
                        edgeUpdates=[{'edgeId': edge, 'closed': closed} for edge in edges])

        def summarize(snapshot, *, includes=(), excludes=(), levels=(), unreachable=False):
            results = {}
            for method, result in snapshot['record']['results'].items():
                path = [group['floorId'] for group in result['levelItinerary']]
                assert (result['cost'] is None) == unreachable, (method, result)
                assert set(includes) <= set(result['edges']), (method, result)
                assert not set(excludes).intersection(result['edges']), (method, result)
                assert all(floor in path for floor in levels), (method, result)
                results[method] = {
                    'seconds': None if unreachable else round(result['cost'], 3),
                    'outdoorMeters': round(result['summary']['outdoorM'], 3),
                    'stairsSegments': result['summary']['stairsSegments'],
                    'elevatorSegments': result['summary']['elevatorSegments'],
                    'levels': path, 'edges': result['edges'],
                }
            return results

        start = route('baldy-lobby', 'lockwood-l1-group-study')
        normal = summarize(start, includes=[BALDY, 'baldy-G-1-lift'], levels=['baldy:1', 'lockwood:1'])
        closed = change(start, [BALDY])
        detour = summarize(closed, includes=['lockwood-l2-outdoor-approach'],
                           excludes=[BALDY], levels=['lockwood:2', 'lockwood:1'])
        alternate_entries = ['lockwood-l2-outdoor-approach', CLEMENS]
        cut = change(closed, alternate_entries)
        disconnected = summarize(cut, unreachable=True)
        restored = summarize(change(cut, [BALDY, *alternate_entries], closed=False), includes=[BALDY])
        assert restored['dijkstra']['seconds'] == normal['dijkstra']['seconds']

        quick = route('lockwood-l2-public-entry', 'clemens-2-hall')
        quick_normal = summarize(quick, includes=[CLEMENS], levels=['lockwood:2', 'clemens:2'])
        quick_detour = summarize(change(quick, [CLEMENS]), excludes=[CLEMENS], levels=['clemens:G', 'clemens:2'])

        walk = route('osm-n6044321529', 'osm-n6044321528', avoid_stairs=False)
        steps = summarize(walk, includes=[STAIRS])
        avoided = post('/api/graph/updates', sessionId=walk['sessionId'], expectedRevision=walk['revision'],
                       preferences={'avoidStairs': True})
        no_steps = summarize(avoided, excludes=[STAIRS])
        assert all(result['stairsSegments'] == 0 for result in no_steps.values())
        assert all(result['stairsSegments'] == 1 for result in steps.values())
        assert detour['dijkstra']['seconds'] > normal['dijkstra']['seconds']
        assert quick_detour['dijkstra']['seconds'] > quick_normal['dijkstra']['seconds']

    return {'datasetSha256': dataset_hash(DATASET), 'scenarios': {
        'baldyToLockwood': {'normal': normal, 'passageClosed': detour, 'entriesClosed': disconnected,
                           'reopened': restored},
        'lockwoodToClemens': {'normal': quick_normal, 'passageClosed': quick_detour},
        'outdoorStairs': {'normal': steps, 'avoidStairs': no_steps},
    }}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    report = run()
    if parser.parse_args().write:
        REPORT.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8', newline='\n')
    elif json.loads(REPORT.read_text(encoding='utf-8')) != report:
        raise SystemExit('Floor transfer results differ from the recorded baseline.')
    for case, stages in report['scenarios'].items():
        print(case, {name: results['dijkstra']['seconds'] for name, results in stages.items()})


if __name__ == '__main__':
    main()
