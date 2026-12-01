# Bridge and tunnel visualization audit

The v11 model contains 17 building passages. Navigate uses one campus map. It draws the selected outdoor legs and building passages, and shows the start and destination. Notes by each building list required stair, elevator and passage actions. **Route overview** gives the ordered instructions, including entry and exit floors. Ordinary indoor steps, stairs, lifts and estimated doorway approaches are described in text.

## Geometry review

- The regression checks both orientations of all 2,352 edges, including endpoint alignment and finite coordinates. It checks each visible edge for duplicate vertices and abrupt internal reversals. Adjacent mapped edges are joined at a shared point, and an indoor gap breaks the line instead of introducing a straight connector.
- Baldy's mapped sidewalk approaches the east end of the south footprint. The schematic line from that entrance to the modeled lobby nearly doubles back along the sidewalk in plan view. The map ends the outdoor stroke at the door and the instructions carry on inside. [UB accessibility directions](https://www.buffalo.edu/access/physical/routes/north.html)
- At Ellicott, the mapped steps link and an adjacent walkway overlap in plan view at OSM node `1822840714`. The steps retain their own instruction and geometry. The vertical relationship is unverified. [Walkway](https://www.openstreetmap.org/way/1523800622) · [Steps](https://www.openstreetmap.org/way/171215741)
- Some estimated outdoor arrival links share identical coordinates. They are listed in route costs and produce no zero-length map stroke.

## Model reviewed

The table records the floor labels used by the route engine and the scope of their evidence. Coordinates, distances and times are modeled. Every row passed the bidirectional route, closure, reopening and floor-visibility tests.

| Passage | Modeled landing pair | Evidence and remaining uncertainty |
| --- | --- | --- |
| Natural Sciences–Talbert | Ground ↔ Ground | The lower-level route is documented. The exact landings are inferred. [Campus topology audit](TOPOLOGY_AUDIT.md) |
| Talbert–Capen | Ground ↔ Ground | UB wayfinding identifies the ground link. [Campus topology audit](TOPOLOGY_AUDIT.md) |
| Capen–Norton ground passage | Ground ↔ Ground | UB wayfinding identifies the ground link. [Route context evidence](ROUTE_CONTEXT.md) |
| Capen–Norton upper passage | Level 2 ↔ Level 2 | Historical evidence. Current access is unverified. [Route context evidence](ROUTE_CONTEXT.md) |
| Norton–O'Brian | Level 2 ↔ Level 2 | UB sources identify the bridge and the law library approach. [Route context evidence](ROUTE_CONTEXT.md) |
| Norton–Knox | Ground ↔ Ground | Lower-floor landings are inferred. [Campus topology audit](TOPOLOGY_AUDIT.md) |
| Knox Tunnel | Knox Ground ↔ Student Union Level 1 | Tunnel documented. Union landing number and step-free access are unverified. [Union passage evidence](UNION_PASSAGES.md) |
| Student Union–Lockwood | Union Level 3 ↔ Lockwood Level 2 | Public floor references support both labels. [Union passage evidence](UNION_PASSAGES.md) |
| Student Union–UB Commons | Level 2 ↔ Level 2 | Union landing documented. Commons landing inferred. UB reported a closure in 2024, and current access is unverified. [Commons, Bell and Furnas evidence](SPINE_EXPANSION.md) |
| Student Union–Bell | Level 2 ↔ Level 2 | Walkway documented. Floors are inferred. [Commons, Bell and Furnas evidence](SPINE_EXPANSION.md) |
| Bell–Furnas | Bell Level 3 ↔ Furnas Level 2 | Landing estimate comes from a historical walkthrough. [Commons, Bell and Furnas evidence](SPINE_EXPANSION.md) |
| O'Brian–Baldy | Level 2 ↔ Level 2 | Law tour supports O'Brian Level 2. The Baldy landing is inferred. [Campus topology audit](TOPOLOGY_AUDIT.md) |
| Baldy–Lockwood | Level 1 ↔ Level 1 | Modeled from official barrier-free directions. [UB accessibility directions](https://www.buffalo.edu/access/physical/routes/north.html) |
| Lockwood–Clemens | Level 2 ↔ Level 2 | Historical evidence with estimated landing positions. [UB newsletter](https://www.buffalo.edu/content/dam/cas/english/Newsletters/20142015.pdf#page=14) |
| Clemens–Baird | Level 2 ↔ Level 2 | Public Baird plan supports the connection. Landing floors are inferred. [Baird reference plan](https://calendarmedia.blob.core.windows.net/assets/9d18b844-dbc1-4961-a189-8274593df2d2.pdf#page=1) |
| Baird–Slee | Level 2 ↔ Level 2 | Public Baird map and UB Music directions support the second-floor bridge. [UB Music](https://arts-sciences.buffalo.edu/music/ensembles/symphony-orchestra/auditions.html) |
| Fargo–Academic Center | Level 1 ↔ Level 1 | Based on public move-in and circulation information. The Academic Center landing is inferred. [Ellicott expansion](ELLICOTT_EXPANSION.md) |

Norton–Bonner and Furnas–Jarvis remain deferred pending evidence for both floors. The Center for the Arts identifies its basement end of the Alumni Arena tunnel. The Alumni Arena landing and public access remain unverified. [Campus topology audit](TOPOLOGY_AUDIT.md) · [UB Center for the Arts](https://arts-sciences.buffalo.edu/art/research/studios/emerging-practices-and-graphic-design-labs/lab-assistants/lab-assistant-checklist.html)

## Reproduce the checks

```sh
node --test app/levels.test.mjs
python -m unittest backend.tests.test_route_context
```

The backend check runs each passage from landing to landing in both directions. It closes and reopens the passage individually, verifies that a detour omits the closed edge or reports unreachable, and checks minimum-cost agreement across the four methods.
