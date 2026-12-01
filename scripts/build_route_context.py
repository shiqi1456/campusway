"""Correct campus-core handoffs and give route segments explicit environments."""
import argparse
import json

from build_ellicott_expansion import OUTPUT as BASE
from build_mapped_campus import ROOT
from build_union_passages import model_helpers

OUTPUT = ROOT/'data/datasets/north-campus-context-v10.json'
GROUND = ('https://www.buffalo.edu/pss/news-home/gen_news.host.html/content/shared/university/news/'
          'ub-reporter-articles/stories/2020/01/owc-construction-update.detail.html')
UPPER = 'https://www.buffalo.edu/ubnow/stories/2021/10/owc-360-views.html'
HISTORICAL_ACCESS = ('https://www.buffalo.edu/ubnow/working/obituaries.host.html/content/shared/university/news/'
                     'ub-reporter-articles/briefs/2020/01/cafe-construction-closures.detail.html')
NORTON_BRIDGE = ('https://www.buffalo.edu/ubnow/research.host.html/content/shared/university/news/'
                 'news-center-releases/1997/09/3957.detail.html')
LAW = 'https://www.law.buffalo.edu/about/consumer-information/facilities.html'


def build():
    data = json.loads(BASE.read_text(encoding='utf-8'))
    nodes, place, link = model_helpers(data)
    buildings = {b['id']: b for b in data['buildings']}
    # Align the affected schematic nodes to the mapped building footprints.
    coordinates = {
        'cp-lobby': (1044, 480), 'cp-east': (1119, 418), 'cp-west': (1009, 477), 'cp-south': (1069, 510),
        'capen-2-study': (1066, 497), 'capen-career-design': (1098, 486),
        'n-west': (1125, 418), 'n-lobby': (1194, 414), 'n-south': (1205, 437), 'n-east': (1248, 417),
        'norton-G-lift': (1218, 400), 'norton-1-lift': (1218, 400), 'norton-2-lift': (1218, 400),
        'norton-2-hall': (1194, 420), 'norton-2-study': (1210, 431),
        'o-lobby': (1272, 546), 'o-north': (1264, 509), 'o-east': (1347, 545),
        'obrian-G-stairs': (1241, 525), 'obrian-1-stairs': (1241, 525), 'obrian-2-stairs': (1241, 525),
        'obrian-2-hall': (1279, 537), 'obrian-2-study': (1280, 553), 'law-services': (1261, 551),
    }
    for identifier, (x, y) in coordinates.items():
        nodes[identifier].update(x=x, y=y)
    for identifier, label in (
        ('cp-east', 'Norton passage landing'), ('n-west', 'Capen passage landing'),
        ('n-south', 'South corridor junction'), ('o-north', 'North corridor junction'),
    ):
        nodes[identifier]['label'] = f'{buildings[nodes[identifier]["building"]]["short"]} · {label}'
    for key in ('cp-east', 'n-west'):
        nodes[key].update(spaceType='transfer-portal', kind='junction', sourceUrl=GROUND)
    for key in ('n-south', 'o-north'):
        nodes[key].update(spaceType='corridor-junction', kind='junction')

    data['edges'] = [e for e in data['edges'] if e['id'] not in {'capen-norton', 'norton-obrian'}]
    link('capen-norton', 'cp-east', 'n-west', 'Capen–Norton ground passage', GROUND, references=(GROUND, UPPER))
    for identifier, a, b, da, db, label, sources, note in (
        ('capen-norton-l2', 'capen-2-hall', 'norton-2-hall', (53, -67), (-70, -2),
         'Capen–Norton Level 2 passage', (UPPER, HISTORICAL_ACCESS),
         'Historical floor evidence. Current availability is unverified.'),
        ('norton-obrian-l2', 'norton-2-hall', 'obrian-2-hall', (24, 17), (-22, -27),
         'Norton–O’Brian Level 2 bridge', (NORTON_BRIDGE, LAW),
         'Bridge geometry is estimated.'),
    ):
        pa, pb = f'{identifier}-a', f'{identifier}-b'
        place(pa, a, da, label, sources[0], 'transfer-portal')
        place(pb, b, db, label, sources[1], 'transfer-portal')
        link(f'{identifier}-a-access', a, pa, 'Corridor to passage', sources[0])
        link(f'{identifier}-b-access', pb, b, 'Corridor from passage', sources[1])
        link(identifier, pa, pb, label, sources[0], references=sources)
        data['edges'][-1]['evidenceNote'] = note

    for node in nodes.values():
        building = buildings.get(node['building'])
        outside = (not building or building['coverage']=='public-approach' or
                   node.get('spaceType')=='approach-point' or node['id'] in ('fargo-lobby', 'c3-arrival'))
        door = (node.get('spaceType')=='entrance' and node.get('geometryBasis')=='osm' or
                node['id']=='lockwood-l2-public-entry')
        node['routeContext'] = 'outdoor' if outside else 'entrance' if door else 'indoor'
    for edge in data['edges']:
        a, b = nodes[edge['a']], nodes[edge['b']]
        tags = edge.get('osmTags', {})
        if tags.get('tunnel') in ('yes', 'building_passage'):
            edge.update(environment='covered', outdoorM=0)
        elif (edge['id']=='lockwood-l2-outdoor-approach' or
              edge.get('geometryBasis')=='estimate' and edge.get('connectionType')=='corridor' and
              a['routeContext']!=b['routeContext']):
            edge['environment'] = 'entrance'
        else:
            edge['environment'] = 'outdoor' if edge['outdoorM'] else 'indoor'
        if edge.get('points') and (a['id'] in coordinates or b['id'] in coordinates):
            edge['points'][0] = [a['x'], a['y']]
            edge['points'][-1] = [b['x'], b['y']]

    data.update(id='ub-north-context-v10', schemaVersion=10, name='UB North Campus environment-aware route graph')
    data['provenance']['floorTransferReferences'] += [GROUND, UPPER, HISTORICAL_ACCESS, NORTON_BRIDGE, LAW]
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    data = build()
    contents = json.dumps(data, ensure_ascii=False, separators=(',', ':'))+'\n'
    if parser.parse_args().check:
        if OUTPUT.read_text(encoding='utf-8') != contents:
            raise SystemExit('Route context dataset differs from its generator.')
    else:
        OUTPUT.write_text(contents, encoding='utf-8', newline='\n')
    print({key: len(data[key]) for key in ('areas', 'buildings', 'floors', 'nodes', 'edges')})


if __name__ == '__main__':
    main()
