"""Building/floor ownership and modeled vertical topology, separate from search."""
from copy import deepcopy


def validate_hierarchy(dataset):
    if dataset.get('schemaVersion') not in (2, 3, 4, 5, 6, 7, 8, 9, 10, 11):
        raise ValueError('Unsupported campus dataset schema version.')
    has_environment = dataset['schemaVersion']>=10
    campus = dataset['campus']['id']
    buildings = {item['id']: item for item in dataset['buildings']}
    floors = {item['id']: item for item in dataset['floors']}
    nodes = {item['id']: item for item in dataset['nodes']}
    if (len(buildings)!=len(dataset['buildings']) or len(floors)!=len(dataset['floors'])
            or len(nodes)!=len(dataset['nodes'])):
        raise ValueError('Duplicate building, floor or node ID.')
    for building in buildings.values():
        if building['campusId'] != campus:
            raise ValueError('Building belongs to an unknown campus.')
    if dataset['schemaVersion']>=3:
        areas = {area['id'] for area in dataset['areas']}
        if len(areas)!=len(dataset['areas']) or any(b.get('areaId') not in areas for b in buildings.values()):
            raise ValueError('Duplicate area or unknown area for building.')
    seen_levels = set()
    for floor in floors.values():
        key = (floor['buildingId'], floor['level'])
        if floor['buildingId'] not in buildings or key in seen_levels:
            raise ValueError('Unknown floor owner or duplicate floor level.')
        seen_levels.add(key)
    for building in buildings:
        if not any(floor['buildingId']==building for floor in floors.values()):
            raise ValueError('Building has no modeled floor.')
    for node in nodes.values():
        if has_environment and node.get('routeContext') not in ('indoor', 'outdoor', 'entrance'):
            raise ValueError('Missing node route context.')
        if node['building'] is None:
            if node.get('floorId') is not None:
                raise ValueError('Outdoor node cannot belong to an indoor floor.')
        elif (node['building'] not in buildings or node.get('floorId') not in floors
              or floors[node['floorId']]['buildingId'] != node['building']):
            raise ValueError('Node floor belongs to another building or is missing.')
    for edge in dataset['edges']:
        a, b = nodes[edge['a']], nodes[edge['b']]
        if has_environment:
            environment = edge.get('environment')
            if (environment not in ('indoor', 'outdoor', 'covered', 'entrance') or
                environment in ('indoor', 'covered') and edge['outdoorM'] or
                environment == 'outdoor' and edge['outdoorM'] <= 0 or
                environment == 'indoor' and any(node['routeContext']=='outdoor' for node in (a, b))):
                raise ValueError(f'Invalid route environment for {edge["id"]}.')
        if (dataset['schemaVersion']>=11 and edge['environment']=='indoor' and
            a['building']!=b['building'] and edge.get('connectionType')!='building-passage'):
            raise ValueError(f'Indoor building change needs explicit portals for {edge["id"]}.')
        if edge.get('connectionType') == 'building-passage':
            if (a['building'] == b['building'] or
                any(n.get('spaceType') != 'transfer-portal' or not n.get('floorId') for n in (a, b)) or
                (edge.get('fromFloorId'), edge.get('toFloorId')) != (a['floorId'], b['floorId']) or
                edge.get('outdoorM') != 0 or not edge.get('sourceUrl')):
                raise ValueError('Building passage must join sourced portals on explicit floors in different buildings.')
        if edge.get('connectionType') == 'outdoor-steps':
            if any(n['building'] is not None for n in (a, b)) or edge.get('outdoorM', 0) <= 0:
                raise ValueError('Outdoor steps must join outdoor nodes and have an outdoor distance.')
        vertical = edge.get('connectionType') in ('stairs', 'elevator')
        changes_floor = a['building'] is not None and a['building']==b['building'] and a['floorId']!=b['floorId']
        if vertical != changes_floor:
            raise ValueError('Cross-floor edge must explicitly use stairs or elevator within one building.')
        if vertical and (edge.get('outdoorM', 0)!=0 or edge.get('accessibility')!='unverified'):
            raise ValueError('Modeled vertical links must be indoor and accessibility-unverified.')
        if vertical and edge['connectionType']=='stairs' and abs(floors[a['floorId']]['level']-floors[b['floorId']]['level'])!=1:
            raise ValueError('Modeled stairs must join adjacent levels.')


def hierarchy_payload(dataset):
    validate_hierarchy(dataset)
    buildings = []
    for building in dataset['buildings']:
        floors = []
        for floor in sorted((f for f in dataset['floors'] if f['buildingId']==building['id']), key=lambda f:f['level']):
            members = [deepcopy(n) for n in dataset['nodes'] if n.get('floorId')==floor['id']]
            floors.append({**deepcopy(floor), 'nodes': members})
        buildings.append({**deepcopy(building), 'floors': floors})
    return {'campus': deepcopy(dataset['campus']), 'areas': deepcopy(dataset.get('areas', [])), 'buildings': buildings,
            'outdoorNodes': [deepcopy(n) for n in dataset['nodes'] if n['building'] is None],
            'counts': {'buildings': len(buildings), 'floors': len(dataset['floors']),
                       'nodes': len(dataset['nodes']), 'edges': len(dataset['edges'])},
            'note': 'Selected levels have public references. Availability is unverified and travel times are estimated.'}


def route_levels(dataset, node_ids, route_edges=()):
    nodes = {n['id']: n for n in dataset['nodes']}
    floors = {f['id']: f for f in dataset['floors']}
    buildings = {b['id']: b for b in dataset['buildings']}
    groups = []
    for index, identifier in enumerate(node_ids):
        node = nodes[identifier]
        key = (node['building'], node.get('floorId'))
        adjacent = route_edges[max(0, index-1):index+1]
        if (node.get('routeContext')=='outdoor' or
            node.get('routeContext')=='entrance' and adjacent and
            all(edge.get('environment') in ('outdoor', 'covered') for edge in adjacent)):
            key = (None, None)
        if not groups or (groups[-1]['buildingId'], groups[-1]['floorId']) != key:
            groups.append({'buildingId': key[0], 'floorId': key[1],
                           'buildingName': buildings[key[0]]['name'] if key[0] else 'Campus outdoors',
                           'floorLabel': floors[key[1]]['label'] if key[1] else None,
                           'nodeIds': []})
        groups[-1]['nodeIds'].append(identifier)
    return groups
