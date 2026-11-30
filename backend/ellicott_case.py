"""Verify the modeled public routes through Fargo and the Academic Center."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from fastapi.testclient import TestClient

from .config import ROOT, dataset_hash
from .main import create_app

DATASET = ROOT/'data/datasets/north-campus-ellicott-v9.json'
REPORT = ROOT/'data/experiments/ellicott-public-routes.json'
PORTAL = 'fargo-academic-l1'
ACADEMIC_LIFT = 'academic-center-G-1-lift'
SOCIAL_STAIRS = 'fargo-social-stairs-l1-l2'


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

        def route(origin, destination, avoid_stairs=True):
            return post('/api/routes', origin=origin, destination=destination,
                        preferences={'avoidStairs': avoid_stairs})

        def update(snapshot, **fields):
            return post('/api/graph/updates', sessionId=snapshot['sessionId'],
                        expectedRevision=snapshot['revision'], **fields)

        def summarize(snapshot, *, include=(), exclude=(), floors=None, outdoor=None, unreachable=False):
            result = {}
            for method, row in snapshot['record']['results'].items():
                path = row['edges']
                itinerary = [item['floorId'] for item in row['levelItinerary']]
                assert (row['cost'] is None) == unreachable
                assert set(include) <= set(path)
                assert set(exclude).isdisjoint(path)
                if floors is not None:
                    assert itinerary == floors
                meters = row['summary']['outdoorM']
                if outdoor is not None:
                    assert (meters > 0) == outdoor
                result[method] = {'cost': None if unreachable else round(row['cost'], 3),
                                  'outdoorM': round(meters, 3), 'floors': itinerary, 'edges': path}
            return result

        start = route('fargo-l1-reception', 'academic-registrar-220')
        normal = summarize(start, include=[PORTAL, ACADEMIC_LIFT],
                           floors=['fargo:G', 'academic-center:G', 'academic-center:1'], outdoor=False)
        closed = update(start, edgeUpdates=[{'edgeId': PORTAL, 'closed': True}])
        detour = summarize(closed, include=[ACADEMIC_LIFT], exclude=[PORTAL], outdoor=True)
        reopened = update(closed, edgeUpdates=[{'edgeId': PORTAL, 'closed': False}])
        restored = summarize(reopened, include=[PORTAL, ACADEMIC_LIFT], outdoor=False)
        assert normal['dijkstra']['cost'] == restored['dijkstra']['cost'] < detour['dijkstra']['cost']
        office = route('fargo-l1-reception', 'fargo-l2-area-office', avoid_stairs=False)
        stairs = summarize(office, include=[SOCIAL_STAIRS], floors=['fargo:G', 'fargo:2'])
        no_steps = summarize(update(office, preferences={'avoidStairs': True}), unreachable=True)
        theatre = summarize(route('osm-n6025992178', 'fargo-kct'),
                            include=['fargo-l1-corridor-access', 'fargo-kct-access'], outdoor=True)
    return {'datasetSha256': dataset_hash(DATASET), 'scenarios': {
        'landingToRegistrar': {'normal': normal, 'passageClosed': detour, 'reopened': restored},
        'landingAreaOffice': {'stairsAllowed': stairs, 'avoidStairs': no_steps}, 'greinerToTheatre': theatre,
    }}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    report = run()
    if parser.parse_args().write:
        REPORT.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8', newline='\n')
    elif json.loads(REPORT.read_text(encoding='utf-8')) != report:
        raise SystemExit('Ellicott public routes differ from the recorded baseline.')
    for name, result in report['scenarios'].items():
        costs = result['dijkstra']['cost'] if 'dijkstra' in result else {
            stage: methods['dijkstra']['cost'] for stage, methods in result.items()}
        print(name, costs)


if __name__ == '__main__':
    main()
