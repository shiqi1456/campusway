import tempfile
import unittest
from pathlib import Path
from uuid import uuid4
from fastapi.testclient import TestClient
from backend.main import create_app


class PreferenceTests(unittest.TestCase):
    def test_first_query_enforces_preferences(self):
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(Path(directory)/'t.sqlite3')) as client:
            for preferences in ({'avoidStairs':True},{'preferElevators':True}):
                response=client.post('/api/routes',json={'requestId':str(uuid4()),'origin':'jarvis-lobby','destination':'jarvis-2-study','preferences':preferences})
                self.assertEqual(response.status_code,200,response.text)
                result=response.json()['record']['results']['hybrid']
                self.assertEqual(result['summary']['stairsSegments'],0)
                self.assertEqual(result['summary']['elevatorSegments'],2)

    def test_preferences_hours_outage_persistence_and_reset(self):
        with tempfile.TemporaryDirectory() as directory:
            database=Path(directory)/'test.sqlite3'
            with TestClient(create_app(database)) as client:
                state=client.post('/api/routes',json={'requestId':str(uuid4()),'origin':'jarvis-lobby','destination':'jarvis-2-study'}).json()
                def update(**change):
                    nonlocal state
                    response=client.post('/api/graph/updates',json={'requestId':str(uuid4()),'sessionId':state['sessionId'],'expectedRevision':state['revision'],**change})
                    self.assertEqual(response.status_code,200,response.text)
                    state=response.json()
                    self.assertTrue(state['record']['agreement'])
                    return state['record']['results']['hybrid']
                self.assertEqual(state['record']['results']['hybrid']['summary']['stairsSegments'],2)
                preferred=update(preferences={'preferElevators':True,'atMinute':720})
                self.assertEqual(preferred['summary']['elevatorSegments'],2)
                result=update(preferences={'avoidStairs':True,'atMinute':720})
                self.assertEqual(result['summary']['stairsSegments'],0)
                hours=[{'edgeId':f'jarvis-{a}-{b}-lift','openingHours':[[480,1200]]} for a,b in [('G','1'),('1','2')]]
                update(edgeUpdates=hours)
                self.assertIsNone(update(preferences={'avoidStairs':True,'atMinute':1200})['cost'])
                self.assertIsNotNone(update(preferences={'avoidStairs':True,'atMinute':480})['cost'])
                outage=[{'edgeId':item['edgeId'],'closed':True} for item in hours]
                self.assertIsNone(update(edgeUpdates=outage)['cost'])
                self.assertIsNotNone(update(reset=True)['cost'])
                update(edgeUpdates=hours)
                exported=client.get(f'/api/sessions/{state["sessionId"]}/export').json()
                self.assertTrue(exported['records'][-1]['preferences']['avoidStairs'])
            with TestClient(create_app(database)) as restarted:
                restored=restarted.get(f'/api/sessions/{state["sessionId"]}').json()
                self.assertEqual(restored['preferences'],state['preferences'])
                self.assertEqual(restored['conditions'],state['conditions'])
                response=restarted.post('/api/graph/updates',json={'requestId':str(uuid4()),'sessionId':state['sessionId'],'expectedRevision':state['revision'],'preferences':{'avoidStairs':True,'atMinute':0}})
                self.assertEqual(response.status_code,200,response.text)
                self.assertIsNone(response.json()['record']['results']['hybrid']['cost'])

    def test_invalid_times_and_intervals_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(Path(directory)/'t.sqlite3')) as client:
            response=client.post('/api/routes',json={'requestId':str(uuid4()),'origin':'cp-lobby','destination':'l-lobby','preferences':{'atMinute':1440}})
            self.assertEqual(response.status_code,422)
            response=client.post('/api/graph/updates',json={'requestId':str(uuid4()),'sessionId':str(uuid4()),'expectedRevision':0,'edgeUpdates':[{'edgeId':'x','openingHours':[[1200,480]]}]})
            self.assertEqual(response.status_code,422)
