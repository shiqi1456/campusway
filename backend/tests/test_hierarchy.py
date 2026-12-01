import copy
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.config import load_dataset
from backend.hierarchy import hierarchy_payload, validate_hierarchy
from backend.main import create_app


class HierarchyTests(unittest.TestCase):
    def test_ownership_and_all_building_levels_reachable_through_api(self):
        data = load_dataset()
        hierarchy = hierarchy_payload(data)
        self.assertEqual(hierarchy['counts'], {
            'buildings': len(data['buildings']), 'floors': len(data['floors']),
            'nodes': len(data['nodes']), 'edges': len(data['edges']),
        })
        self.assertEqual(len(hierarchy['areas']), 13)
        self.assertTrue({'nsc','baldy','bonner','bell','furnas','jarvis'} <= {b['id'] for b in hierarchy['buildings']})
        with tempfile.TemporaryDirectory() as temporary, TestClient(create_app(Path(temporary)/'test.sqlite3')) as client:
            self.assertEqual(client.get('/api/hierarchy').json(), hierarchy)
            for building in hierarchy['buildings']:
                with self.subTest(building=building['id']):
                    for floor in building['floors']:
                        self.assertTrue(all(n['building']==building['id'] and n['floorId']==floor['id'] for n in floor['nodes']))
                    floor = building['floors'][-1]
                    target = next(n for n in floor['nodes'] if n['kind']=='destination')
                    destination = target['id']
                    arrival_floor = None if target.get('routeContext')=='outdoor' else floor['id']
                    response = client.post('/api/routes', json={'requestId': str(uuid4()), 'origin': 'nsc-lobby', 'destination': destination})
                    self.assertEqual(response.status_code, 200, response.text)
                    record = response.json()['record']
                    self.assertTrue(record['agreement'])
                    for result in record['results'].values():
                        self.assertIsNotNone(result['cost'])
                        self.assertEqual(result['nodes'][-1], destination)
                        self.assertEqual(result['levelItinerary'][-1]['floorId'], arrival_floor)
                        self.assertEqual(result['levelItinerary'][-1]['nodeIds'][-1], destination)

    def test_closed_stairs_use_elevator_then_vertical_cut_disconnects_and_reopens(self):
        with tempfile.TemporaryDirectory() as temporary, TestClient(create_app(Path(temporary)/'test.sqlite3')) as client:
            snapshot = client.post('/api/routes', json={'requestId': str(uuid4()), 'origin': 'jarvis-lobby', 'destination': 'jarvis-2-study'}).json()
            self.assertEqual(snapshot['record']['results']['hybrid']['summary']['stairsSegments'], 2)
            def update(ids, closed=True):
                nonlocal snapshot
                response = client.post('/api/graph/updates', json={'requestId': str(uuid4()), 'sessionId': snapshot['sessionId'],
                    'expectedRevision': snapshot['revision'], 'edgeUpdates': [{'edgeId': identifier, 'closed': closed} for identifier in ids]})
                self.assertEqual(response.status_code, 200, response.text)
                snapshot = response.json()
                self.assertTrue(snapshot['record']['agreement'])
                return snapshot['record']['results']['hybrid']
            result = update(['jarvis-G-1-stairs','jarvis-1-2-stairs'])
            self.assertEqual(result['summary']['elevatorSegments'], 2)
            self.assertEqual(result['summary']['stairsSegments'], 0)
            self.assertNotIn('jarvis-G-1-stairs', result['edges'])
            result = update(['jarvis-G-1-lift'])
            self.assertIsNone(result['cost'])
            self.assertEqual(result['levelItinerary'], [])
            result = update(['jarvis-G-1-stairs','jarvis-1-2-stairs'], closed=False)
            self.assertIsNotNone(result['cost'])
            self.assertEqual(result['summary']['stairsSegments'], 2)

    def test_invalid_floor_ownership_and_implicit_vertical_edges_are_rejected(self):
        data = load_dataset()
        invalid = copy.deepcopy(data)
        invalid['nodes'][0]['floorId'] = 'jarvis:1'
        with self.assertRaisesRegex(ValueError, 'another building'):
            validate_hierarchy(invalid)
        invalid = copy.deepcopy(data)
        next(e for e in invalid['edges'] if e['id']=='jarvis-G-1-stairs')['connectionType'] = 'corridor'
        with self.assertRaisesRegex(ValueError, 'Cross-floor'):
            validate_hierarchy(invalid)
        invalid = copy.deepcopy(data)
        next(e for e in invalid['edges'] if e['id']=='jarvis-G-1-stairs')['b'] = 'jarvis-2-stairs'
        with self.assertRaisesRegex(ValueError, 'adjacent'):
            validate_hierarchy(invalid)
        next(e for e in data['edges'] if e['id']=='baldy-lockwood-l1')['toFloorId'] = 'lockwood:2'
        with self.assertRaisesRegex(ValueError, 'explicit floors'):
            validate_hierarchy(data)


if __name__ == '__main__':
    unittest.main()
