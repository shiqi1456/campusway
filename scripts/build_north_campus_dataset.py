"""Extend the preserved v2 graph with sourced names and estimated topology."""
import argparse
import json
import math
from pathlib import Path

from north_campus_areas import AREAS, CAMPUS_MAP, PROFILES, ELLICOTT, GOVERNORS, HOUSING, CAPEN_DIRECTIONS

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/datasets'
OUTPUT = DATA / 'north-campus-estimated-v3.json'
SOURCE_BY_AREA = {'ellicott': ELLICOTT, 'governors': GOVERNORS, 'villages': HOUSING}


def build():
    dataset = json.loads((DATA/'capen-area-demo-v2.json').read_text(encoding='utf-8'))
    dataset.update(id='ub-north-estimated-v3', name='UB North Campus estimated routing model',
                   schemaVersion=3, status='estimated-unverified', areas=[])
    buildings = {b['id']: b for b in dataset['buildings']}
    nodes = {n['id']: n for n in dataset['nodes']}

    def node(identifier, label, x, y, space, building=None, key=None, destination=False):
        item = dict(id=identifier, label=label, building=building, x=x, y=y,
                    floorId=f'{building}:{key}' if building else None, spaceType=space,
                    kind='destination' if destination else 'entrance' if space=='entrance' else 'junction',
                    verification='unverified')
        dataset['nodes'].append(item)
        nodes[identifier] = item

    def edge(identifier, a, b, label, kind, meters, seconds=None, source=None):
        dataset['edges'].append(dict(id=identifier, a=a, b=b, label=label, connectionType=kind,
            baseTimeS=seconds if seconds is not None else round(meters/1.25),
            lengthM=meters, outdoorM=meters if kind=='outdoor' else 0, points=None,
            direction='both', verification='unverified', accessibility='unverified',
            weightSource='estimate', topologySource=source or 'modeled'))

    def outdoor(a, b, label):
        u, v = nodes[a], nodes[b]
        meters = max(10, round(math.hypot(u['x']-v['x'], u['y']-v['y'])*0.45/5)*5)
        edge(f'walk-{a}-{b}', a, b, label, 'outdoor', meters)

    def add_floor(building, key, order, reference=None, approach=False):
        floor = dict(id=f'{building}:{key}', buildingId=building, key=key, level=order,
                     label='Public approach' if approach else 'Ground' if key=='G' else
                     'Basement' if key=='B' else f'Level {key}', verification='unverified',
                     geometryStatus='schematic', labelBasis='public-reference' if reference else 'modeled')
        if reference:
            floor['sourceUrl'] = reference
        dataset['floors'].append(floor)

    def indoor_level(building, key, order, previous, reference=None):
        b = buildings[building]
        x, y = b['x'], b['y']
        add_floor(building,key,order,reference)
        prefix = f'{building}-{key}'
        for suffix, label, dx, dy, space in [
            ('hall','Corridor junction',0,20,'corridor-junction'),
            ('stairs','Stair landing',-30,1,'stairs-landing'),
            ('lift','Elevator landing',30,1,'elevator-landing'),
            ('place','Public destination (estimated)',0,45,'public-place'),
        ]:
            node(f'{prefix}-{suffix}',f"{b['short']} · {label}",x+dx,y+dy,space,
                 building,key,destination=suffix=='place')
        for suffix in ('stairs','lift','place'):
            edge(f'{prefix}-{suffix}-access',f'{prefix}-hall',f'{prefix}-{suffix}',
                 'Estimated corridor','corridor',18)
        if previous is not None:
            for suffix, kind, time in [('stairs','stairs',28),('lift','elevator',42)]:
                edge(f'{building}-{previous}-{key}-{suffix}',f'{building}-{previous}-{suffix}',
                     f'{prefix}-{suffix}',f'Modeled {kind} between {previous} and {key}',kind,4,time)

    deferred_approaches = []
    for area, name, anchor, x, y, existing, additions in AREAS:
        dataset['areas'].append(dict(id=area, name=name, sourceUrl=SOURCE_BY_AREA.get(area,CAMPUS_MAP)))
        for identifier in existing:
            buildings[identifier]['areaId'] = area
            buildings[identifier]['coverage'] = 'modeled-interior'
        hub = f'area-{area}'
        node(hub,f'{name} · outdoor junction',x,y,'outdoor-junction')
        outdoor(anchor,hub,f'Estimated walk to {name}')
        for identifier, name, x, y, upper_levels in additions:
            half_width = 62
            buildings[identifier] = dict(id=identifier,name=name,short=name,x=x,y=y,
                points=f'{x-half_width},{y-35} {x+half_width},{y-35} {x+half_width},{y+65} {x-half_width},{y+65}',
                campusId='ub-north',areaId=area,coverage='modeled-interior' if upper_levels else 'public-approach',
                verification='unverified',geometryStatus='schematic',sourceUrl=SOURCE_BY_AREA.get(area,PROFILES))
            approach = f'{identifier}-approach'
            node(approach,f'{name} · public approach',x,y+61,'outdoor-junction',destination=True)
            approach_hub = {'south-lake':'area-greiner','creekside':'area-ellicott'}.get(identifier,hub)
            deferred_approaches.append((approach_hub,approach,f'Estimated walk to {name}'))
            if not upper_levels:
                add_floor(identifier,'G',0,approach=True)
                node(f'{identifier}-lobby',f'{name} · outdoor arrival',x,y+46,'approach-point',identifier,'G',True)
                outdoor(approach,f'{identifier}-lobby',f'{name} outdoor arrival')
                continue
            indoor_level(identifier,'G',0,None)
            node(f'{identifier}-door',f'{name} · modeled public entrance',x-22,y+54,'entrance',identifier,'G')
            outdoor(approach,f'{identifier}-door',f'{name} entrance approach')
            edge(f'{identifier}-door-hall',f'{identifier}-door',f'{identifier}-G-hall','Estimated entrance corridor','corridor',12)
            for number in range(1,upper_levels+1):
                indoor_level(identifier,str(number),number,'G' if number==1 else str(number-1))
    for a,b,label in deferred_approaches:
        outdoor(a,b,label)
    for a,b in [('engineering','greiner'),('ellicott','greiner'),('clemens','alumni'),
                ('science','governors'),('beane','villages'),('park','hochster'),('park','clemens')]:
        outdoor(f'area-{a}',f'area-{b}','Estimated district walkway')

    # Published floor labels are tracked independently from all modeled geometry.
    references = {
        'capen': ('G 1 2 3 4','https://library.buffalo.edu/use/floor-plans/silverman.html'),
        'lockwood': ('B 1 2 3 4 5','https://library.buffalo.edu/use/floor-plans/lockwood.html'),
        'obrian': ('2 3 4 5 6 7','https://library.buffalo.edu/use/floor-plans/law.html'),
        'student_union': ('1 2 3','https://www.buffalo.edu/vpsl/professional-development-day.html'),
    }
    for building,(keys,url) in references.items():
        for key in keys.split():
            floor = next((f for f in dataset['floors'] if f['id']==f'{building}:{key}'),None)
            source = CAPEN_DIRECTIONS if building=='capen' and key in ('G','2') else url
            if building=='capen' and key in ('1','4'):
                source = 'https://library.buffalo.edu/use/floor-plans/special.html' if key=='4' else None
            if floor:
                if source:
                    floor.update(labelBasis='public-reference',sourceUrl=source)
            else:
                order = -1 if key=='B' else int(key)
                previous = 'G' if key=='B' else str(order-1)
                indoor_level(building,key,order,previous,source)
    for floor in dataset['floors']:
        floor.setdefault('labelBasis','modeled')
    for b in buildings.values():
        b.pop('floorModel',None)
    node('capen-career-design','Capen · Career Design Center (Suite 259)',1080,485,
         'public-place','capen','2',True)
    nodes['capen-career-design']['sourceUrl'] = CAPEN_DIRECTIONS
    edge('capen-career-hall','capen-2-hall','capen-career-design',
         'Career Design Center approach (estimated)','corridor',20,source=CAPEN_DIRECTIONS)
    for item in dataset['edges']:
        item.setdefault('topologySource','modeled')
    dataset['buildings'] = list(buildings.values())
    dataset['provenance'].update(note='Public references establish selected names, floor labels and wayfinding cues. All geometry, edge lengths, travel times and current passage availability remain modeled or unverified.',
                                 campusMap=CAMPUS_MAP, capenDirections=CAPEN_DIRECTIONS)
    return dataset


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    dataset = build()
    contents = json.dumps(dataset,ensure_ascii=False,indent=2)+'\n'
    if parser.parse_args().check:
        if OUTPUT.read_text(encoding='utf-8') != contents:
            raise SystemExit('North Campus dataset differs from its generator.')
    else:
        OUTPUT.write_text(contents,encoding='utf-8')
    print({key:len(dataset[key]) for key in ('areas','buildings','floors','nodes','edges')})


if __name__=='__main__':
    main()
