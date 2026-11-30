"""Model the public circulation through The Landing and the Academic Center."""
import argparse
import json

from build_arts_expansion import OUTPUT as BASE
from build_mapped_campus import ROOT, UB_ACCESS
from build_union_passages import model_helpers

OUTPUT = ROOT/'data/datasets/north-campus-ellicott-v9.json'
LANDING = 'https://www.buffalo.edu/ubnow/stories/2025/01/the-landing-opening.html'
FARGO = ('https://www.buffalo.edu/campusliving/for-current-students/residential-calendar/'
         'move-in/move-in-day-guide/digital-move-in-guide/fargo-move-in.html')
THEATRE = 'https://arts-sciences.buffalo.edu/theatre-dance/about/directions-to-venues.html'
REGISTRAR = 'https://www.buffalo.edu/registrar/faculty-staff-resources/contact-form.html'
BLAKE = ('https://www.buffalo.edu/campusliving/for-current-students/academic-support/'
         'academic-success-centers-and-study-spaces.html')
C3 = 'https://www.buffalo.edu/news/releases/2012/10/13767.html'
C3_APPROACH = 'https://www.buffalo.edu/campusliving/welcome-home-fall/digital-move-in-guide/red-jacket-move-in.html'


def build():
    data = json.loads(BASE.read_text(encoding='utf-8'))
    nodes, place, link = model_helpers(data)
    floors = {f['id']: f for f in data['floors']}
    buildings = {b['id']: b for b in data['buildings']}
    for key, label, source in (
        ('fargo:G', 'Level 1', LANDING), ('academic-center:G', 'Level 1', BLAKE),
        ('academic-center:1', 'Level 2', REGISTRAR), ('c3:G', 'Level 1', C3),
    ):
        floors[key].update(label=label, key=label[-1], labelBasis='public-reference', sourceUrl=source)
    floors['academic-center:2'].update(label='Level 3 (modeled)', key='3')
    data['floors'].append(dict(id='fargo:2', buildingId='fargo', key='2', level=1, label='Level 2',
        labelBasis='public-reference', geometryStatus='schematic', sourceUrl=LANDING,
        referenceSheetIds=[], verification='unverified'))
    for identifier in ('fargo', 'c3'):
        buildings[identifier]['coverage'] = 'public-interior'

    # Keep existing IDs for links, routes and landmarks saved by older clients.
    nodes['fargo-lobby'].update(label='Fargo Quad · The Landing exterior arrival', sourceUrl=FARGO)
    nodes['c3-arrival'].update(label='Crossroads Culinary Center · Moody Terrace approach', sourceUrl=C3_APPROACH)
    nodes['academic-center-G-place'].update(label='Academic Center · Lower lobby', sourceUrl=UB_ACCESS)
    nodes['academic-center-1-place'].update(label='Academic Center · Upper lobby', sourceUrl=REGISTRAR)

    landmarks = (
        ('fargo-l1-reception', 'fargo-lobby', (24, -27), 'The Landing reception', LANDING, 'public-place', None),
        ('fargo-l1-corridor', 'fargo-l1-reception', (19, -40), 'Corridor beside the recreation area', THEATRE, 'corridor-junction', None),
        ('fargo-kct', 'fargo-l1-corridor', (39, -62), 'Katharine Cornell Theatre', THEATRE, 'public-place', None),
        ('fargo-l1-social-stairs', 'fargo-l1-reception', (-19, -29), 'Social stairs lower landing', LANDING, 'stairs-landing', None),
        ('fargo-l2-social-stairs', 'fargo-l1-social-stairs', (0, 0), 'Social stairs upper landing', LANDING, 'stairs-landing', 'fargo:2'),
        ('fargo-l2-area-office', 'fargo-l2-social-stairs', (-24, -25), 'Ellicott Area Office', FARGO, 'public-place', None),
        ('academic-blake-167', 'academic-center-G-hall', (-22, -18), 'Blake Center (167)', BLAKE, 'public-place', None),
        ('academic-registrar-220', 'academic-center-1-lift', (24, 16), 'Registrar (220)', REGISTRAR, 'public-place', None),
        ('c3-l1-dining', 'c3-arrival', (14, 20), 'C3 dining entrance', C3, 'public-place', None),
    )
    for identifier, anchor, offset, label, source, role, floor in landmarks:
        place(identifier, anchor, offset, label, source, role, floor=floor)
        if identifier != 'fargo-l2-social-stairs':
            link(f'{identifier}-access', anchor, identifier, 'Estimated approach' if anchor=='fargo-lobby' else
                 'Modeled corridor', source)
    link('fargo-social-stairs-l1-l2', 'fargo-l1-social-stairs', 'fargo-l2-social-stairs',
         'The Landing social stairs', LANDING, kind='stairs', vertical_seconds=28)

    place('fargo-academic-portal', 'fargo-kct', (-12, -20), 'Passage toward Academic Center',
          FARGO, 'transfer-portal')
    place('academic-fargo-portal', 'academic-center-G-hall', (-21, 36), 'Passage toward Fargo',
          THEATRE, 'transfer-portal')
    link('fargo-academic-approach', 'fargo-l1-corridor', 'fargo-academic-portal', 'Fargo corridor to passage', FARGO)
    link('academic-fargo-approach', 'academic-fargo-portal', 'academic-center-G-hall',
         'Passage to Academic Center lower lobby', THEATRE)
    link('fargo-academic-l1', 'fargo-academic-portal', 'academic-fargo-portal', 'Fargo–Academic Center passage',
         FARGO, references=(FARGO, THEATRE, BLAKE), estimated_floor=True)
    data['edges'][-1]['evidenceNote'] = 'Academic Center landing is modeled on the lower public floor.'

    data.update(id='ub-north-ellicott-v9', schemaVersion=9,
                name='UB North Campus mapped pedestrian and Ellicott public circulation network')
    data['provenance']['floorTransferReferences'] += [LANDING, FARGO, THEATRE, REGISTRAR, BLAKE, C3, C3_APPROACH]
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    data = build()
    contents = json.dumps(data, ensure_ascii=False, separators=(',', ':'))+'\n'
    if parser.parse_args().check:
        if OUTPUT.read_text(encoding='utf-8') != contents:
            raise SystemExit('Ellicott dataset differs from its generator.')
    else:
        OUTPUT.write_text(contents, encoding='utf-8', newline='\n')
    print({key: len(data[key]) for key in ('areas', 'buildings', 'floors', 'nodes', 'edges')})


if __name__ == '__main__':
    main()
