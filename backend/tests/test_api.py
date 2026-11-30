import json
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.main import create_app


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.database = Path(self.temporary.name)/'test.sqlite3'
        self.client = TestClient(create_app(self.database))
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.temporary.cleanup()

    def route(self, **extra):
        body = {'requestId': str(uuid4()), 'origin': 'cp-lobby', 'destination': 'l-lobby'} | extra
        response = self.client.post('/api/routes', json=body)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json(), body

    def update(self, snapshot, **extra):
        body = {'requestId': str(uuid4()), 'sessionId': snapshot['sessionId'], 'expectedRevision': snapshot['revision']} | extra
        return self.client.post('/api/graph/updates', json=body)

    def test_real_compute_trace_and_event_sequence(self):
        first, _ = self.route()
        self.assertEqual(first['engine']['language'], 'Python')
        self.assertTrue(first['record']['agreement'])
        self.assertAlmostEqual(first['record']['results']['hybrid']['cost'], 336.026)
        used = first['record']['results']['hybrid']['edges']
        reused = self.update(first, edgeUpdates=[{'edgeId': 'cp-inner-west', 'delayS': 60}]).json()
        self.assertEqual(reused['record']['results']['hybrid']['action'], 'reuse')
        repaired = self.update(reused, edgeUpdates=[{'edgeId': used[3], 'closed': True}]).json()
        self.assertEqual(repaired['record']['results']['hybrid']['action'], 'repair')
        # A broad closure batch still exercises the restart policy as the
        # campus graph grows; weather alone no longer changes 25% of its edges.
        edge_ids = list(self.client.get('/api/graph').json()['dataset']['edges'])
        broad_batch = [{'edgeId': e['id'], 'closed': True} for e in edge_ids[:len(edge_ids)//4+3]]
        restarted = self.update(repaired, edgeUpdates=broad_batch).json()
        self.assertEqual(restarted['record']['results']['hybrid']['action'], 'recompute')
        self.assertEqual(restarted['graphVersion'], 3)
        self.assertEqual(restarted['revision'], 4)
        self.assertEqual(len(restarted['history']), 4)
        self.assertEqual(restarted['record']['computedBy']['pid'], first['engine']['pid'])

    def test_idempotency_and_parallel_duplicate(self):
        request = {'requestId': str(uuid4()), 'origin': 'cp-lobby', 'destination': 'l-lobby'}
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: self.client.post('/api/routes', json=request), range(2)))
        self.assertEqual([r.status_code for r in results], [200, 200])
        self.assertEqual(results[0].json()['sessionId'], results[1].json()['sessionId'])
        self.assertEqual(results[0].json()['record']['computedAt'], results[1].json()['record']['computedAt'])
        conflict = self.client.post('/api/routes', json=request | {'destination': 'su-lobby'})
        self.assertEqual(conflict.status_code, 409)

    def test_stale_invalid_and_cross_origin_requests_do_not_mutate(self):
        snapshot, _ = self.route()
        response = self.update(snapshot, weather='rain')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.update(snapshot, weather='snow').status_code, 409)
        current = response.json()
        self.assertEqual(self.update(current, edgeUpdates=[{'edgeId': 'absent', 'closed': True}]).status_code, 422)
        self.assertEqual(self.update(current, edgeUpdates=[{'edgeId': 'cp-inner-east', 'delayS': -2}]).status_code, 422)
        self.assertEqual(self.client.post('/api/routes', json={'requestId': str(uuid4()), 'origin': 'missing', 'destination': 'l-lobby'}).status_code, 422)
        response = self.client.post('/api/routes', headers={'origin': 'https://unrelated.example'},
                                    json={'requestId': str(uuid4()), 'origin': 'cp-lobby', 'destination': 'l-lobby'})
        self.assertEqual(response.status_code, 403)
        restored = self.client.get(f'/api/sessions/{snapshot["sessionId"]}').json()
        self.assertEqual(restored['revision'], current['revision'])

    def test_parallel_updates_allow_only_one_expected_revision(self):
        snapshot, _ = self.route()
        bodies = [{'requestId': str(uuid4()), 'sessionId': snapshot['sessionId'],
                   'expectedRevision': snapshot['revision'], 'weather': weather} for weather in ('rain', 'snow')]
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda body: self.client.post('/api/graph/updates', json=body), bodies))
        self.assertEqual(sorted(response.status_code for response in results), [200, 409])
        restored = self.client.get(f'/api/sessions/{snapshot["sessionId"]}').json()
        self.assertEqual(restored['revision'], 2)
        self.assertEqual(len(restored['history']), 2)

    def test_frontend_has_transport_without_browser_search_fallback(self):
        from backend.config import ROOT
        source = (ROOT/'app/app.mjs').read_text(encoding='utf-8')
        self.assertIn('api.route(', source)
        self.assertIn('api.update(', source)
        self.assertNotIn('research/routing.mjs', source)
        self.assertNotIn('new RoutingExperiment', source)
        self.assertNotIn('new Worker', source)

    def test_persistence_restart_and_cold_cache_accounting(self):
        snapshot, _ = self.route()
        snapshot = self.update(snapshot, weather='snow').json()
        with TestClient(create_app(self.database)) as restarted:
            restored = restarted.get(f'/api/sessions/{snapshot["sessionId"]}').json()
            self.assertEqual(restored['revision'], snapshot['revision'])
            self.assertNotEqual(restored['engine']['instanceId'], snapshot['engine']['instanceId'])
            response = restarted.post('/api/graph/updates', json={
                'requestId': str(uuid4()), 'sessionId': snapshot['sessionId'], 'expectedRevision': snapshot['revision'], 'reset': True})
            self.assertEqual(response.status_code, 200, response.text)
            record = response.json()['record']
            self.assertTrue(record['cacheRebuilt'])
            self.assertGreater(record['cacheInitializationMs']['lpa'], 0)
            self.assertGreaterEqual(record['results']['lpa']['runtimeMs'], record['cacheInitializationMs']['lpa'])
            export = restarted.get(f'/api/sessions/{snapshot["sessionId"]}/export').json()
            self.assertEqual(len(export['records']), 3)

    def test_sessions_are_isolated_and_runtime_files_private(self):
        a, _ = self.route()
        b, _ = self.route()
        self.update(a, weather='snow')
        self.assertEqual(self.client.get(f'/api/sessions/{b["sessionId"]}').json()['graphVersion'], 0)
        for url in ['/data/runtime/campusway.sqlite3', '/backend/main.py', '/.venv/pyvenv.cfg']:
            self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get('/docs').status_code, 200)
        self.assertEqual(self.client.get('/app/').status_code, 200)

    def test_experiment_runs_in_another_python_process(self):
        response = self.client.post('/api/experiments', json={'requestId': str(uuid4()), 'seed': 7, 'size': 4, 'updates': 4})
        self.assertEqual(response.status_code, 202, response.text)
        job_id = response.json()['id']
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            payload = self.client.get(f'/api/experiments/{job_id}').json()
            if payload['status'] not in ('running', 'queued'):
                break
            time.sleep(.05)
        self.assertEqual(payload['status'], 'completed', payload)
        result = self.client.get(f'/api/experiments/{job_id}/result').json()
        self.assertTrue(result['correctnessPassed'])
        self.assertEqual(result['engine']['language'], 'Python')
        self.assertNotEqual(result['engine']['pid'], self.client.get('/health').json()['engine']['pid'])


if __name__ == '__main__':
    unittest.main()
