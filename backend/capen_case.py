"""Run the public-directions Capen case through the same API as the browser."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from fastapi.testclient import TestClient

from .main import create_app
from .config import ROOT


def run():
    dataset = ROOT/'data/datasets/north-campus-estimated-v3.json'
    with TemporaryDirectory() as folder, TestClient(create_app(Path(folder)/'scenario.sqlite3', dataset_path=dataset)) as client:
        def post(path, fields):
            response = client.post(path, json={'requestId': str(uuid4()), **fields})
            response.raise_for_status()
            return response.json()

        snapshot = post('/api/routes', {'origin':'t-lobby', 'destination':'capen-career-design'})
        records = {}

        def record(name):
            event = snapshot['record']
            assert event['agreement'], f'Algorithm agreement failed for {name}.'
            records[name] = {
                method: {key: result[key] for key in ('cost','expanded','action','summary','edges')}
                for method, result in event['results'].items()
            }

        record('initial')
        stairs = ['capen-G-1-stairs','capen-1-2-stairs']
        elevators = ['capen-G-1-lift','capen-1-2-lift']
        for name, identifiers, closed in [
            ('stairs closed', stairs, True), ('both closed', elevators, True),
            ('stairs reopened', stairs, False),
        ]:
            snapshot = post('/api/graph/updates', {
                'sessionId':snapshot['sessionId'], 'expectedRevision':snapshot['revision'],
                'edgeUpdates':[{'edgeId': identifier, 'closed':closed} for identifier in identifiers],
            })
            record(name)
        for method in records['initial']:
            assert records['initial'][method]['summary']['stairsSegments']==2
            assert records['stairs closed'][method]['summary']['elevatorSegments']==2
            assert records['both closed'][method]['cost'] is None
            assert records['stairs reopened'][method]['cost']==records['initial'][method]['cost']
        return {'datasetSha256':snapshot['record']['datasetSha256'], 'origin':'t-lobby',
                'destination':'capen-career-design', 'evidenceStatus':'public-reference-with-estimates',
                'events':records}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    result = run()
    if parser.parse_args().check:
        path = ROOT/'data/experiments/capen-closure-v3.json'
        if json.loads(path.read_text(encoding='utf-8-sig')) != result:
            raise SystemExit('Capen closure case differs from the versioned results.')
        print('Capen closure case matches the versioned results.')
    else:
        print(json.dumps(result, indent=2))
