# Campus topology audit

The [per-record CSV](../data/audits/north-campus-topology-v11.csv) has one row for each of the 2,003 active nodes and 2,352 active edges, plus two deferred passages. It records floor ownership, edge endpoints, environment, review findings and available source links. The checker verifies ownership, reachability in both directions from Capen, self-loops, polyline endpoints, distinct parallel paths and schematic lines that cross their building outline. The 16 parallel-edge rows represent eight pairs of different mapped paths sharing endpoints.

Of the 196 schematic nodes moved into their owning outline, 17 destinations needed separation from a nearby corridor anchor and three other same-floor markers needed separation. The generator redrew 59 corridor polylines around outline recesses. These edits improve the schematic display. The outline check supplies no information about internal walls, actual corridor geometry or current access, and inherited modeled edge weights remain as recorded. The moved points use the existing OpenStreetMap outlines. [OpenStreetMap snapshot](../data/osm/README.md)

## Six legacy connections reviewed

| Legacy connection | Active model |
| --- | --- |
| Talbert–Capen | Ground ↔ Ground. UB documents the ground-level indoor link. [UB Campus Planning](https://www.buffalo.edu/pss/news-home/gen_news.host.html/content/shared/university/news/ub-reporter-articles/stories/2020/01/owc-construction-update.detail.html) |
| Norton–Knox | Ground ↔ Ground is inferred from the campus tunnel diagram and UB directions from the Capen ground-floor corridor toward Knox. [UB diagram](https://cse.buffalo.edu/~nasrinak/cse331/spr22/lectures/lect11.pdf#page=12) · [UB wayfinding](https://www.buffalo.edu/career/about/directions.html) |
| Natural Sciences–Talbert | Ground ↔ Ground is inferred from UB's lower-level route from Natural Sciences to Capen and the diagram showing Talbert between them. [UB Accessibility Resources](https://www.buffalo.edu/studentlife/who-we-are/departments/accessibility/about-us.html) · [UB diagram](https://cse.buffalo.edu/~nasrinak/cse331/spr22/lectures/lect11.pdf#page=12) |
| O'Brian–Baldy | O'Brian Level 2 ↔ modeled Baldy Level 2. The Law School describes the Baldy Walkway in its second-floor tour. The Baldy landing floor is inferred. [UB Law tour](https://www.law.buffalo.edu/content/dam/law/content/internal_resources/Self-Guided-Tour.pdf#page=1) |
| Norton–Bonner | Deferred from routing pending floor evidence. [UB diagram](https://cse.buffalo.edu/~nasrinak/cse331/spr22/lectures/lect11.pdf#page=12) |
| Furnas–Jarvis | Deferred from routing pending floor evidence. [UB diagram](https://cse.buffalo.edu/~nasrinak/cse331/spr22/lectures/lect11.pdf#page=12) |

## Map legend

Indoors use a solid blue line. Outdoors use a dashed green line. Covered paths use a purple dash-dot line. Doorway transitions use an orange dotted line. The typed step labels give the same categories and remain usable without distinguishing the colors.

```bash
python scripts/build_audited_campus.py --check
python scripts/audit_campus_topology.py --check
python -m unittest backend.tests.test_route_context
```
