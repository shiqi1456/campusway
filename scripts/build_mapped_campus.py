"""Build the campus graph from the preserved model and a licensed OSM snapshot."""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'data/osm/north-campus-pedestrian.json'
OUTPUT = ROOT/'data/datasets/north-campus-mapped-v4.json'
UB_ACCESS = 'https://www.buffalo.edu/access/physical/routes/north.html'
ATTRIBUTION = 'https://www.openstreetmap.org/copyright'
METERS_PER_DEGREE = 111195
LAT0, LON0 = 43.00095, -78.78973
SCALE = 1.8

# IDs are chosen from the snapshot. Split outlines are deliberately resolved
# here so that name matching never silently conflates different buildings.
FOOTPRINTS = {
    'bonner':94480932, 'ketter':94480935, 'bissell':262686651, 'flint':309320578,
    'morris':639157373, 'academic-center':639502156, 'fargo':639502157,
    'spaulding':639502159, 'richmond':639502160, 'red-jacket':639502161,
    'wilkeson':639502207, 'greiner':639515154, 'c3':639735054, 'roosevelt':639847558,
    'lehman':639847559, 'clinton':639847560, 'dewey':639847561, 'hadley':640044956,
    'campus-mail':640116033, 'south-lake':640295210, 'furnas':640343723,
    'jarvis':640343735, 'davis':640343736, 'ub-commons':640351229, 'bookstore':640365618,
    'alumni-arena':640374472, 'cfa':640394241, 'clemens':640399447, 'baird':640399451,
    'slee':640399456, 'park':641242695, 'jacobs-management':641242697, 'alfiero':641242699,
    'greenhouse':641685333, 'hochstetter':641685334, 'cooke':641685335, 'nsc':641690786,
    'computing':641696367, 'fronczak':641696368, 'math':641696374, 'capen':641701460,
    'talbert':641701462, 'norton':641702545, 'knox':641708787, 'obrian':641709681,
    'lockwood':641711091, 'baldy':641711093, 'student_union':641916135, 'bell':641916136,
    'murchie':671987860,
}
PRIMARY_DOORS = {'capen':1899393175, 'student_union':1900881906, 'lockwood':6856381920,
                 'greiner':6025992178, 'academic-center':6027629277, 'baldy':2409975688}
EXTRA_DOORS = {'capen':[6042768058], 'student_union':[1060725236,1899393245]}
DOOR_LABELS = {1899393175:'Mapped main entrance',6042768058:'Mapped alternate entrance',
               1900881906:'Mapped main entrance',1060725236:'Mapped south entrance',
               1899393245:'Mapped west entrance',6856381920:'Mapped west entrance'}
UB_ENTRANCE_CONTEXT = {'capen','student_union','lockwood','greiner','baldy','academic-center','evans','fargo'}
LIBRARY_PASSPORT = 'https://library.buffalo.edu/passport'
STUDY_SPACES = 'https://library.buffalo.edu/use/studyspaces.html'
PUBLIC_PLACES = [
    ('capen','2','silverman-welcome','Silverman Welcome Desk',LIBRARY_PASSPORT),
    ('capen','2','silverman-study','Silverman Individual Study Seating',STUDY_SPACES),
    ('capen','3','silverman-reading','Silverman Grand Reading Room',STUDY_SPACES),
    ('capen','4','capen-special-collections','Special Collections',LIBRARY_PASSPORT),
    ('lockwood','2','lockwood-services','Lockwood Services Desk',LIBRARY_PASSPORT),
    ('lockwood','3','lockwood-computing','Lockwood Computing Site',
     'https://www.buffalo.edu/ubit/services/computing-sites/north-campus/lockwood-3.html'),
    ('lockwood','5','lockwood-carrels','Lockwood Open Study Carrels',STUDY_SPACES),
    ('obrian','2','law-services','Law Library Services Desk',LIBRARY_PASSPORT),
]
BLOCKED_BARRIERS = {'gate','lift_gate','fence','wall','stile','turnstile','block','bollard',
                    'cycle_barrier','swing_gate','kissing_gate'}


def position(record):
    lat, lon = record[:2]
    return [round(1037+(lon-LON0)*METERS_PER_DEGREE*math.cos(math.radians(LAT0))*SCALE,5),
            round(430-(lat-LAT0)*METERS_PER_DEGREE*SCALE,5)]


def geometric_length(points):
    return round(sum(math.dist(a,b) for a,b in zip(points,points[1:]))/SCALE,3)


def main_component(ways, records):
    adjacency = defaultdict(set)
    usable = []
    for way, ids, tags in ways:
        for a,b in zip(ids,ids[1:]):
            if a==b or position(records[a])==position(records[b]):
                continue
            if any(records[key][2].get('access') in ('no','private','permit','customers') or
                   records[key][2].get('foot') in ('no','private','permit','customers') or
                   (records[key][2].get('barrier') in BLOCKED_BARRIERS and
                    records[key][2].get('foot') not in ('yes','designated','permissive') and
                    records[key][2].get('access') not in ('yes','permissive'))
                   for key in (a,b)):
                continue
            adjacency[a].add(b)
            adjacency[b].add(a)
            usable.append((way,a,b,tags))
    component = {PRIMARY_DOORS['capen']}
    pending = list(component)
    while pending:
        for neighbor in adjacency[pending.pop()]-component:
            component.add(neighbor)
            pending.append(neighbor)
    return component, adjacency, usable


def split_paths(ways, records, component, adjacency, usable, required):
    occurrences = Counter(key for _,ids,_ in ways for key in set(ids))
    permitted = {(way,a,b) for way,a,b,_ in usable}
    for way,ids,tags in ways:
        current = []
        for a,b in zip(ids,ids[1:]):
            if a not in component or (way,a,b) not in permitted:
                if len(current)>1:
                    yield way,current,tags
                current = []
                continue
            current = (current or [a]) + [b]
            if (len(adjacency[b])!=2 or occurrences[b]>1 or b in required or
                records[b][2].get('highway')=='crossing' or records[b][2].get('entrance')):
                yield way,current,tags
                current = []
        if len(current)>1:
            yield way,current,tags


def build():
    source = json.loads(SOURCE.read_text(encoding='utf-8'))
    records = {int(key):value for key,value in source['nodes'].items()}
    footprints = {key:(ids,tags) for key,ids,tags in source['buildings']}
    component, adjacency, usable = main_component(source['ways'], records)
    data = json.loads((ROOT/'data/datasets/north-campus-estimated-v3.json').read_text(encoding='utf-8'))
    data.update(id='ub-north-mapped-v4', schemaVersion=4, name='UB North Campus mapped pedestrian model',
                status='mapped-outdoors-estimated-indoors')
    buildings = {b['id']:b for b in data['buildings']}
    indoor = {n['id']:n for n in data['nodes'] if n['building']}
    data['nodes'] = list(indoor.values())
    data['edges'] = [e for e in data['edges'] if not e['outdoorM']]
    nodes = {**indoor}
    anchors, assigned, placements = {}, {}, {}

    def add_node(identifier, label, point, building=None, key=None, role='outdoor-junction', **extra):
        item = dict(id=identifier,label=label,building=building,floorId=f'{building}:{key}' if building else None,
                    x=point[0],y=point[1],spaceType=role,
                    kind='destination' if role=='public-place' else 'entrance' if role=='entrance' else 'junction',
                    verification='unverified',**extra)
        data['nodes'].append(item)
        nodes[identifier] = item
        return item

    def add_edge(identifier, a, b, label, kind, distance, seconds, points=None, **extra):
        data['edges'].append(dict(id=identifier,a=a,b=b,label=label,connectionType=kind,baseTimeS=seconds,
            lengthM=distance,outdoorM=distance if kind=='outdoor' else 0,points=points,
            verification='unverified',accessibility='unverified',
            direction=extra.pop('direction','both'),**extra))

    def point(identifier):
        node = nodes[identifier]
        return [node['x'],node['y']]

    def estimate(identifier, a, b, label, kind='outdoor', source_url=None):
        coords = [point(a),point(b)]
        meters = max(1,geometric_length(coords))
        add_edge(identifier,a,b,label,kind,meters,round(meters/1.25,3),coords,
                 weightSource='estimate',geometryBasis='estimate',sourceUrl=source_url)

    def nearest(coords):
        return min(eligible_anchors,key=lambda n:(math.dist(coords,position(records[n])),n))

    eligible_anchors = sorted(key for key in component if not records[key][2].get('entrance') and len(adjacency[key])>=2)
    for identifier,way,area,label in [('c3',639735054,'ellicott','Crossroads Culinary Center'),
                                       ('campus-mail',640116033,'beane','Campus Mail Center')]:
        buildings[identifier] = dict(id=identifier,name=label,short=label,x=0,y=0,points='',campusId='ub-north',
            areaId=area,coverage='public-approach',verification='unverified',geometryStatus='schematic')
        data['floors'].append(dict(id=f'{identifier}:G',buildingId=identifier,key='G',level=0,
            label='Public approach',labelBasis='modeled',verification='unverified',geometryStatus='schematic'))
        add_node(f'{identifier}-arrival',label+' · Outdoor arrival',[0,0],identifier,'G','public-place')
    for b in buildings.values():
        identifier = b['id']
        old = [b['x'],b['y']]
        way = FOOTPRINTS.get(identifier)
        boundary = []
        if way:
            boundary = footprints[way][0][:-1]
            outline = [position(records[key]) for key in boundary]
            x,y = (round(sum(values)/len(values),5) for values in zip(*outline))
            b.update(x=x,y=y,points=' '.join(f'{a},{c}' for a,c in outline),
                     geometryStatus='osm-outline',osmWayId=way)
            placements[identifier] = (x-old[0],y-old[1])
        if not way:
            b['geometryStatus'] = 'schematic'
            placements[identifier] = (0,0)
        center = [b['x'],b['y']]
        door = PRIMARY_DOORS.get(identifier)
        candidate_doors = [n for n in boundary if n in component and n not in assigned and records[n][2].get('entrance')]
        if door is None and candidate_doors:
            door = min(candidate_doors,key=lambda n:(records[n][2]['entrance']!='main',math.dist(center,position(records[n])),n))
        if door in assigned:
            door = None
        if door:
            assigned[door] = identifier
        for n in EXTRA_DOORS.get(identifier,[]):
            assigned.setdefault(n,identifier)
        at = door if door in component else nearest(position(records[door]) if door else center)
        anchors[identifier] = (door,at)

    for node in nodes.values():
        dx,dy = placements[node['building']]
        node['x'],node['y'] = round(node['x']+dx,5),round(node['y']+dy,5)
    for edge in data['edges']:
        # Legacy polyline shapes used a different coordinate space.
        edge['points'] = None
    required = set(assigned)|{at for _,at in anchors.values()}
    segment_usage = Counter()
    for way,path,tags in split_paths(source['ways'],records,component,adjacency,usable,required):
        if path[0]==path[-1]:
            # Keep closed pedestrian loops but give them a distinct split node.
            if len(path)>3:
                middle = len(path)//2
                groups = [path[:middle+1],path[middle:]]
            else:
                continue
        else:
            groups = [path]
        for ids in groups:
            for key in (ids[0],ids[-1]):
                identifier = f'osm-n{key}'
                if identifier in nodes:
                    continue
                building = assigned.get(key)
                crossing = records[key][2].get('highway')=='crossing'
                role = 'entrance' if building else 'crossing' if crossing else 'outdoor-junction'
                door_label = DOOR_LABELS.get(key,'Mapped entrance')
                label = f'{buildings[building]["short"]} · {door_label}' if building else 'Mapped crossing' if crossing else 'Mapped walkway junction'
                add_node(identifier,label,position(records[key]),building,'G',role,
                         latLon=records[key][:2],osmNodeId=key,geometryBasis='osm')
            if tags.get('oneway:foot')=='-1':
                ids = ids[::-1]
            points = [position(records[key]) for key in ids]
            coords = [records[key][:2] for key in ids]
            meters = geometric_length(points)
            segment_usage[way] += 1
            crossing = tags.get('footway')=='crossing'
            add_edge(f'osm-w{way}-{segment_usage[way]}',f'osm-n{ids[0]}',f'osm-n{ids[-1]}',
                     tags.get('name') or ('Mapped crossing' if crossing else 'Mapped pedestrian path'),
                     'outdoor',meters,max(.001,round(meters/1.25,3)),points,
                     osmWayId=way,osmNodeIds=ids,latLon=coords,geometryBasis='osm',
                     weightSource='mapped-length-estimated-time',pathType='crossing' if crossing else tags['highway'],
                     direction='forward' if tags.get('oneway:foot') in ('yes','1','true','-1') else 'both',
                     sourceUrl=f'https://www.openstreetmap.org/way/{way}',osmTags=tags)
    for b in buildings.values():
        identifier = b['id']
        door,at = anchors[identifier]
        node_id = f'osm-n{door}' if door else f'{identifier}-outdoor-access'
        walk_id = f'osm-n{at}'
        options = [n for n in indoor.values() if n['building']==identifier and
                   n['floorId']==f'{identifier}:G' and n['kind']=='destination']
        options += [n for n in data['nodes'] if n['building']==identifier and
                    n['floorId']==f'{identifier}:G' and n['kind']=='destination' and n['id'] not in indoor]
        lobby = options[0]['id']
        if b['coverage']=='public-approach' and not door:
            # Keep arrival markers on the walkable side for unmatched facilities.
            nodes[lobby]['x'],nodes[lobby]['y'] = point(walk_id)
        source_url = UB_ACCESS if identifier in UB_ENTRANCE_CONTEXT else None
        if node_id not in nodes:
            coords = position(records[door]) if door else point(lobby)
            add_node(node_id,f'{b["short"]} · '+('Mapped door' if door else 'Estimated approach'),
                     coords,identifier,'G','entrance' if door else 'approach-point',
                     geometryBasis='osm' if door else 'estimate',**({'osmNodeId':door,'latLon':records[door][:2]} if door else {}))
        if walk_id!=node_id:
            estimate(f'approach-{identifier}',walk_id,node_id,'Estimated entrance connection',source_url=source_url)
        for extra in [node_id]+[f'osm-n{n}' for n in EXTRA_DOORS.get(identifier,[])]:
            kind = 'outdoor' if b['coverage']=='public-approach' else 'corridor'
            estimate(f'entry-{identifier}-{extra}',extra,lobby,'Estimated connection to arrival or lobby',kind,source_url)
        b['walkingAccessNode'] = node_id
        if source_url:
            b['entranceReferenceUrl'] = source_url
    data['buildings'] = list(buildings.values())
    expand_floors(data,buildings,footprints,add_node,add_edge)
    for index,(building,level,identifier,label,source_url) in enumerate(PUBLIC_PLACES):
        hall = f'{building}-{level}-hall'
        x,y = point(hall)
        add_node(identifier,f'{buildings[building]["short"]} · {label}',[x+(-1)**index*18,y+26],
                 building,level,'public-place',sourceUrl=source_url,geometryBasis='estimate')
        estimate(f'{identifier}-access',hall,identifier,'Estimated indoor branch','corridor',source_url)
    add_edge('baldy-lockwood-level1-reference','baldy-1-lift','lockwood-1-hall',
             'Baldy to Lockwood Level 1 (UB reference, estimated)','indoor-connector',25,20,
             geometryBasis='estimate',weightSource='estimate',sourceUrl=UB_ACCESS)
    data['provenance'].update(note='OSM-linked outdoor paths use mapped polylines. Indoor topology, travel times and approach gaps remain estimates.',
        outdoorSource=source['source'],outdoorAttribution=source['attribution'],outdoorLicense=source['license'],
        outdoorLicenseUrl=ATTRIBUTION,approachReference=UB_ACCESS,metersPerMapUnit=1/SCALE)
    return data


def expand_floors(data,buildings,footprints,add_node,add_edge):
    manifest = json.loads((ROOT/'editor/maps.json').read_text(encoding='utf-8'))
    for floor in data['floors']:
        floor['referenceSheetIds'] = [sheet['id'] for sheet in manifest['maps']
            if floor['buildingId'] in sheet['building_ids'] and floor['key'] in sheet['floor'].split(' / ')]
    for building in buildings.values():
        way = building.get('osmWayId')
        if not way:
            continue
        raw = footprints[way][1].get('building:levels','')
        if not raw.isdigit():
            continue
        count = int(raw)
        building['osmAboveGroundLevelCount'] = count
        if building['coverage']=='public-approach':
            continue
        identifier = building['id']
        existing = {f['level'] for f in data['floors'] if f['buildingId']==identifier}
        for level in range(max(existing)+1,min(count-1,12)+1):
            key,previous = str(level),str(level-1)
            data['floors'].append(dict(id=f'{identifier}:{key}',buildingId=identifier,key=key,level=level,
                label=f'Level {key}',labelBasis='modeled',inventoryBasis='osm-building-level-count',
                sourceUrl=f'https://www.openstreetmap.org/way/{way}',referenceSheetIds=[],
                geometryStatus='schematic',verification='unverified'))
            for suffix,label,dx,dy,role in [
                ('hall','Corridor junction',0,0,'corridor-junction'),
                ('stairs','Stair landing',-22,-15,'stairs-landing'),
                ('lift','Elevator landing',22,-15,'elevator-landing'),
                ('place','Modeled destination',0,26,'public-place'),
            ]:
                add_node(f'{identifier}-{key}-{suffix}',f'{building["short"]} · {label}',
                         [building['x']+dx,building['y']+dy],identifier,key,role)
                if suffix!='hall':
                    add_edge(f'{identifier}-{key}-{suffix}-access',f'{identifier}-{key}-hall',
                        f'{identifier}-{key}-{suffix}','Estimated corridor','corridor',18,14,
                        weightSource='estimate',geometryBasis='estimate')
                if suffix in ('stairs','lift'):
                    kind = 'stairs' if suffix=='stairs' else 'elevator'
                    add_edge(f'{identifier}-{previous}-{key}-{suffix}',f'{identifier}-{previous}-{suffix}',
                        f'{identifier}-{key}-{suffix}',f'Modeled {kind} between {previous} and {key}',
                        kind,4,28 if suffix=='stairs' else 42,weightSource='estimate',geometryBasis='estimate')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    data = build()
    contents = json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n'
    if parser.parse_args().check:
        if OUTPUT.read_text(encoding='utf-8')!=contents:
            raise SystemExit('Mapped dataset differs from its generator.')
    else:
        OUTPUT.write_text(contents,encoding='utf-8',newline='\n')
    print({key:len(data[key]) for key in ('areas','buildings','floors','nodes','edges')})


if __name__=='__main__':
    main()
