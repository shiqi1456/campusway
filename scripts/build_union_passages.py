"""Add the Student Union bridge and Knox Tunnel to the preserved v5 graph."""
import argparse
import json

from build_floor_transfers import OUTPUT as BASE, PLAN_2
from build_mapped_campus import ROOT, geometric_length

OUTPUT = ROOT/'data/datasets/north-campus-union-v6.json'
KNOX_MAP = 'https://scienceexplorationday.us/wp-content/uploads/2025/06/SED_Maps_8_5x11.pdf'
UNION_TUNNEL = 'https://www.buffalo.edu/studentlife/who-we-are/departments/student-unions/non-academic-event-reservations.html'
UNION_LOWER = 'https://ubstudenttip.wordpress.com/2012/09/'
BRIDGE_PHOTO = 'https://www.buffalo.edu/ubnow/ub-seen/photos/2023/11/Eye-spy-UB-139-answer.html'


def model_helpers(data):
    nodes = {n['id']: n for n in data['nodes']}
    buildings = {b['id']: b['short'] for b in data['buildings']}

    def add_place(identifier, anchor, offset, label, source, role, *, floor=None):
        neighbor = nodes[anchor]
        node = dict(id=identifier, building=neighbor['building'], floorId=floor or neighbor['floorId'],
                    label=f'{buildings[neighbor["building"]]} · {label}', spaceType=role,
                    kind='destination' if role == 'public-place' else 'junction',
                    x=round(neighbor['x']+offset[0], 5), y=round(neighbor['y']+offset[1], 5),
                    verification='unverified', geometryBasis='estimate', sourceUrl=source)
        nodes[identifier] = node
        data['nodes'].append(node)

    def link(identifier, a, b, label, source, *, references=(), estimated_floor=False, kind='corridor',
             vertical_seconds=None):
        points = [[nodes[key]['x'], nodes[key]['y']] for key in (a, b)]
        meters = 4 if vertical_seconds is not None else max(1, geometric_length(points))
        edge = dict(id=identifier, a=a, b=b, label=label, points=points, lengthM=meters, outdoorM=0,
                    baseTimeS=vertical_seconds if vertical_seconds is not None else round(meters/1.25, 3),
                    direction='both', verification='unverified',
                    geometryBasis='estimate', accessibility='unverified', weightSource='estimate',
                    sourceUrl=source, connectionType=kind)
        if references:
            edge.update(connectionType='building-passage', fromFloorId=nodes[a]['floorId'], toFloorId=nodes[b]['floorId'],
                        referenceUrls=list(references),
                        topologySource='public-reference-inferred-floor' if estimated_floor else 'public-floor-reference')
        data['edges'].append(edge)
    return nodes, add_place, link


def build():
    data = json.loads(BASE.read_text(encoding='utf-8'))
    maps = json.loads((ROOT/'editor/maps.json').read_text(encoding='utf-8'))['maps']
    union_maps = {sheet['floor']: sheet['source_url'] for sheet in maps if sheet['id'].startswith('student-union-')}
    removed_edges = {'knox-union', 'lockwood-l2-union-reference-access'}
    data['edges'] = [e for e in data['edges'] if e['id'] not in removed_edges]
    data['nodes'] = [n for n in data['nodes'] if n['id'] != 'lockwood-l2-union-reference']
    _, add_place, link = model_helpers(data)

    knox, union1 = 'knox-g-union-portal', 'union-l1-knox-portal'
    add_place(knox, 'k-east', (12, -18), 'Knox Tunnel to Student Union', KNOX_MAP, 'transfer-portal')
    add_place(union1, 'student_union-1-hall', (-88, 35), 'Knox Tunnel to Knox Hall', UNION_TUNNEL, 'transfer-portal')
    link('knox-g-union-access', 'k-east', knox, 'Knox ground corridor to tunnel', KNOX_MAP)
    link('union-l1-knox-access', union1, 'student_union-1-hall', 'Student Union Level 1 tunnel corridor', union_maps['1'])
    link('knox-union-g-l1', knox, union1, 'Knox Tunnel', UNION_TUNNEL,
         references=(UNION_TUNNEL, KNOX_MAP, UNION_LOWER), estimated_floor=True)

    union3, library = 'union-l3-lockwood-portal', 'lockwood-l2-union-portal'
    add_place(union3, 'student_union-3-hall', (-26, 52), 'Bridge to Lockwood', union_maps['3'], 'transfer-portal')
    add_place(library, 'lockwood-2-hall', (-40, -43), 'Bridge to Student Union', PLAN_2, 'transfer-portal')
    link('union-l3-lockwood-access', 'student_union-3-lift', union3, 'Student Union elevator to bridge', union_maps['3'])
    link('lockwood-l2-union-access', library, 'lockwood-2-hall', 'Bridge to library corridor', PLAN_2)
    link('union-lockwood-l3-l2', union3, library, 'Student Union–Lockwood bridge', BRIDGE_PHOTO,
         references=(union_maps['3'], PLAN_2, BRIDGE_PHOTO))

    for identifier, anchor, offset, label, source, role in (
        ('knox-g-lecture-20', 'k-lobby', (20, 27), 'Lecture Room 20', KNOX_MAP, 'public-place'),
        ('knox-l1-union-reference', 'knox-1-hall', (35, 0), 'Direction toward Student Union (connection unconfirmed)',
         KNOX_MAP, 'direction-reference'),
        ('union-l1-welcome', 'student_union-1-hall', (31, -17), 'Welcome Center', union_maps['1'], 'public-place'),
        ('union-l2-social-hall', 'student_union-2-hall', (-34, 15), 'Social Hall (215)', union_maps['2'], 'public-place'),
        ('union-l3-room-306', union3, (20, -16), 'Room 306', union_maps['3'], 'public-place'),
    ):
        add_place(identifier, anchor, offset, label, source, role)
        link(f'{identifier}-access', anchor, identifier, 'Modeled interior corridor', source)

    data.update(id='ub-north-union-v6', schemaVersion=6,
                name='UB North Campus mapped pedestrian network with Student Union passages')
    data['provenance']['floorTransferReferences'] += [UNION_TUNNEL, KNOX_MAP, UNION_LOWER, BRIDGE_PHOTO, *union_maps.values()]
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    data = build()
    contents = json.dumps(data, ensure_ascii=False, separators=(',', ':'))+'\n'
    if parser.parse_args().check:
        if OUTPUT.read_text(encoding='utf-8') != contents:
            raise SystemExit('Student Union dataset differs from its generator.')
    else:
        OUTPUT.write_text(contents, encoding='utf-8', newline='\n')
    print({key: len(data[key]) for key in ('areas', 'buildings', 'floors', 'nodes', 'edges')})


if __name__ == '__main__':
    main()
