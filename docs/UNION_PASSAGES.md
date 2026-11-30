# Student Union passages

The v6 graph connects Knox Hall, Student Union and Lockwood Library using four floor-specific passage endpoints. It retains the v5 outdoor network and adds corridor nodes and public destinations for Knox Lecture Room 20, the Student Union Welcome Center, Social Hall and Room 306.

| Edge | Floors | Evidence |
| --- | --- | --- |
| Student Union–Lockwood bridge | Student Union Level 3 ↔ Lockwood Level 2 | The Student Union Level 3 plan labels the bridge by Room 306 and the elevator. The Lockwood Level 2 plan points toward Student Union, and UB documents the bridge entering the library. [UB event map](https://www.buffalo.edu/content/shared/www/vpsl/core-page-content/student-life-professional-development-day/bettering-us-2026/_jcr_content/par/colctrl_1209950270/col_break17495860429371/image_640284490_copy_1475192890.img.926.auto.png/1749586110112.png), [Lockwood plan](https://library.buffalo.edu/content/dam/library/pdf/libraries/floor-plans/lockwood-2flr.pdf), [UB bridge photo](https://www.buffalo.edu/ubnow/ub-seen/photos/2023/11/Eye-spy-UB-139-answer.html) |
| Knox Tunnel | Knox Ground ↔ Student Union Level 1 (inferred) | UB lists the tunnel between the buildings. The organizer diagram shows a ground-level corridor toward the Union from Knox's low-numbered lecture rooms. A historical walkthrough describes the Union end beside a dining counter on the ground level. The model assigns that public landing to Union Level 1. The separate directional arrow on the Knox first-floor diagram stays a landmark. [UB Student Life](https://www.buffalo.edu/studentlife/who-we-are/departments/student-unions/non-academic-event-reservations.html), [Knox diagram](https://scienceexplorationday.us/wp-content/uploads/2025/06/SED_Maps_8_5x11.pdf), [historical walkthrough](https://ubstudenttip.wordpress.com/2012/09/) |

Geometry, distances and times are modeled. The sources do not establish current opening hours or step-free availability. Passage floors and their evidence are stored on the edges and shown in both directions when routing.

## Closure experiment

Route from **Knox → Ground → Lecture Room 20** to **Lockwood → Level 2 → Lockwood Services Desk** with **Avoid stairs** and simulated **Snow**. The starting route visits Student Union Levels 1, 2 and 3 and uses both passages. In the browser, **Close building passages** submits both edge changes in one update.

| State | Minimum modeled cost | Outdoor distance |
| --- | ---: | ---: |
| Both passages open | 362.319 s-eq | 0 m |
| Knox Tunnel closed | 457.055 s-eq | 73.770 m |
| Lockwood bridge closed | 457.055 s-eq | 73.770 m |
| Both closed in one update | 457.055 s-eq | 73.770 m |
| Both reopened | 362.319 s-eq | 0 m |

All four algorithms agreed in every state. Each closure selected the same detour, which uses an inherited modeled O'Brian–Baldy link. The two-edge closure triggered fresh search for Dijkstra and A* at 369 and 324 expanded nodes, respectively. LPA* and Hybrid each repaired their prior search state and expanded 114 nodes. These counts are specific to the recorded update sequence.

The timing snapshot records 15 independent sessions after three warmups on one machine. Runtime is the backend's per-method measurement for the two-edge update and excludes HTTP, SQLite and graph-update time. The API runs the methods in its normal order, so timing is descriptive for this case. [Correctness baseline](../data/experiments/union-passage-closures.json) · [Timing samples](../data/experiments/union-passage-timing.json)

```bash
python scripts/build_union_passages.py --check
python -m backend.union_passage_case
python -m backend.union_passage_case --repeats 15 --timing-output data/testing/union-passage-timing.json
```
