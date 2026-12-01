"""Anchor schematic nodes to building outlines and review legacy passages."""
import argparse
from functools import lru_cache
from heapq import heappop, heappush
import json
from math import dist, hypot

from build_route_context import GROUND, OUTPUT as BASE
from build_mapped_campus import ROOT
from build_union_passages import model_helpers

OUTPUT = ROOT/'data/datasets/north-campus-audited-v11.json'
DIAGRAM = 'https://cse.buffalo.edu/~nasrinak/cse331/spr22/lectures/lect11.pdf#page=12'
ACCESS = 'https://www.buffalo.edu/studentlife/who-we-are/departments/accessibility/about-us.html'
KNOX = 'https://www.buffalo.edu/career/about/directions.html'
LAW_TOUR = 'https://www.law.buffalo.edu/content/dam/law/content/internal_resources/Self-Guided-Tour.pdf#page=1'
DEFERRED = {
    'bonner-norton': ('bonner', 'norton'),
    'jarvis-furnas': ('jarvis', 'furnas'),
}


def outline(building):
    return [tuple(map(float, item.split(','))) for item in building['points'].split()]


def inside(point, polygon):
    x, y = point
    crossings = sum((ay>y)!=(by>y) and x<(bx-ax)*(y-ay)/(by-ay)+ax
                    for (ax, ay), (bx, by) in zip(polygon, polygon[1:]+polygon[:1]))
    return crossings % 2 == 1


def nearest_inside(point, polygon, *, inset_boundary=False):
    if not inset_boundary and inside(point, polygon):
        return point
    candidates = []
    for (ax, ay), (bx, by) in zip(polygon, polygon[1:]+polygon[:1]):
        dx, dy = bx-ax, by-ay
        length = hypot(dx, dy)
        if not length:
            continue
        position = max(0, min(1, ((point[0]-ax)*dx + (point[1]-ay)*dy)/length**2))
        # Move a small distance away from the boundary, accounting for
        # concave outlines and either polygon winding direction.
        inset = min(1.8, length/4)
        position = max(inset/length, min(1-inset/length, position))
        x, y = ax+position*dx, ay+position*dy
        candidates.extend(candidate for candidate in (
            (x-inset*dy/length, y+inset*dx/length), (x+inset*dy/length, y-inset*dx/length),
        ) if inside(candidate, polygon))
    if not candidates:
        raise ValueError('Building outline has no usable interior point.')
    return min(candidates, key=lambda candidate: round(dist(point, candidate), 8))


def point(node):
    return (node['x'], node['y'])


def crosses_outline(a, b, polygon):
    dx, dy = b[0]-a[0], b[1]-a[1]
    cuts = {0.0, 1.0}
    for (x, y), (end_x, end_y) in zip(polygon, polygon[1:]+polygon[:1]):
        ex, ey = end_x-x, end_y-y
        determinant = dx*ey-dy*ex
        if abs(determinant)<1e-10:
            continue
        t = ((x-a[0])*ey-(y-a[1])*ex)/determinant
        u = ((x-a[0])*dy-(y-a[1])*dx)/determinant
        if 0<t<1 and 0<=u<=1:
            cuts.add(t)
    stops = sorted(cuts)
    for left, right in zip(stops, stops[1:]):
        middle = (left+right)/2
        if not inside((a[0]+dx*middle, a[1]+dy*middle), polygon):
            return True
    return False


@lru_cache(maxsize=None)
def corridor_shape(a, b, polygon):
    if not crosses_outline(a, b, polygon):
        return (a, b)
    points = [a, b, *dict.fromkeys(nearest_inside(vertex, polygon, inset_boundary=True) for vertex in polygon)]
    distances = {0: 0}
    parents = {}
    queue = [(0, 0)]
    while queue:
        cost, index = heappop(queue)
        if cost != distances[index]:
            continue
        if index == 1:
            path = [b]
            while index:
                index = parents[index]
                path.append(points[index])
            return tuple(reversed(path))
        for neighbor, target in enumerate(points):
            candidate = round(cost+dist(points[index], target), 8)
            if candidate < distances.get(neighbor, float('inf')) and not crosses_outline(points[index], target, polygon):
                distances[neighbor] = candidate
                parents[neighbor] = index
                heappush(queue, (candidate, neighbor))
    return None


def repair_corridor_display(data, nodes, polygons):
    def separate(node, placement):
        polygon = polygons[node['building']]
        x, y = point(node)
        occupied = [point(n) for n in nodes.values() if n['floorId']==node['floorId'] and n is not node]
        for dx, dy in ((0,9), (9,0), (0,-9), (-9,0), (9,9), (-9,-9), (9,-9), (-9,9)):
            candidate = (x+dx, y+dy)
            if (inside(candidate, polygon) and all(dist(candidate, other)>2 for other in occupied)
                    and not crosses_outline(point(node), candidate, polygon)):
                node.update(x=round(candidate[0], 5), y=round(candidate[1], 5), schematicPlacement=placement)
                break

    occupied = set()
    for node in nodes.values():
        if node['routeContext']!='indoor':
            continue
        x, y = point(node)
        coordinate = (node['floorId'], round(x, 2), round(y, 2))
        if coordinate in occupied:
            separate(node, 'separated-marker')
        x, y = point(node)
        occupied.add((node['floorId'], round(x, 2), round(y, 2)))

    corridors = [edge for edge in data['edges'] if edge['environment']=='indoor' and
        nodes[edge['a']]['floorId']==nodes[edge['b']]['floorId']]
    for edge in corridors:
        a, b = nodes[edge['a']], nodes[edge['b']]
        goal = b if b['kind']=='destination' else a if a['kind']=='destination' else None
        if goal and dist(point(a), point(b))<1:
            separate(goal, 'separated-destination')

    for edge in data['edges']:
        a, b = nodes[edge['a']], nodes[edge['b']]
        if edge.get('points') and edge.get('geometryBasis')!='osm':
            edge['points'][0] = list(point(a))
            edge['points'][-1] = list(point(b))
    for edge in corridors:
        a, b = nodes[edge['a']], nodes[edge['b']]
        polygon = tuple(polygons[a['building']])
        points = edge.get('points') or (point(a), point(b))
        if any(crosses_outline(p, q, polygon) for p, q in zip(points,points[1:])):
            shape = corridor_shape(point(a), point(b), polygon)
            if shape:
                edge['points'] = [[round(value, 5) for value in p] for p in shape]
                edge['schematicPlacement'] = 'inside-building-outline'

def build():
    data = json.loads(BASE.read_text(encoding='utf-8'))
    nodes, place, link = model_helpers(data)
    polygons = {b['id']: outline(b) for b in data['buildings']}
    for node in nodes.values():
        if node['routeContext']!='indoor' or node.get('geometryBasis')=='osm':
            continue
        original = point(node)
        x, y = nearest_inside(original, polygons[node['building']])
        if (x, y)!=original:
            node.update(x=round(x, 5), y=round(y, 5), schematicPlacement='inside-building-outline')

    plans = (
        ('talbert-link', 't-east', 'cp-west', 'Talbert–Capen ground passage', (GROUND, DIAGRAM), False),
        ('norton-knox', 'n-east', 'k-west', 'Norton–Knox lower passage', (KNOX, DIAGRAM), True),
        ('nsc-talbert', 'nsc-east', 't-lobby', 'Natural Sciences–Talbert lower passage', (ACCESS, DIAGRAM), True),
        ('obrian-baldy', 'obrian-2-hall', 'baldy-2-hall', 'O’Brian–Baldy Level 2 walkway', (LAW_TOUR, DIAGRAM), True),
    )
    removed = {spec[0] for spec in plans} | DEFERRED.keys()
    data['edges'] = [edge for edge in data['edges'] if edge['id'] not in removed]
    for identifier, a, b, label, sources, inferred in plans:
        old_a, old_b = nodes[a], nodes[b]
        portals = []
        for suffix, nearby, across in (('a', old_a, old_b), ('b', old_b, old_a)):
            portal_id = f'{identifier}-portal-{suffix}'
            now_x, now_y = point(nearby)
            dx, dy = across['x']-now_x, across['y']-now_y
            length = hypot(dx, dy) or 1
            # Approach the shared boundary from each building's own corridor.
            x, y = nearest_inside((now_x+dx*9/length, now_y+dy*9/length), polygons[nearby['building']])
            place(portal_id, nearby['id'], (x-now_x, y-now_y), label, sources[0], 'transfer-portal')
            nodes[portal_id]['routeContext'] = 'indoor'
            link(f'{identifier}-access-{suffix}', nearby['id'], portal_id, 'Modeled passage approach', sources[0])
            data['edges'][-1]['environment'] = 'indoor'
            portals.append(portal_id)
        link(identifier, *portals, label, sources[0], references=sources, estimated_floor=inferred)
        data['edges'][-1]['environment'] = 'indoor'

    repair_corridor_display(data, nodes, polygons)
    data['provenance']['deferredPassages'] = [
        {'id': key, 'buildings': list(pair), 'sourceUrl': DIAGRAM, 'reason': 'Landing floors remain unconfirmed.'}
        for key, pair in DEFERRED.items()
    ]
    data['provenance']['floorTransferReferences'] += [DIAGRAM, ACCESS, KNOX, LAW_TOUR]
    data.update(id='ub-north-audited-v11', schemaVersion=11, name='UB North Campus audited route graph')
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    data = build()
    contents = json.dumps(data, ensure_ascii=False, separators=(',', ':'))+'\n'
    if parser.parse_args().check:
        if OUTPUT.read_text(encoding='utf-8') != contents:
            raise SystemExit('Audited dataset differs from its generator.')
    else:
        OUTPUT.write_text(contents, encoding='utf-8', newline='\n')
    print({key: len(data[key]) for key in ('areas', 'buildings', 'floors', 'nodes', 'edges')})


if __name__=='__main__':
    main()
