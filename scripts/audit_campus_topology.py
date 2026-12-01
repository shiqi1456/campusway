"""Check every node and edge and write an inspectable campus audit CSV."""
import argparse
from collections import Counter, defaultdict
import csv
import io
import json
from math import dist
import sys

from build_audited_campus import OUTPUT, crosses_outline, inside, outline, point
from build_mapped_campus import ROOT

sys.path.insert(0, str(ROOT))
from backend.hierarchy import validate_hierarchy
from backend.routing import Graph

REPORT = ROOT/'data/audits/north-campus-topology-v11.csv'


def audit(dataset):
    validate_hierarchy(dataset)
    graph = Graph(dataset)
    polygons = {building['id']: outline(building) for building in dataset['buildings']}
    nodes, edges = graph.nodes, graph.edges
    issues = Counter()
    rows = []

    def reachable(adjacent):
        seen = {'cp-lobby'}
        pending = list(seen)
        while pending:
            for neighbor, _ in adjacent[pending.pop()]:
                if neighbor not in seen:
                    seen.add(neighbor)
                    pending.append(neighbor)
        return seen

    forward, backward = reachable(graph.outgoing), reachable(graph.incoming)
    coordinate_counts = Counter((node['floorId'], round(node['x'], 2), round(node['y'], 2))
                                for node in nodes.values() if node['routeContext']=='indoor')
    for node in nodes.values():
        identifier, building = node['id'], node['building']
        checks = []
        if node['routeContext']=='indoor' and not inside(point(node), polygons[building]):
            checks.append('indoor-node-outside-outline')
        if (node['routeContext']=='indoor' and
            coordinate_counts[(node['floorId'], round(node['x'], 2), round(node['y'], 2))]>1):
            checks.append('overlapping-indoor-markers')
        if identifier not in forward or identifier not in backward:
            checks.append('limited-directed-reachability')
        if not graph.incoming[identifier] and not graph.outgoing[identifier]:
            checks.append('isolated-node')
        issues.update(checks)
        rows.append(('node', identifier, building, node['floorId'], '', '', node['routeContext'],
                     node.get('schematicPlacement', ''), '; '.join(checks), node.get('sourceUrl', '')))

    parallel = defaultdict(list)
    for edge in edges.values():
        parallel[tuple(sorted((edge['a'], edge['b'])))].append(edge['id'])
    for edge in edges.values():
        a, b = nodes[edge['a']], nodes[edge['b']]
        shape = edge.get('points') or [point(a), point(b)]
        checks = []
        if a['id']==b['id']:
            checks.append('self-loop')
        if dist(shape[0], point(a))>0.01 or dist(shape[-1], point(b))>0.01:
            checks.append('polyline-endpoint-mismatch')
        if edge['environment']=='indoor' and a['floorId']==b['floorId']:
            if any(crosses_outline(p, q, polygons[a['building']]) for p,q in zip(shape,shape[1:])):
                checks.append('interior-line-crosses-outline')
            if dist(point(a),point(b))<1:
                checks.append('coincident-indoor-endpoints')
        pair = parallel[tuple(sorted((a['id'], b['id'])))]
        if len(pair)>1:
            for other_id in pair:
                if other_id==edge['id']:
                    continue
                other = edges[other_id]
                equal_shape = other.get('points') in (shape, shape[::-1])
                checks.append('duplicate-polyline' if equal_shape else 'distinct-parallel-route')
                break
        issues.update(checks)
        placement = edge.get('schematicPlacement') or edge.get('topologySource') or edge.get('geometryBasis')
        rows.append(('edge', edge['id'], a['floorId'], b['floorId'], a['id'], b['id'],
                     edge['environment'], placement, '; '.join(checks), edge.get('sourceUrl', '')))
    for passage in dataset['provenance']['deferredPassages']:
        rows.append(('deferred passage', passage['id'], *passage['buildings'], '', '', 'indoor', '',
                     passage['reason'], passage['sourceUrl']))
    return rows, issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    rows, findings = audit(json.loads(OUTPUT.read_text(encoding='utf-8')))
    hard_failures = {'indoor-node-outside-outline', 'overlapping-indoor-markers', 'isolated-node', 'self-loop', 'polyline-endpoint-mismatch',
                     'duplicate-polyline', 'interior-line-crosses-outline'}
    if hard_failures.intersection(findings):
        raise SystemExit(f'Unresolved topology or geometry checks: {dict(findings)}')
    output = io.StringIO()
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(('record_type', 'id', 'owner_or_origin_floor', 'floor_or_destination_floor', 'origin_node',
                     'destination_node', 'environment', 'placement_or_topology', 'review_finding', 'source_url'))
    writer.writerows(rows)
    contents = output.getvalue()
    if args.check:
        if REPORT.read_text(encoding='utf-8') != contents:
            raise SystemExit('Topology audit report differs from the active dataset.')
    else:
        REPORT.parent.mkdir(exist_ok=True)
        REPORT.write_text(contents, encoding='utf-8', newline='\n')
    print(dict(Counter(row[0] for row in rows)), dict(findings))


if __name__=='__main__':
    main()
