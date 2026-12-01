import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.config import load_dataset
from backend.main import create_app


class RouteContextTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.client = self.enterContext(TestClient(create_app(Path(folder)/'case.sqlite3')))

    def post(self, path, **fields):
        response = self.client.post(path, json={'requestId': str(uuid4()), **fields})
        self.assertEqual(response.status_code, 200, response.text)
        snapshot = response.json()
        self.assertTrue(snapshot['record']['agreement'])
        for result in snapshot['record']['results'].values():
            self.assertEqual(len(result['nodes']), len(set(result['nodes'])))
            self.assertAlmostEqual(sum(result['environmentMeters'].values()), result['summary']['distanceM'])
        return snapshot

    def route(self, origin, destination, **preferences):
        return self.post('/api/routes', origin=origin, destination=destination, preferences=preferences)

    def test_circuit_report_preserves_floor_two_then_descends_in_obrian(self):
        start = 'capen-2-study'
        passages = ['capen-norton-l2', 'norton-obrian-l2']
        levels = ['capen:2', 'norton:2', 'obrian:2', 'obrian:1', 'obrian:G']
        for origin, goal, correct_levels, correct_passages in (
            (start, 'o-east', levels, passages),
            ('o-east', start, levels[::-1], passages[::-1]),
        ):
            snapshot = self.route(origin, goal, avoidStairs=True)
            for result in snapshot['record']['results'].values():
                self.assertEqual([row['floorId'] for row in result['levelItinerary']], correct_levels)
                self.assertEqual([key for key in result['edges'] if key in passages], correct_passages)
                self.assertEqual(result['summary']['elevatorSegments'], 2)
                self.assertEqual(result['summary']['stairsSegments'], 0)
                self.assertGreater(result['environmentMeters']['indoor'], 0)
                self.assertEqual(result['environmentMeters']['outdoor'], 0)
            closed = self.post('/api/graph/updates', sessionId=snapshot['sessionId'], expectedRevision=snapshot['revision'],
                               edgeUpdates=[{'edgeId': key, 'closed': True} for key in passages])
            for result in closed['record']['results'].values():
                self.assertTrue(set(passages).isdisjoint(result['edges']))

        upper = self.route(start, 'law-services')
        for result in upper['record']['results'].values():
            self.assertEqual([row['floorId'] for row in result['levelItinerary']], levels[:3])
            self.assertEqual(result['summary']['floorChanges'], 0)

    def test_outdoor_route_does_not_turn_doorways_into_building_visits(self):
        path = self.route('osm-n1899393175', 'osm-n1900881906')
        for result in path['record']['results'].values():
            self.assertEqual([row['floorId'] for row in result['levelItinerary']], [None])
            self.assertEqual(result['environmentMeters']['indoor'], 0)
            self.assertGreater(result['environmentMeters']['outdoor'], 0)
        mixed = self.route('cp-lobby', 'lockwood-services')
        for result in mixed['record']['results'].values():
            self.assertNotIn('baldy:G', [row['floorId'] for row in result['levelItinerary']])
            self.assertTrue(all(result['environmentMeters'][key]>0 for key in ('indoor', 'outdoor', 'entrance')))

    def test_covered_path_is_still_walkable_and_has_no_weather_penalty(self):
        path = self.route('osm-n1909403371', 'osm-n11923653457')
        snow = self.post('/api/graph/updates', sessionId=path['sessionId'],
                         expectedRevision=path['revision'], weather='snow')
        for name, result in snow['record']['results'].items():
            self.assertEqual(result['cost'], path['record']['results'][name]['cost'])
            self.assertEqual(result['environmentMeters']['covered'], 14.678)
            self.assertEqual(result['summary']['outdoorM'], 0)

    def test_core_handoff_coordinates_have_correct_owners_and_do_not_reverse(self):
        data = load_dataset()
        nodes = {node['id']: node for node in data['nodes']}
        edges = {edge['id']: edge for edge in data['edges']}
        buildings = {item['id']: item for item in data['buildings']}
        handoffs = ('capen-norton', 'capen-norton-l2', 'norton-obrian-l2')

        def inside(node):
            outline = [tuple(map(float, pair.split(','))) for pair in buildings[node['building']]['points'].split()]
            x, y = node['x'], node['y']
            crossings = sum((y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1)+x1
                            for (x1,y1), (x2,y2) in zip(outline, outline[1:]+outline[:1]))
            return crossings%2 == 1

        for key in handoffs:
            edge = edges[key]
            a, b = nodes[edge['a']], nodes[edge['b']]
            self.assertTrue(inside(a) and inside(b), key)
            self.assertLess(a['x'], b['x'], key)
            self.assertEqual(edge['points'], [[a['x'], a['y']], [b['x'], b['y']]])
        self.assertNotIn('norton-obrian', edges)

    def test_reviewed_legacy_passages_use_owned_floors(self):
        data = load_dataset()
        edges = {edge['id']: edge for edge in data['edges']}
        for identifier, floors in {
            'talbert-link': ('talbert:G', 'capen:G'), 'norton-knox': ('norton:G', 'knox:G'),
            'nsc-talbert': ('nsc:G', 'talbert:G'), 'obrian-baldy': ('obrian:2', 'baldy:2'),
        }.items():
            edge = edges[identifier]
            self.assertEqual(edge['connectionType'], 'building-passage')
            self.assertEqual((edge['fromFloorId'], edge['toFloorId']), floors)
            self.assertGreaterEqual(len(edge['referenceUrls']), 2)
        for identifier in ('bonner-norton', 'jarvis-furnas'):
            self.assertNotIn(identifier, edges)
            self.assertIn(identifier, {p['id'] for p in data['provenance']['deferredPassages']})

    def test_each_passage_routes_both_ways_and_respects_closure(self):
        data = load_dataset()
        nodes = {node['id']: node for node in data['nodes']}
        for edge in data['edges']:
            if edge.get('connectionType') != 'building-passage':
                continue
            edge_id = edge['id']
            a, b = nodes[edge['a']], nodes[edge['b']]
            self.assertNotEqual(a['building'], b['building'], edge_id)
            self.assertEqual((edge['fromFloorId'], edge['toFloorId']), (a['floorId'], b['floorId']), edge_id)
            self.assertEqual(edge['points'][0], [a['x'], a['y']], edge_id)
            self.assertEqual(edge['points'][-1], [b['x'], b['y']], edge_id)
            self.assertTrue(edge['sourceUrl'], edge_id)
            for start, end in ((a, b), (b, a)):
                with self.subTest(passage=edge_id, origin=start['id']):
                    opened = self.route(start['id'], end['id'])
                    for result in opened['record']['results'].values():
                        self.assertEqual(result['edges'], [edge_id])
                        self.assertEqual([item['floorId'] for item in result['levelItinerary']],
                                         [start['floorId'], end['floorId']])
                        self.assertEqual(result['environmentMeters']['outdoor'], 0)
                    closed = self.post('/api/graph/updates', sessionId=opened['sessionId'],
                                       expectedRevision=opened['revision'],
                                       edgeUpdates=[{'edgeId': edge_id, 'closed': True}])
                    for result in closed['record']['results'].values():
                        self.assertNotIn(edge_id, result['edges'])
                        if result['cost'] is not None:
                            self.assertGreaterEqual(result['cost'], opened['record']['results']['dijkstra']['cost'])
                    reopened = self.post('/api/graph/updates', sessionId=closed['sessionId'],
                                         expectedRevision=closed['revision'],
                                         edgeUpdates=[{'edgeId': edge_id, 'closed': False}])
                    for result in reopened['record']['results'].values():
                        self.assertEqual(result['edges'], [edge_id])


if __name__ == '__main__':
    unittest.main()
