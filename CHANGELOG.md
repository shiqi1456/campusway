# Change history

Entries are appended per milestone. Completed work, validation and external evidence pending are reported separately. Git commits preserve the exact implementation; history is not rewritten to hide earlier wording.

## Route-first navigation

- Removed the separate floor map, raw node markers and overlapping previous-route graphics from Navigate. Building notes show relevant stairs, elevator and passage instructions alongside the active route.
- Grouped walking instructions and successive elevator or stair segments. Kept interior movement in the ordered instructions and projected exterior paths and building passages onto the campus map.
- Checked all 2,352 edges for finite, correctly ordered geometry and checked visible bends for duplicate vertices and near reversals. Added a regression for the apparent reversal at the Baldy entrance.

## Bridge and tunnel visualization audit

- Put the floor itinerary above the campus map with named transitions and direct floor buttons. Replaced the floor selector with visible level buttons when exploring a building.
- Rendered building passages in the campus map and on both participating building levels. Added numbered landings, route arrows, opposite-landing buttons and simulated closure status.
- Removed overlapping permanent labels from secondary floor nodes. The route card now counts building passages and stair or elevator transfers separately.
- Tested all 17 passages in both directions, including independent closures and reopening across all four methods. Recorded modeled floor pairs and evidence gaps in the [passage visualization audit](docs/PASSAGE_VISUALIZATION.md).

## Campus-wide node and edge audit

- Activated v11 after checking all active nodes and edges. Repositioned 196 schematic indoor nodes, separated 20 close or overlapping markers and redrew 59 schematic corridor polylines.
- Replaced four legacy building connections with explicit floor-owned portals. Recorded two unresolved passage candidates separately.
- Added a per-record English CSV and deterministic CI checks. Updated the route strokes and legend so environment labels, colors and patterns agree.

## Route environments and campus-core floor audit

- Activated v10 with explicit indoor, outdoor, covered and doorway contexts in the graph, route directions and preview.
- Corrected schematic Capen and Norton anchors and replaced the Norton–O'Brian ground shortcut with the Level 2 bridge. Added the historically documented Capen–Norton Level 2 passage with an availability note.
- Tested both route directions, the same-floor law library approach, passage closures, mapped exterior doors and covered walking under a weather penalty. See [validation and source notes](docs/ROUTE_CONTEXT.md).

## Ellicott public circulation

- Activated v9 with Fargo reception, the Katharine Cornell Theatre, the Social Stairs and the Level 2 Area Office.
- Added the modeled Fargo–Academic Center passage, Blake Center, Registrar and C3 dining arrival with public source references.
- Replayed passage closure, a stairs-only modeled branch and the Greiner-to-theatre route across all four methods. See [the milestone report](docs/ELLICOTT_EXPANSION.md).

## Browser recovery after a dataset update

- Recover an incompatible or expired navigation session by loading the active graph and starting a new session.
- Keep confirmed endpoints still present on the active graph and distinguish saved-session conflicts from service failures.
- Verified recovery of an older tab and a fresh route calculation against the running Python server.

## Clemens, Baird and Slee passages

- Activated v8 with two modeled Level 2 transitions, new Slee and Center for the Arts floor records and four sourced arts waypoints.
- Added progressive closure and reopening tests. The four methods agree and preserve the remaining bridge when it still reduces routing cost.
- Documented the Center for the Arts–Alumni tunnel as an access and floor evidence gap. See [the milestone report](docs/ARTS_EXPANSION.md).

## Commons, Bell and Furnas passages

- Activated v7 with the Commons bridge, Student Union–Bell walkway and Bell–Furnas bridge. Added Bell Level 3 and corrected the Commons upper-level label.
- Replaced the two modeled ground-floor shortcuts through Bell and tested a three-passage closure, reopening and simulated elevator outage with all four methods.
- Added evidence notes for the Commons bridge and Knox Tunnel. Some landing floors are inferred and availability remains unverified. See [the milestone report](docs/SPINE_EXPANSION.md).

## Student Union passages and simultaneous closures

- Activated v6 with floor-specific portals for the Student Union–Lockwood bridge and Knox Tunnel. Added public landmarks in Knox Hall and Student Union and replaced the old Knox–Union shortcut.
- Added a single update that can close multiple passages from the current route. Reopening both restored the original modeled cost in the four-method API case.
- Recorded route costs, expanded nodes and repeated method timings. The Student Union tunnel landing floor remains inferred. See [the milestone report](docs/UNION_PASSAGES.md).

## Floor transfers and connected outdoor expansion

- Activated v5 with 1,948 nodes and 2,290 edges. Added 153 OSM walking segments and split existing ways at shared nodes.
- Added separate Baldy–Lockwood Level 1 and Lockwood–Clemens Level 2 passage endpoints, reworked the Lockwood public Level 2 arrival and removed two unsupported ground-floor shortcuts.
- Added four-method API replay for detours, disconnection, reopening and outdoor-stairs avoidance. Preserved the earlier datasets and scenario baselines.
- The Lockwood outdoor approach and Clemens-side landing placement remain modeled. See [the milestone report](docs/FLOOR_TRANSFERS.md).

## North Campus mapped walking network

- Added a reproducible OpenStreetMap snapshot and v4 routing data with mapped pedestrian paths, crossings and shared entrance nodes.
- Extended the model from 641 to 2,121 routing edges and from 133 to 159 level or approach records. Added public indoor destinations with source metadata.
- Three versioned closure cases confirm valid detours and minimum-cost agreement across all four methods.
- Outdoor connection gaps and indoor geometry remain estimates. The v0.1.0 release stays on its original commit.

## North Campus v3 expansion

- Expanded coverage to 13 areas, 57 building or arrival destinations, 133 level or approach records, 549 nodes and 641 edges.
- Added area browsing and source metadata for selected published floor labels. Residence and facility approaches use outdoor arrival points.
- Added an online-reference Talbert-to-Capen closure case with reproducible results for all four routing methods.
- Preserved v1/v2 snapshots and the earlier field worksheet. The current milestone uses public sources and estimates.

## 2026-11-30 — Estimated pilot candidate and acceptance handoff

- Added a Talbert–Capen–Norton candidate worksheet with explicit estimate provenance, ten pending segments and no observation dates.
- Added an English summary of the corrected evaluation baseline and a desktop Mac result template.
- Validation confirms that the evidence gate admits zero candidate edges. Field observations and Finder acceptance results remain pending.

## 2026-11-30 — Phase 4: engineering checks and versioning

- The first cross-platform lifecycle run exposed missing preference application on initial route queries. Fixed it and added first-query regression coverage; subsequent CI runs must pass before native automated validation is marked complete.
- A subsequent Linux lifecycle run exposed a POSIX TIME_WAIT false port-conflict on immediate restart. The startup probe now uses POSIX SO_REUSEADDR, matching the backend socket while preserving refusal to take over a live listener.

- Added GitHub Actions for Windows, Linux and native macOS: locked installation, English guard, dataset reproducibility, backend/frontend/launcher tests, replay, evaluation smoke check and service lifecycle/persistence.
- Defined dataset/session version compatibility and rejection of unknown schemas. Legacy sessions default to standard preferences.
- Added an explicit desktop Mac checklist. Automated runner validation and manual Finder validation are recorded separately; desktop observations remain pending.
- Evaluation follow-up: timed Dijkstra now stops at the goal, matching A*'s point-to-point query scope; the correctness oracle still builds a full tree outside timing. The earlier baseline remains available in commit `7054478`; a regenerated baseline records the corrected source revision.

## 2026-11-30 — Phase 3: research evaluation (`71b341c`, `7054478`)

- Added a multi-size, multi-seed, repeated evaluation runner with seeded method-order shuffling and warmups.
- Covered localized closures/congestion, reopening and distributed changes at configurable fractions.
- Recorded correctness against fresh Dijkstra, operation counts, separate kernel/graph-update times and separate-replay peak traced Python allocations.
- JSON/CSV reports preserve configuration, workload hashes, source revision and environment. Memory is not process RSS; timing excludes the oracle and HTTP/SQLite/UI.
- Baseline: 64 method runs across 8x8/16x16 grids, seeds 7/19, fractions 0.05/0.30 and two repetitions; every checked query agreed with fresh Dijkstra. JSON and CSV are versioned in data/experiments/evaluation-baseline.*.
- Results are a reproducible synthetic baseline, not a general speedup claim.

## 2026-11-30 — Phase 2: routing constraints (`2fad6a6`)

- Added avoid-stairs and prefer-elevator preferences, with simulated local time.
- Added per-edge opening intervals (start-inclusive, end-exclusive) and elevator outage scenarios. Empty intervals mean unrestricted availability; overnight schedules must be split.
- Preferences and schedules persist with sessions and are included in exports. Reset clears outages/schedules while retaining user preferences.
- A preference adds 120 seconds-equivalent per stair segment; this is an explicit demo policy, not measured travel time or accessibility certification.
- Validation covers boundaries, outages, unreachable levels, restart persistence and reopening; all four algorithms must agree.

## 2026-11-30 — Phase 1: English baseline and pilot preparation (`ea54a1d`)

- Converted the legacy annotation UI, validation messages, guide, reference labels and startup notes to English.
- Renamed legacy documents and launchers to English names. Historical originals remain in commit `d6d43c4`.
- Consolidated historical plan/map notes into English summaries with links to their original revision.
- Reference catalog/atlas utilities now assemble versioned selected assets with English descriptions; original raw-source extraction logic remains in initial history.
- Added a pilot evidence template, a strict verified-only import gate and a field collection checklist.
- Pending: physical route collection. No measured route or real-floor layout has been claimed.

## 2026-11-30 — Multi-level model (`ca1d7e6`)

- Added six buildings, 39 modeled levels, explicit stairs/elevator links and level itineraries.
- Added campus/floor views, a building/place tree and missing-reference states.
- Validation: 17 backend tests, two view tests, two launcher tests and four-event replay passed. Live browser results agreed across all four algorithms.
- Dataset remains synthetic and unverified; native Mac validation remains pending.

## Initial prototype (`d6d43c4`)

- Python/FastAPI routing, SQLite sessions, export/replay and isolated experiments.
- Windows/macOS startup entry points, seven-building synthetic graph and public reference assets.
