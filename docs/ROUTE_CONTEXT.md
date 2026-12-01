# Route environments and campus-core floor audit

Every v10 edge has an environment. The route directions and legend show the same category that the Python backend uses for its modeled distance breakdown.

| Category | Meaning |
| --- | --- |
| Indoors | Interior circulation, vertical transitions or an enclosed inter-building passage |
| Outdoors | Mapped outside walking geometry or an estimated outside link |
| Covered walkway | OSM pedestrian geometry tagged as a tunnel or building passage. Weather exposure is modeled as zero. |
| Doorway transition | A modeled link between the exterior approach, door and interior corridor. The exposure cost retains the edge's existing estimate. |

A mapped entrance can lie along an outdoor route. Its building and floor ownership identifies the door, and an outdoor-only traversal leaves it in the campus part of the itinerary. Preview opens the traveled level for an indoor segment and returns to campus view for an exterior or covered walkway. Each stair or elevator instruction includes its departure and arrival levels.

## Capen, Norton and O'Brian

The old Capen-east node was east of the modeled Norton-west node and both were outside their assigned footprints. Crossing their edge drew a westward segment that looked like backtracking. The corrected landings sit on the facing sides of their own buildings. Additional legacy corridor and destination positions in the affected area were adjusted. Coordinates remain schematic. UB documents the ground-level indoor circulation between Capen and Norton. [Campus Planning ground-floor directions](https://www.buffalo.edu/pss/news-home/gen_news.host.html/content/shared/university/news/ub-reporter-articles/stories/2020/01/owc-construction-update.detail.html)

The Norton–O'Brian crossing now uses Level 2 at both ends. UB's historical Norton source explicitly describes the bridge at that floor, and the Law School describes second-floor spine corridors at O'Brian. The Capen–Norton Level 2 link is based on UB's historical closure notice and One World Café wayfinding material. Its current availability is unverified. [Norton bridge](https://www.buffalo.edu/ubnow/research.host.html/content/shared/university/news/news-center-releases/1997/09/3957.detail.html) · [Law School facilities](https://www.law.buffalo.edu/about/consumer-information/facilities.html) · [Capen–Norton closure notice](https://www.buffalo.edu/ubnow/working/obituaries.host.html/content/shared/university/news/ub-reporter-articles/briefs/2020/01/cafe-construction-closures.detail.html) · [One World Café tour](https://www.buffalo.edu/ubnow/stories/2021/10/owc-360-views.html)

## Regression coverage

- Capen Level 2 → Norton Level 2 → O'Brian Level 2 stays on the same level. A ground-level destination adds the descent inside O'Brian. Reverse directions and Avoid stairs use the corresponding elevator transitions.
- Closing both upper passages removes them from all four methods' routes.
- A campus walk between mapped doors stays in the campus portion of the itinerary. A trip into Lockwood retains its real floor entry in the itinerary, and passing the Baldy door outside adds no Baldy indoor stop.
- A covered path remains walkable in simulated snow without an outdoor penalty. Every tested route has unique node IDs, and environment distances add up to total modeled distance.

```bash
python scripts/build_route_context.py --check
python -m unittest backend.tests.test_route_context
node --test app/levels.test.mjs
```
