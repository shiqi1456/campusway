# North Campus v3 coverage

The first campus-wide model groups 57 buildings, facilities and arrival destinations into 13 navigation areas. Coverage includes the Academic Spine, Natural Science, Engineering, Student Union and UB Commons, arts and athletics, Park and Management, Cooke and Hochstetter, campus services, Ellicott, Governors, Greiner and the North Campus apartment villages. The dataset counts 133 level or approach records, 549 nodes and 641 edges.

## Data model

Campus → area → building or destination → level → place. A place has one level owner, a role such as entrance, corridor junction, stair landing or elevator landing, and schematic coordinates. Outdoor junctions connect areas and have no floor owner. Stairs and elevators are explicit edges between landings. Many residences and facilities have a single outdoor arrival record. Their apartment units, rooms and private corridors are outside the model.

Published labels are tagged with `labelBasis: public-reference` and a source URL. Other levels are tagged `modeled`. The public-approach coverage flag denotes exterior arrival. Modeled interior coverage uses a small, reusable junction-and-landing layout. These level sets do not establish full building floor counts or public access.

- [UB Campus Maps](https://www.buffalo.edu/administrative-services/managing-facilities/planning-designing-and-construction/campus-maps.html) and [Building Profiles](https://www.buffalo.edu/administrative-services/managing-facilities/planning-designing-and-construction/building-profiles.html) provide building names and campus context.
- [Campus Living](https://www.buffalo.edu/campusliving/find-your-home/where-can-i-live.html) and [Ellicott Complex](https://www.buffalo.edu/campusliving/find-your-home/where-can-i-live/residence-halls/ellicott-complex.html) provide residential coverage. [Conference Housing](https://www.buffalo.edu/campusliving/find-your-home/conference-event-housing.html) lists the four Governors halls.
- [Silverman](https://library.buffalo.edu/use/floor-plans/silverman.html), [Lockwood](https://library.buffalo.edu/use/floor-plans/lockwood.html) and [Law Library](https://library.buffalo.edu/use/floor-plans/law.html) support selected library floor labels. Reference sheets remain available in the separate viewer.

All route availability, geometry and weights are unverified. New outdoor weights use schematic straight-line distance times a nominal 0.45 m per unit, then a nominal walking speed of 1.25 m/s. New indoor links use template lengths and vertical timing assumptions. The map is a schematic and does not align the wider campus to the Capen reference crop.

Regenerate with `python scripts/build_north_campus_dataset.py`. Check the committed file with `--check`. The v1 and v2 dataset files remain available for comparison. v3 starts a new live session because its dataset hash differs.
