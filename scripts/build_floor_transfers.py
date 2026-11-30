"""Build the campus graph with floor-specific transfers and added mapped walks."""
import argparse
from collections import defaultdict
import json

from build_mapped_campus import ROOT, UB_ACCESS, geometric_length, position

BASE = ROOT/'data/datasets/north-campus-mapped-v4.json'
OUTPUT = ROOT/'data/datasets/north-campus-transfers-v5.json'
OSM = ROOT/'data/osm/north-campus-walk-extensions.json'
LIBRARY = 'https://cms.lib.buffalo.edu/about/contact/directions/lml.html'
PLANS = 'https://library.buffalo.edu/content/dam/library/pdf/libraries/floor-plans/lockwood-'
PLAN_1, PLAN_2 = (f'{PLANS}{level}flr.pdf' for level in (1, 2))
CLEMENS = 'https://www.buffalo.edu/content/dam/cas/english/Newsletters/20142015.pdf#page=14'


def expand_walks(data, snapshot):
    records = {int(key): value for key, value in snapshot['nodes'].items()}
    mapped = [edge for edge in data['edges'] if edge.get('osmNodeIds')]
    base_ids = {key for edge in mapped for key in edge['osmNodeIds']}
    pairs = {frozenset((a, b)) for edge in mapped
             for a, b in zip(edge['osmNodeIds'], edge['osmNodeIds'][1:])}
    additions = []
    adjacency = defaultdict(set)
    for record in snapshot['ways']:
        way, keys, tags = record['id'], record['nodes'], record['tags']
        if tags.get('oneway:foot') == '-1':
            keys = keys[::-1]
        for a, b in zip(keys, keys[1:]):
            pair = frozenset((a, b))
            if pair in pairs or position(records[a]) == position(records[b]):
                continue
            pairs.add(pair)
            adjacency[a].add(b)
            adjacency[b].add(a)
            additions.append((way, a, b, tags))

    joined = base_ids & adjacency.keys()
    pending = list(joined)
    while pending:
        for neighbor in adjacency[pending.pop()] - joined:
            joined.add(neighbor)
            pending.append(neighbor)

    def geometry(edge, keys, coordinates, points):
        distance = geometric_length(points)
        speed = 0.65 if edge['connectionType'] == 'outdoor-steps' else 1.25
        return {**edge, 'a': f'osm-n{keys[0]}', 'b': f'osm-n{keys[-1]}',
                'osmNodeIds': keys, 'latLon': coordinates, 'points': points,
                'lengthM': distance, 'outdoorM': distance, 'baseTimeS': max(.001, round(distance/speed, 3))}

    edges = []
    for edge in data['edges']:
        keys = edge.get('osmNodeIds', [])
        cuts = [index for index, key in enumerate(keys[1:-1], 1) if key in joined]
        if not cuts:
            edges.append(edge)
            continue
        bounds = [0, *cuts, len(keys)-1]
        for index, (start, end) in enumerate(zip(bounds, bounds[1:]), 1):
            section = slice(start, end+1)
            part = geometry(edge, keys[section], edge['latLon'][section], edge['points'][section])
            edges.append({**part, 'id': f'{edge["id"]}-part{index}'})

    existing = {node['id'] for node in data['nodes']}
    for key in sorted(joined):
        identifier = f'osm-n{key}'
        if identifier not in existing:
            x, y = position(records[key])
            data['nodes'].append(dict(id=identifier, label='Mapped walkway junction', x=x, y=y,
                kind='junction', spaceType='outdoor-junction', floorId=None, building=None,
                verification='unverified', geometryBasis='osm', latLon=records[key], osmNodeId=key))
    for way, a, b, tags in additions:
        if a not in joined:
            continue
        steps = tags['highway'] == 'steps'
        edge = dict(id=f'osm-extension-{way}-{a}-{b}', label='Mapped outdoor steps' if steps else
            tags.get('name') or 'Mapped road with pedestrian access',
            connectionType='outdoor-steps' if steps else 'outdoor', geometryBasis='osm',
            osmWayId=way, pathType=tags['highway'], osmTags=tags,
            sourceUrl=f'https://www.openstreetmap.org/way/{way}', verification='unverified',
            accessibility='unverified', weightSource='mapped-length-estimated-time',
            direction='forward' if tags.get('oneway:foot') in ('yes', '1', 'true', '-1') else 'both')
        coords = [records[a], records[b]]
        edges.append(geometry(edge, [a, b], coords, [position(record) for record in coords]))
    data['edges'] = edges


def expand_floors(data):
    nodes = {node['id']: node for node in data['nodes']}
    names = {building['id']: building['short'] for building in data['buildings']}
    obsolete = {'baldy-lockwood', 'union-lockwood', 'baldy-lockwood-level1-reference',
                'entry-lockwood-osm-n6856381920', 'lockwood-services-access'}
    data['edges'] = [edge for edge in data['edges'] if edge['id'] not in obsolete]
    nodes['osm-n6856381920'].update(label='Lockwood Library · Mapped exterior approach',
                                  spaceType='approach-point', kind='junction', building=None, floorId=None)
    nodes['l-lobby']['label'] = 'Lockwood Library · Lower circulation (modeled)'
    nodes['l-north']['label'] = 'Lockwood Library · Lower corridor junction (modeled)'

    def add_node(identifier, floor, label, anchor, offset, role, source):
        building = floor.split(':')[0]
        original = nodes[anchor]
        node = dict(id=identifier, label=f'{names[building]} · {label}', building=building, floorId=floor,
                    x=round(original['x']+offset[0], 5), y=round(original['y']+offset[1], 5),
                    kind='entrance' if role=='entrance' else 'destination' if role=='public-place' else 'junction',
                    spaceType=role, verification='unverified', geometryBasis='estimate', sourceUrl=source)
        data['nodes'].append(node)
        nodes[identifier] = node

    def link(identifier, a, b, label, source, kind='corridor', **extra):
        points = [[nodes[key]['x'], nodes[key]['y']] for key in (a, b)]
        meters = max(1, geometric_length(points))
        data['edges'].append(dict(id=identifier, a=a, b=b, label=label, connectionType=kind, points=points,
            lengthM=meters, outdoorM=meters if kind=='outdoor' else 0, baseTimeS=round(meters/1.25, 3),
            direction='both', verification='unverified', accessibility='unverified', weightSource='estimate',
            geometryBasis='estimate', sourceUrl=source, **extra))

    baldy, lockwood = 'baldy-l1-lockwood-portal', 'lockwood-l1-baldy-portal'
    add_node(baldy, 'baldy:1', 'Passage to Lockwood', 'baldy-1-lift', (30, -24), 'transfer-portal', UB_ACCESS)
    add_node(lockwood, 'lockwood:1', 'Passage to Baldy', 'lockwood-1-hall', (-49, 47), 'transfer-portal', PLAN_1)
    link('baldy-l1-portal-access', 'baldy-1-lift', baldy, 'Baldy elevator to passage', UB_ACCESS)
    link('lockwood-l1-portal-access', lockwood, 'lockwood-1-hall', 'Baldy passage to library corridor', PLAN_1)
    link('baldy-lockwood-l1', baldy, lockwood, 'Baldy–Lockwood passage', UB_ACCESS, 'building-passage',
         fromFloorId='baldy:1', toFloorId='lockwood:1', topologySource='public-floor-reference',
         referenceUrls=[UB_ACCESS, PLAN_1])

    hall1, hall2 = 'lockwood-1-hall', 'lockwood-2-hall'
    lockwood_clemens, clemens = 'lockwood-l2-clemens-portal', 'clemens-l2-lockwood-portal'
    add_node(lockwood_clemens, 'lockwood:2', 'Quick Connect passage to Clemens', hall2, (47, -37), 'transfer-portal', PLAN_2)
    add_node(clemens, 'clemens:2', 'Quick Connect passage to Lockwood', 'clemens-2-hall', (-34, 18), 'transfer-portal', CLEMENS)
    link('lockwood-l2-clemens-access', hall2, lockwood_clemens, 'Library corridor to Quick Connect', PLAN_2)
    link('clemens-l2-lockwood-access', clemens, 'clemens-2-hall', 'Quick Connect to Clemens corridor', CLEMENS)
    link('lockwood-clemens-l2', lockwood_clemens, clemens, 'Lockwood–Clemens Quick Connect', CLEMENS, 'building-passage',
         fromFloorId='lockwood:2', toFloorId='clemens:2', topologySource='historical-reference-estimated-endpoint',
         referenceUrls=[PLAN_2, CLEMENS])
    entry = 'lockwood-l2-public-entry'
    add_node(entry, 'lockwood:2', 'Public library entrance', 'osm-n6856381920', (17, -19), 'entrance', LIBRARY)
    link('lockwood-l2-outdoor-approach', 'osm-n6856381920', entry, 'Estimated approach to the Level 2 entrance',
         LIBRARY, 'outdoor')
    branches = [
        ('lockwood-l1-group-study', 'lockwood:1', 'Group study area', hall1, (43, 20), 'public-place', PLAN_1),
        ('lockwood-l1-government-docs', 'lockwood:1', 'Government documents area', hall1, (27, -39), 'public-place', PLAN_1),
        ('lockwood-l1-clemens-reference', 'lockwood:1', 'Direction toward Clemens (connection unconfirmed)', hall1,
         (-40, -42), 'direction-reference', PLAN_1),
        ('lockwood-l2-entry-junction', 'lockwood:2', 'Public entrance corridor', hall2, (-22, 58),
         'corridor-junction', PLAN_2),
        ('lockwood-l2-union-reference', 'lockwood:2', 'Direction toward Student Union (connection unconfirmed)',
         hall2, (-40, -43), 'direction-reference', PLAN_2),
    ]
    for identifier, floor, label, anchor, offset, role, source in branches:
        add_node(identifier, floor, label, anchor, offset, role, source)
        link(f'{identifier}-access', anchor, identifier, 'Modeled library corridor', source)
    link('lockwood-l2-main-entry-access', entry, 'lockwood-l2-entry-junction', 'Public entrance to library corridor', PLAN_2)
    link('lockwood-services-access', 'lockwood-l2-entry-junction', 'lockwood-services', 'Corridor to services desk', PLAN_2)


def build():
    data = json.loads(BASE.read_text(encoding='utf-8'))
    snapshot = json.loads(OSM.read_text(encoding='utf-8'))
    expand_walks(data, snapshot)
    expand_floors(data)
    data.update(id='ub-north-transfers-v5', schemaVersion=5,
                name='UB North Campus mapped pedestrian and floor transfer model')
    data['provenance'].update(
        note='Mapped outdoor geometry and selected floor topology have public references. Indoor geometry, '
             'walking times and the exact Lockwood outdoor approach remain estimates.',
        outdoorExtensionSource=snapshot['source'], floorTransferReferences=[UB_ACCESS, LIBRARY, PLAN_1, PLAN_2, CLEMENS])
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    data = build()
    contents = json.dumps(data, ensure_ascii=False, separators=(',', ':'))+'\n'
    if parser.parse_args().check:
        if OUTPUT.read_text(encoding='utf-8') != contents:
            raise SystemExit('Floor transfer dataset differs from its generator.')
    else:
        OUTPUT.write_text(contents, encoding='utf-8', newline='\n')
    print({key: len(data[key]) for key in ('areas', 'buildings', 'floors', 'nodes', 'edges')})


if __name__ == '__main__':
    main()
