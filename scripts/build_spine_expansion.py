"""Add the Commons branch and floor-specific Bell and Furnas passages."""
import argparse
import json

from build_mapped_campus import ROOT, UB_ACCESS
from build_union_passages import OUTPUT as BASE, model_helpers

OUTPUT = ROOT/'data/datasets/north-campus-spine-v7.json'
COMMONS_BRIDGE = ('https://www.buffalo.edu/grad/news.host.html/content/shared/university/news/'
                  'ub-reporter-articles/stories/2024/08/student-union-reno-fall-update.detail.html')
COMMONS_ARCHIVE = 'https://library.buffalo.edu/specialcollections/archives/ubhistory/campuses/detail.html?ID=77'
COMMONS_LEVELS = ('https://www.buffalo.edu/content/dam/www/administrative-services/BusinessDay/'
                  'ub-business-day-2025/presentations/UB%20Foundation%20Exploring%20Its%20Capabilities.pdf#page=11')
BELL_HISTORY = 'https://www.buffalo.edu/ubreporter/archive/vol38/vol38n30/articles/PlazaConstruction.html'
ENGINEERING_LEVELS = 'https://engineering.buffalo.edu/home/internal/communications/creative-services.html'
WALKTHROUGH = 'https://www.reddit.com/r/UBreddit/comments/z1cbv0/'
KNOX_WALKTHROUGH = 'https://ubstudenttip.wordpress.com/2012/09/21/academic-spine/'
KNOX_TOUR = 'https://www.youtube.com/watch?v=IKYCW90Jv1w&t=290s'


def build():
    data = json.loads(BASE.read_text(encoding='utf-8'))
    nodes, add_place, link = model_helpers(data)
    data['edges'] = [e for e in data['edges'] if e['id'] not in {'bell-union', 'furnas-bell'}]

    # The Commons has two physical levels. Preserve member IDs while naming
    # the existing upper level by the public floor number.
    upper = next(floor for floor in data['floors'] if floor['id'] == 'ub-commons:1')
    upper.update(id='ub-commons:2', key='2', label='Level 2', labelBasis='public-reference',
                 sourceUrl=COMMONS_LEVELS)
    for node in nodes.values():
        if node['floorId'] == 'ub-commons:1':
            node['floorId'] = upper['id']
    nodes['ub-commons-1-place'].update(label='UB Commons · Upper atrium', sourceUrl=COMMONS_LEVELS)
    nodes['ub-commons-G-place'].update(label='UB Commons · Lower atrium', sourceUrl=COMMONS_LEVELS)

    data['floors'].append(dict(id='bell:3', buildingId='bell', key='3', level=3, label='Level 3',
        labelBasis='public-reference', sourceUrl=ENGINEERING_LEVELS, referenceSheetIds=[],
        geometryStatus='schematic', verification='unverified'))
    for suffix, role, label, seconds in (
        ('stairs', 'stairs-landing', 'Stair landing', 28), ('lift', 'elevator-landing', 'Elevator landing', 42)
    ):
        add_place(f'bell-3-{suffix}', f'bell-2-{suffix}', (0, 0), label, ENGINEERING_LEVELS, role, floor='bell:3')
        link(f'bell-2-3-{suffix}', f'bell-2-{suffix}', f'bell-3-{suffix}', f'Modeled {label.lower()} between Levels 2 and 3',
             ENGINEERING_LEVELS, kind='stairs' if suffix=='stairs' else 'elevator', vertical_seconds=seconds)
    add_place('bell-3-hall', 'bell-2-hall', (0, 0), 'Level 3 corridor', ENGINEERING_LEVELS,
              'corridor-junction', floor='bell:3')
    link('bell-3-stairs-access', 'bell-3-hall', 'bell-3-stairs', 'Corridor to stair landing', ENGINEERING_LEVELS)
    link('bell-3-lift-access', 'bell-3-hall', 'bell-3-lift', 'Corridor to elevator landing', ENGINEERING_LEVELS)
    add_place('bell-3-ise', 'bell-3-hall', (24, -16), 'Industrial and Structural Engineering corridor',
              ENGINEERING_LEVELS, 'public-place')
    link('bell-3-ise-access', 'bell-3-hall', 'bell-3-ise', 'Modeled engineering corridor', ENGINEERING_LEVELS)

    passages = (
        ('union-commons-l2', 'student_union-2-hall', 'ub-commons-1-hall', (58, -37), (-62, 32),
         'Student Union–UB Commons bridge', (COMMONS_BRIDGE, COMMONS_ARCHIVE, COMMONS_LEVELS)),
        ('union-bell-l2', 'student_union-2-hall', 'bell-2-hall', (-64, -32), (38, 23),
         'Student Union–Bell walkway', (BELL_HISTORY, WALKTHROUGH, ENGINEERING_LEVELS)),
        ('bell-furnas-l3-l2', 'bell-3-hall', 'furnas-2-hall', (-3, -32), (12, 26),
         'Bell–Furnas bridge', (WALKTHROUGH, ENGINEERING_LEVELS)),
    )
    for key, a, b, offset_a, offset_b, label, sources in passages:
        portal_a, portal_b = f'{key}-a', f'{key}-b'
        add_place(portal_a, a, offset_a, f'Passage to {nodes[b]["label"].split(" · ")[0]}', sources[0], 'transfer-portal')
        add_place(portal_b, b, offset_b, f'Passage to {nodes[a]["label"].split(" · ")[0]}', sources[0], 'transfer-portal')
        link(f'{key}-a-access', a, portal_a, 'Modeled corridor to passage', sources[0])
        link(f'{key}-b-access', portal_b, b, 'Modeled corridor from passage', sources[0])
        link(key, portal_a, portal_b, label, sources[0], references=sources, estimated_floor=True)

    edges = {edge['id']: edge for edge in data['edges']}
    knox = edges['knox-union-g-l1']
    knox['referenceUrls'] = knox['referenceUrls'][:2] + [KNOX_WALKTHROUGH, KNOX_TOUR, UB_ACCESS]
    knox['evidenceNote'] = ('Public directions document separate barrier-free entrances. '
                            'The Union landing number and step-free access through the tunnel remain unverified.')
    edges['union-commons-l2']['evidenceNote'] = ('UB documented a renovation closure in 2024. '
                                                'Present availability is unverified.')

    data.update(id='ub-north-spine-v7', schemaVersion=7,
                name='UB North Campus mapped pedestrian network with engineering and Commons passages')
    data['provenance']['floorTransferReferences'] += [
        COMMONS_BRIDGE, COMMONS_ARCHIVE, COMMONS_LEVELS, BELL_HISTORY, ENGINEERING_LEVELS,
        WALKTHROUGH, KNOX_WALKTHROUGH, KNOX_TOUR,
    ]
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    data = build()
    contents = json.dumps(data, ensure_ascii=False, separators=(',', ':'))+'\n'
    if parser.parse_args().check:
        if OUTPUT.read_text(encoding='utf-8') != contents:
            raise SystemExit('Spine expansion dataset differs from its generator.')
    else:
        OUTPUT.write_text(contents, encoding='utf-8', newline='\n')
    print({key: len(data[key]) for key in ('areas', 'buildings', 'floors', 'nodes', 'edges')})


if __name__ == '__main__':
    main()
