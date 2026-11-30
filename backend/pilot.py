"""Validate pilot evidence; never promote incomplete observations to routing."""
import argparse
from datetime import date
import json
import math
from pathlib import Path


def validate_pilot(data):
    if data.get('schema') != 'campusway-pilot/v1':
        raise ValueError('Unsupported pilot schema.')
    def unique(items):
        result = {item['id']: item for item in items}
        if len(result) != len(items):
            raise ValueError('Duplicate identifier.')
        return result
    buildings = unique(data['buildings'])
    floors = unique(data['floors'])
    nodes = unique(data['nodes'])
    edges = unique(data['edges'])
    for floor in floors.values():
        if floor['buildingId'] not in buildings:
            raise ValueError('Unknown building for floor.')
    for node in nodes.values():
        floor = floors.get(node['floorId'])
        if not floor or floor['buildingId'] != node['buildingId']:
            raise ValueError('Invalid node floor ownership.')
    verified = []
    for edge in edges.values():
        if edge['a'] not in nodes or edge['b'] not in nodes or edge['a'] == edge['b']:
            raise ValueError('Invalid passage endpoints.')
        if edge['status'] not in ('pending', 'verified'):
            raise ValueError('Unknown verification status.')
        if edge['status'] == 'pending':
            continue
        if edge.get('weightSource') not in ('measured', 'calibrated'):
            raise ValueError('Verified passage needs measured or calibrated weights.')
        try:
            observed = date.fromisoformat(edge['observedOn'])
        except (KeyError, TypeError, ValueError):
            raise ValueError('Verified passage needs an observation date.') from None
        if observed > date.today():
            raise ValueError('Observation date cannot be in the future.')
        if not all(isinstance(edge.get(k), str) and edge[k].strip() for k in ('evidence', 'weightEvidence')):
            raise ValueError('Verified passage needs connection and weight evidence.')
        for key in ('lengthM', 'baseTimeS', 'outdoorM'):
            value = edge.get(key)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0 or (key != 'outdoorM' and value == 0):
                raise ValueError('Verified passage needs finite measured weights.')
        if edge['outdoorM'] > edge['lengthM']:
            raise ValueError('Outdoor length exceeds total length.')
        verified.append(edge['id'])
    return {'schema': data['schema'], 'verifiedEdgeIds': verified,
            'pendingEdges': len(edges)-len(verified), 'readyForRouteReview': bool(verified),
            'note': 'Schema validation does not independently confirm a physical observation.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    print(json.dumps(validate_pilot(json.loads(parser.parse_args().file.read_text(encoding='utf-8'))), indent=2))
