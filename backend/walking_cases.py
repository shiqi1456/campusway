"""Replay three mapped-walk closures through CampusWay's normal API."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from fastapi.testclient import TestClient

from .config import ROOT, dataset_hash
from .main import create_app

CASES = [
    ('Capen to Student Union','osm-n1899393175','osm-n1900881906','osm-w1285360014-8'),
    ('Greiner to Ellicott Academic Center','osm-n6025992178','osm-n6027629277','osm-w639508137-3'),
    ('Student Union south entrance to Lockwood','osm-n1060725236','osm-n6856381920','osm-w1092937975-8'),
]
REPORT = ROOT/'data/experiments/mapped-walk-closures.json'
DATASET = ROOT/'data/datasets/north-campus-mapped-v4.json'


def run():
    results = []
    with TemporaryDirectory() as folder, TestClient(create_app(Path(folder)/'cases.sqlite3', dataset_path=DATASET)) as client:
        dataset = client.get('/api/graph').json()['dataset']
        edges = {e['id']:e for e in dataset['edges']}

        def post(path, fields):
            response = client.post(path,json={'requestId':str(uuid4()),**fields})
            response.raise_for_status()
            return response.json()

        def summarize(response):
            record = response['record']
            assert record['agreement']
            result = {}
            for method, item in record['results'].items():
                used = [edges[edge] for edge in item['edges']]
                assert all(edge['outdoorM']>0 for edge in used), f'Indoor shortcut for {method}'
                assert any(edge.get('geometryBasis')=='osm' for edge in used)
                result[method] = {
                    'seconds':round(item['cost'],3), 'meters':round(item['summary']['distanceM'],3),
                    'mappedMeters':round(sum(e['lengthM'] for e in used if e.get('geometryBasis')=='osm'),3),
                    'expanded':item['expanded'], 'edges':item['edges'],
                }
            return result

        for name,origin,destination,closed in CASES:
            baseline = post('/api/routes',{'origin':origin,'destination':destination})
            normal = summarize(baseline)
            for method in normal.values():
                assert closed in method['edges']
            change = post('/api/graph/updates',{'sessionId':baseline['sessionId'],
                'expectedRevision':baseline['revision'],'edgeUpdates':[{'edgeId':closed,'closed':True}]})
            detour = summarize(change)
            for method in detour:
                assert closed not in detour[method]['edges']
                assert detour[method]['seconds']>normal[method]['seconds']
            reopened = post('/api/graph/updates',{'sessionId':change['sessionId'],
                'expectedRevision':change['revision'],'edgeUpdates':[{'edgeId':closed,'closed':False}]})
            restored = summarize(reopened)
            assert all(restored[m]['seconds']==normal[m]['seconds'] for m in restored)
            results.append(dict(name=name,origin=origin,destination=destination,closedEdge=closed,
                normal=normal,detour=detour,reopened=restored))
    return {'datasetSha256':dataset_hash(DATASET),'scenarios':results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args = parser.parse_args()
    report = run()
    if args.write:
        REPORT.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    elif json.loads(REPORT.read_text(encoding='utf-8'))!=report:
        raise SystemExit('Mapped walking results differ from the recorded baseline.')
    for case in report['scenarios']:
        initial = case['normal']['dijkstra']
        detour = case['detour']['dijkstra']
        print(f'{case["name"]}: {initial["meters"]} m / {initial["seconds"]} s; '
              f'detour {detour["meters"]} m / {detour["seconds"]} s')


if __name__ == '__main__':
    main()
