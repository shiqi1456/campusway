# Bridge and tunnel visualization audit

The v11 model contains 17 building passages. The campus map draws the full schematic connection for every passage on the route. Open **Bridges & tunnels** to inspect a specific passage or show all 17. Use either landing button to open its building level. On a building level, numbered markers match the passage list. The short segment next to each marker shows the direction of the connection, and **Across to** opens the other landing while preserving the route. Route arrows follow travel direction and unavailable passages show a red line and a text status.

The dashed building outline in a level view is the campus footprint. Indoor routes and landing positions are schematic. The route card reports building passages separately from stair and elevator transfers so that a bridge between differently numbered floors appears in the summary even without an elevator or stair segment.

**Route levels** above the campus map shows the route in walking order, with bridge, tunnel, stair and elevator transitions between floor labels. Select any floor in that sequence to inspect it, or choose a building to browse its levels in one row.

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

The backend check runs each passage from landing to landing in both directions. It closes and reopens the passage individually, verifies that a detour omits the closed edge or reports unreachable, and checks minimum-cost agreement across the four methods. The browser check showed all 17 passages, followed Student Union Level 3 to Lockwood Level 2, tested that bridge's closure, and followed Knox Tunnel from Student Union Level 1 to Knox Ground.
