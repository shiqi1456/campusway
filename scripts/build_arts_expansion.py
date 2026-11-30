"""Extend the east campus route model with Baird, Slee and public arts destinations."""
import argparse
import json

from build_mapped_campus import ROOT
from build_spine_expansion import OUTPUT as BASE
from build_union_passages import model_helpers

OUTPUT = ROOT/'data/datasets/north-campus-arts-v8.json'
BAIRD_PLAN = 'https://calendarmedia.blob.core.windows.net/assets/9d18b844-dbc1-4961-a189-8274593df2d2.pdf#page=1'
SLEE_STAGE = 'https://arts-sciences.buffalo.edu/music/ensembles/symphony-orchestra/auditions.html'
CLEMENS_WALK = 'https://www.reddit.com/r/UBreddit/comments/lad90h/'
RECITAL = 'https://calendar.buffalo.edu/location/a0410a2a-03be-4f7e-9314-12ebadf03641/'
ART_GALLERY = ('https://www.buffalo.edu/cai/create-art-in-buffalo/residency-planning/ub-creative-arts.host.html/'
               'content/shared/www/cai/ub-art/performance-venues.detail.html')
CFA_TUNNEL = ('https://arts-sciences.buffalo.edu/art/research/studios/emerging-practices-and-graphic-design-labs/'
              'lab-assistants/lab-assistant-checklist.html')
CFA_ACCESS = 'https://arts-sciences.buffalo.edu/content/dam/arts-sciences/art/documents-forms/CFA%20Door%20Access%20Application%2025Aug2023.pdf#page=1'


def build():
    data = json.loads(BASE.read_text(encoding='utf-8'))
    _, place, link = model_helpers(data)
    for building, key, level, label, anchor, source in (
        ('slee', '2', 2, 'Level 2', 'slee-1', SLEE_STAGE),
        ('cfa', 'B', -1, 'Basement', 'cfa-G', CFA_TUNNEL),
    ):
        floor = f'{building}:{key}'
        prefix = f'{building}-{key}'
        data['floors'].append(dict(id=floor, buildingId=building, key=key, level=level, label=label,
            labelBasis='public-reference', sourceUrl=source, referenceSheetIds=[],
            geometryStatus='schematic', verification='unverified'))
        hall = f'{prefix}-hall'
        hall_anchor = 'cfa-G-place' if key=='B' else f'{anchor}-hall'
        place(hall, hall_anchor, (0, 0), f'{label} corridor', source, 'corridor-junction', floor=floor)
        for suffix, kind, role, seconds in (
            ('stairs', 'stairs', 'stairs-landing', 28), ('lift', 'elevator', 'elevator-landing', 42)
        ):
            landing, existing = f'{prefix}-{suffix}', f'{anchor}-{suffix}'
            place(landing, existing, (0, 0), f'{label} {kind} landing', source, role, floor=floor)
            link(f'{landing}-access', hall, landing, f'Corridor to {kind} landing', source)
            link(f'{anchor}-{key}-{suffix}', existing, landing, f'Modeled {kind} transition to {label}', source,
                 kind=kind, vertical_seconds=seconds)

    for passage, a, b, da, db, label, sources, inferred in (
        ('clemens-baird-l2', 'clemens-2-hall', 'baird-2-hall', (20, 43), (-33, -29),
         'Clemens–Baird passage', (BAIRD_PLAN, CLEMENS_WALK), True),
        ('baird-slee-l2', 'baird-2-hall', 'slee-2-hall', (9, -29), (-21, 24),
         'Baird–Slee bridge', (BAIRD_PLAN, SLEE_STAGE), False),
    ):
        pa, pb = f'{passage}-a', f'{passage}-b'
        place(pa, a, da, label, sources[0], 'transfer-portal')
        place(pb, b, db, label, sources[1], 'transfer-portal')
        link(f'{passage}-a-access', a, pa, 'Modeled corridor to passage', sources[0])
        link(f'{passage}-b-access', pb, b, 'Modeled corridor from passage', sources[1])
        link(passage, pa, pb, label, sources[0], references=sources, estimated_floor=inferred)

    for identifier, anchor, offset, label, source, role in (
        ('baird-250-recital-approach', 'baird-2-hall', (-27, 22), 'Recital Hall 250 approach', RECITAL, 'public-place'),
        ('slee-l2-stage-approach', 'baird-slee-l2-b', (19, 19), 'Slee stage approach (event access)', SLEE_STAGE, 'public-place'),
        ('cfa-l2-gallery', 'cfa-2-hall', (24, 18), 'Second-floor gallery', ART_GALLERY, 'public-place'),
        ('cfa-b-print-kiosk', 'cfa-B-hall', (34, 19), 'WEPA kiosk near Alumni tunnel', CFA_TUNNEL, 'public-place'),
    ):
        place(identifier, anchor, offset, label, source, role)
        link(f'{identifier}-access', anchor, identifier, 'Modeled interior approach', source)

    data.update(id='ub-north-arts-v8', schemaVersion=8, name='UB North Campus mapped pedestrian network with arts passages')
    data['provenance']['floorTransferReferences'] += [
        BAIRD_PLAN, SLEE_STAGE, CLEMENS_WALK, RECITAL, ART_GALLERY, CFA_TUNNEL, CFA_ACCESS,
    ]
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    data = build()
    contents = json.dumps(data, ensure_ascii=False, separators=(',', ':'))+'\n'
    if parser.parse_args().check:
        if OUTPUT.read_text(encoding='utf-8') != contents:
            raise SystemExit('Arts expansion dataset differs from its generator.')
    else:
        OUTPUT.write_text(contents, encoding='utf-8', newline='\n')
    print({key: len(data[key]) for key in ('areas', 'buildings', 'floors', 'nodes', 'edges')})


if __name__ == '__main__':
    main()
