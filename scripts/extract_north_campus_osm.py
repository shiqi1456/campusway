"""Extract a compact pedestrian snapshot from the public OSM map API XML."""
import argparse
import json
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT/'data/osm/north-campus-pedestrian.json'
SOURCE = 'https://api.openstreetmap.org/api/0.6/map?bbox=-78.798,42.997,-78.777,43.014'
PATH_TAGS = ('highway', 'footway', 'crossing', 'surface', 'name', 'oneway:foot', 'wheelchair', 'bridge', 'tunnel')
NODE_TAGS = ('highway', 'crossing', 'entrance', 'barrier', 'wheelchair', 'access', 'foot')
BUILDING_TAGS = ('name', 'building', 'building:levels', 'building:min_level')
DENIED = {'no', 'private', 'customers', 'permit'}


def tag_dict(element):
    return {tag.get('k'): tag.get('v') for tag in element.findall('tag')}


def extract(input_path):
    root = ElementTree.parse(input_path).getroot()
    ways, buildings, needed = [], [], set()
    for element in root.findall('way'):
        tags = tag_dict(element)
        ids = [int(child.get('ref')) for child in element.findall('nd')]
        highway = tags.get('highway')
        if (highway in ('footway', 'path', 'pedestrian', 'cycleway') and tags.get('area')!='yes'
            and not DENIED.intersection((tags.get('access'),tags.get('foot')))
            and not any(tags.get(key) for key in ('indoor','level','construction','access:conditional','foot:conditional'))
            and (highway!='cycleway' or tags.get('foot') in ('yes','designated','permissive'))):
            target, keys = ways, PATH_TAGS
        elif tags.get('building') and tags.get('name') and ids[0]==ids[-1]:
            target, keys = buildings, BUILDING_TAGS
        else:
            continue
        target.append([int(element.get('id')), ids, {key:tags[key] for key in keys if key in tags}])
        needed.update(ids)
    nodes = {}
    for element in root.findall('node'):
        identifier = int(element.get('id'))
        if identifier in needed:
            tags = tag_dict(element)
            nodes[identifier] = [float(element.get('lat')), float(element.get('lon')),
                                 {key:tags[key] for key in NODE_TAGS if key in tags}]
    return {'source':SOURCE, 'attribution':'© OpenStreetMap contributors', 'license':'ODbL-1.0',
            'nodes':dict(sorted(nodes.items())), 'ways':sorted(ways), 'buildings':sorted(buildings)}


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    args = parser.parse_args()
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(json.dumps(extract(args.input),ensure_ascii=False,separators=(',',':'))+'\n',
                      encoding='utf-8',newline='\n')
