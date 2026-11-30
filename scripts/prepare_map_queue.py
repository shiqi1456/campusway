"""Select only map assets actually linked by the archived source pages."""
import json
from pathlib import Path
import re
from urllib.parse import urlparse, unquote

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data' / 'raw' / 'ub_north_capen'
candidates = json.loads((DATA / 'asset_candidates.json').read_text(encoding='utf-8'))
queue = []
seen = set()


def add(url, path, kind, buildings, notes='', source_page=None, **extra):
    if url in seen:
        return
    seen.add(url)
    queue.append({'url': url, 'path': path, 'metadata': {
        'kind': kind, 'buildings': buildings, 'source_page': source_page,
        'notes': notes, 'field_verified': False, **extra}})


for c in candidates:
    url, page = c['url'], c['page_name']
    if page == 'campus_maps':
        name = 'north_campus_basemap.pdf' if 'Project Map' in url else 'north_campus_transportation_map.pdf'
        add(url, 'campus/' + name, 'campus_map', ['all_seven'],
            'Official linked campus map; not an indoor floor plan or an elevation/contour survey.', c['source_page'])
    elif page in ('silverman_floor_plan_index', 'lockwood_floor_plan_index', 'special_collections_floor_plan_index', 'law_floor_plan_index'):
        filename = unquote(urlparse(url).path.rsplit('/', 1)[-1])
        building = 'capen' if filename.startswith(('silverman', 'specialcollections')) else 'obrian' if filename.startswith('law-') else 'lockwood'
        add(url, 'buildings/' + building + '/' + filename, 'public_floor_plan', [building],
            'Public library visitor plan; coverage is the library area, not necessarily the entire building.', c['source_page'])
    elif page == 'north_accessible_routes' and c['tag'] == 'a' and '.img.original.' in url:
        building = re.search(r'/north/([^/]+)/', url).group(1)
        building = 'student_union' if building == 'su' else building
        add(url, f'buildings/{building}/accessible_entrance_map.png', 'exterior_entrance_map', [building],
            'Exterior accessible-parking approach map; not an indoor floor plan.', c['source_page'])
    elif page == 'student_union_event_floor_maps' and c['tag'] == 'img':
        alt = c.get('alt', '').lower()
        floor = next(str(i) for name, i in [('first', 1), ('second', 2), ('third', 3)] if name in alt)
        # Preserve exactly the rendition linked on the public event page.
        add(url, f'buildings/student_union/floor_{floor}_event_map.png', 'public_floor_map_image', ['student_union'],
            'Event wayfinding image from a 2026 page; image path timestamps are from 2025. Check the image itself for layout vintage.',
            c['source_page'], floor=floor)

add('https://www.buffalo.edu/content/dam/www/studentlife/units/uls/orientation-transition-parent-programs/documents/explore-map.pdf',
    'campus/explore_campus_map.pdf', 'campus_map', ['all_seven'],
    'Official student orientation map; supplementary exterior reference.')
add('https://calendarmedia.blob.core.windows.net/assets/8cf81900-25b7-4b54-904b-127c7a08496b.pdf',
    'historical/capen_talbert_norton_construction_wayfinding.pdf', 'historical_floor_wayfinding', ['capen', 'talbert', 'norton'],
    'Historical One World Cafe construction map hosted by an external calendar CDN. Not a current floor plan; construction closures must not be imported as current.',
    historical=True, current_geometry_verified=False)
add('https://scienceexplorationday.us/wp-content/uploads/2025/06/SED_Maps_8_5x11.pdf',
    'events/science_exploration_knox_nsc_maps.pdf', 'event_floor_diagrams', ['knox', 'nsc'],
    'Science Exploration Day organizer map. Knox ground/first-floor diagrams and an NSC teaching-area diagram; simplified, partial, and layout date unconfirmed.')
add('https://cse.buffalo.edu/~nasrinak/cse331/SP24/lectures/lect10.pdf',
    'references/cse331_2024_building_connection_diagram.pdf', 'teaching_reference', ['all_seven'],
    '2024 lecture slides include a simplified building-connection graph. Candidate topology only; no surveyed corridors or lengths.')

(DATA / 'download_queue.json').write_text(json.dumps(queue, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('Prepared', len(queue), 'public map/reference assets')
for q in queue:
    print(q['path'])
