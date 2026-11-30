"""Build a reproducible SYNTHETIC multi-building, multi-level demonstration.

G/1/2 are modeling levels, not claims about actual building floor counts.
No real room, staircase, lift, entrance or passage is inferred from these nodes.
The original v1 dataset remains unchanged as a regression reference.
"""
import argparse
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT/'data/datasets/capen-area-demo-v2.json'
SOURCE = 'https://www.buffalo.edu/administrative-services/managing-facilities/planning-designing-and-construction/campus-maps.html'
ADDITIONS = [
    ('nsc', 'Natural Sciences Complex', 'NSC', 510, 420, 200, 145),
    ('baldy', 'Baldy Hall', 'Baldy', 1605, 555, 225, 100),
    ('bonner', 'Bonner Hall', 'Bonner', 1320, 165, 170, 100),
    ('bell', 'Bell Hall', 'Bell', 1600, 170, 150, 95),
    ('furnas', 'Furnas Hall', 'Furnas', 1600, 40, 150, 95),
    ('jarvis', 'Jarvis Hall', 'Jarvis', 1600, -90, 150, 95),
]


def build_dataset():
    data = copy.deepcopy(json.loads((ROOT/'data/datasets/capen-area-demo-v1.json').read_text(encoding='utf-8')))
    data.update(id='capen-area-synthetic-demo-v2', schemaVersion=2,
                name='North Campus multi-level research simulation',
                campus={'id': 'ub-north', 'name': 'UB North Campus', 'verification': 'unverified'})
    for identifier, name, short, x, y, width, height in ADDITIONS:
        data['buildings'].append({'id': identifier, 'name': name, 'short': short,
                                  'x': x+width/2, 'y': y+height/2-24,
                                  'points': f'{x},{y} {x+width},{y} {x+width},{y+height} {x},{y+height}'})
        for suffix, label, nx, ny, kind in [
            ('lobby', 'modeled lobby', x+width/2, y+height/2+12, 'destination'),
            ('west', 'modeled west entrance', x+9, y+height/2+12, 'entrance'),
            ('east', 'modeled east entrance', x+width-9, y+height/2+12, 'entrance'),
        ]:
            data['nodes'].append({'id': f'{identifier}-{suffix}', 'label': f'{name} · {label}',
                                  'building': identifier, 'x': nx, 'y': ny, 'kind': kind})

    by_node = {node['id']: node for node in data['nodes']}

    def edge(identifier, a, b, label, seconds, meters, outdoor=0, connection='corridor'):
        data['edges'].append({'id': identifier, 'a': a, 'b': b, 'label': label,
                              'baseTimeS': seconds, 'lengthM': meters, 'outdoorM': outdoor,
                              'points': None, 'direction': 'both', 'verification': 'unverified',
                              'weightSource': 'synthetic-assumption', 'connectionType': connection,
                              'accessibility': 'unverified'})

    for node in data['nodes']:
        node.update(floorId=f'{node["building"]}:G' if node['building'] else None,
                    verification='unverified',
                    spaceType='lobby' if node['kind']=='destination' else
                              'entrance' if node['kind']=='entrance' else
                              'corridor-junction' if node['building'] else 'outdoor-junction')
    for item in data['edges']:
        a, b = by_node[item['a']], by_node[item['b']]
        item.update(connectionType='outdoor' if item['outdoorM'] else
                                   'indoor-connector' if a['building'] != b['building'] else 'corridor',
                    accessibility='unverified')
    for identifier, *_ in ADDITIONS:
        for side in ('west', 'east'):
            edge(f'{identifier}-ground-{side}', f'{identifier}-lobby', f'{identifier}-{side}',
                 f'{identifier.title()} modeled ground corridor', 30, 35)
    links = [
        ('nsc-talbert', 'nsc-east', 't-lobby', 75, 90, 0),
        ('nsc-promenade', 'nsc-west', 'p-talbert', 100, 120, 120),
        ('bonner-norton', 'bonner-west', 'n-lobby', 110, 125, 0),
        ('bonner-bell-walk', 'bonner-east', 'bell-west', 100, 120, 120),
        ('bell-union', 'bell-east', 'su-lobby', 120, 140, 0),
        ('furnas-bell', 'furnas-east', 'bell-east', 75, 85, 0),
        ('jarvis-furnas', 'jarvis-east', 'furnas-east', 75, 85, 0),
        ('obrian-baldy', 'o-east', 'baldy-west', 65, 75, 0),
        ('baldy-lockwood', 'baldy-east', 'l-north', 90, 105, 0),
    ]
    for identifier, a, b, seconds, meters, outdoor in links:
        edge(identifier, a, b, identifier.replace('-', ' ').title()+' (modeled)', seconds, meters,
             outdoor, 'outdoor' if outdoor else 'indoor-connector')

    data['floors'] = []
    for building in data['buildings']:
        identifier = building['id']
        building.update(campusId='ub-north', verification='unverified', floorModel='three-demo-levels',
                        geometryStatus='schematic', sourceUrl=SOURCE)
        lobby = next(node for node in data['nodes'] if node['building']==identifier and node['kind']=='destination')
        pairs = [tuple(map(float, pair.split(','))) for pair in building['points'].split()]
        min_x, min_y = map(min, zip(*pairs))
        max_x, max_y = map(max, zip(*pairs))
        cx, cy = (min_x+max_x)/2, (min_y+max_y)/2
        dx, dy = (max_x-min_x)*.24, (max_y-min_y)*.22
        for level, key in enumerate(('G', '1', '2')):
            floor_id = f'{identifier}:{key}'
            data['floors'].append({'id': floor_id, 'buildingId': identifier, 'key': key, 'level': level,
                                   'label': 'Ground' if key=='G' else f'Level {key}',
                                   'verification': 'unverified', 'geometryStatus': 'schematic'})
            specs = [('stairs', 'Stair landing', cx-dx, cy-dy, 'junction', 'stairs-landing'),
                     ('lift', 'Elevator landing', cx+dx, cy-dy, 'junction', 'elevator-landing')]
            if level:
                specs += [('hall', 'Corridor junction', cx, cy, 'junction', 'corridor-junction'),
                          ('study', 'Study point (demo)', cx, cy+dy, 'destination', 'study-point')]
            for suffix, label, x, y, kind, space_type in specs:
                data['nodes'].append({'id': f'{identifier}-{key}-{suffix}', 'label': f'{building["name"]} · {key} · {label}',
                                      'building': identifier, 'floorId': floor_id, 'x': x, 'y': y,
                                      'kind': kind, 'spaceType': space_type, 'verification': 'unverified'})
            center = f'{identifier}-{key}-hall' if level else lobby['id']
            for connector in ('stairs', 'lift'):
                edge(f'{identifier}-{key}-{connector}-access', center, f'{identifier}-{key}-{connector}',
                     f'{building["short"]} · {key} · {connector} access (modeled)', 12, 15)
                if level:
                    previous = ('G', '1')[level-1]
                    edge(f'{identifier}-{previous}-{key}-{connector}', f'{identifier}-{previous}-{connector}',
                         f'{identifier}-{key}-{connector}',
                         f'{building["short"]} · {connector} between {previous} and {key} (modeled)',
                         28 if connector=='stairs' else 42, 4, connection='stairs' if connector=='stairs' else 'elevator')
            if level:
                edge(f'{identifier}-{key}-study-access', center, f'{identifier}-{key}-study',
                     f'{building["short"]} · {key} · study corridor (modeled)', 15, 18)
    data['provenance'].update(
        buildingDirectorySource='https://www.buffalo.edu/administrative-services/managing-facilities/planning-designing-and-construction/building-profiles.html',
        note='Real building names; schematic positions. All G/1/2 levels, indoor nodes, vertical links, passage connections and weights are synthetic and unverified. These are not actual floor counts or floor plans. The extended schematic is not a georeferenced survey.')
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Check that the committed dataset matches its generator.')
    options = parser.parse_args()
    result = json.dumps(build_dataset(), ensure_ascii=False, indent=2)+'\n'
    if options.check:
        if OUTPUT.read_text(encoding='utf-8') != result:
            raise SystemExit('Dataset differs; run scripts/build_hierarchical_dataset.py to regenerate it.')
        print('Hierarchical dataset matches its generator.')
    else:
        OUTPUT.write_text(result, encoding='utf-8')
        print('Built synthetic v2: 13 buildings, 39 modeled levels. No real campus connections verified.')
