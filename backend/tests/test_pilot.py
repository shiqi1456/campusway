import copy
import unittest
from backend.pilot import validate_pilot


class PilotTests(unittest.TestCase):
    def sample(self):
        return {'schema':'campusway-pilot/v1', 'buildings':[{'id':'b'}],
                'floors':[{'id':'b:G','buildingId':'b'}],
                'nodes':[{'id':n,'floorId':'b:G','buildingId':'b'} for n in ('a','b')],
                'edges':[{'id':'e','a':'a','b':'b','status':'pending'}]}

    def test_pending_is_excluded(self):
        result = validate_pilot(self.sample())
        self.assertFalse(result['readyForRouteReview'])
        self.assertEqual(result['verifiedEdgeIds'], [])

    def test_verified_requires_separate_dated_evidence_and_weights(self):
        data = self.sample()
        edge = data['edges'][0]
        edge['status'] = 'verified'
        with self.assertRaises(ValueError):
            validate_pilot(data)
        edge.update(observedOn='2020-01-01', evidence='Synthetic test evidence',
                    weightSource='measured',
                    weightEvidence='Synthetic measurement fixture', lengthM=10, baseTimeS=8, outdoorM=0)
        self.assertEqual(validate_pilot(data)['verifiedEdgeIds'], ['e'])
        for key, value in [('lengthM',float('nan')), ('baseTimeS',True), ('outdoorM',11), ('weightEvidence',''), ('weightSource','estimate')]:
            invalid = copy.deepcopy(data)
            invalid['edges'][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_pilot(invalid)

    def test_invalid_ownership_rejected(self):
        data = self.sample()
        data['nodes'][0]['floorId'] = 'other:1'
        with self.assertRaises(ValueError):
            validate_pilot(data)
