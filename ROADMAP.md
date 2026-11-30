# CampusWay: next milestones

## Current direction

The active model adds [public circulation through Ellicott](docs/ELLICOTT_EXPANSION.md), including Fargo's two Landing floors and the Academic Center's Registrar route. Next, check the local outdoor detour between Fargo and the Academic Center and locate a documented step-free approach to the Landing's upper level. Other evidence gaps include the Center for the Arts–Alumni tunnel, Knox Tunnel and the Commons bridge. The [arts-area expansion](docs/ARTS_EXPANSION.md) and [mapped network milestone](docs/MAPPED_WALKING_NETWORK.md) preserve the earlier experiments.

The North Campus v3 milestone uses public references and explicit estimates. The earlier field-first plan remains below for traceability. See [coverage](docs/NORTH_CAMPUS_MODEL.md) and [Capen closure results](docs/CAPEN_CLOSURE_CASE.md). Next, replace schematic outdoor distances with source-backed pedestrian geometry and expand the evaluation across campus areas, while retaining the same floor and node schema.

## 1. Build a verified indoor pilot

Start with two or three connected buildings and one or two relevant floors. Record entrances, corridor junctions and vertical transitions. For each connection, preserve its source/page, observation date, measured or estimated length, floor ownership, availability and verification status. Use the university's approved process for any restricted drawings. The acceptance criterion is a set of routes that can be checked against both evidence and an actual walkthrough.

Keep the synthetic v2 dataset available for demonstrations. A future verified mode should include only verified edges and clearly identify disconnected areas. Public reference drawings, modeled nodes and verified passage data should have separate status fields and workflows.

## 2. Turn route requirements into explicit constraints

Introduce user-selectable stairs/elevator preferences and time-dependent opening hours. An elevator outage should disable that connection rather than merely add arbitrary travel time. Validate requirements at the API boundary and retain them in exported sessions. An avoid-stairs option alone does not establish wheelchair accessibility; that needs verified door, ramp, lift and passage evidence.

## 3. Define the research evaluation

State a measurable question: under which update locality, graph size and change frequency does incremental repair reduce computation compared with fresh search? Use held-out scenarios, multiple seeds, repeated runs and warmups. Separate initial-search cost, update cost, maintenance cost and full request latency. Report correctness against fresh Dijkstra after each update, queue/operation counts, memory and timing distributions. Include localized closures, broad changes, reopening and cost decreases; a single campus demo cannot establish a general speedup.

## 4. Investigate hierarchical routing as a separate algorithm

The current campus → building → floor → node model is a data hierarchy. Search remains global. A future algorithm could use doors, stairs and elevators as gateways, calculate local floor paths, then compose them through a campus gateway graph. Preserve exact local gateway costs, invalidate affected summaries after changes and compare every result with global Dijkstra. This can become a separate research experiment rather than an assumed benefit of organizing data into levels.

## 5. Make releases reproducible

Add automated checks for Python on Windows, macOS and Linux, plus frontend view tests. Version dataset schemas and document compatible session migrations. Create a small release checklist covering clean-checkout startup, missing map references, offline behavior, vertical closures and export/replay. Run a native Mac test before marking macOS as verified.

Recommended immediate deliverable: one documented, field-verified multi-floor route, with a reproducible closure/elevator-outage scenario and an algorithm comparison report.

## Status snapshot — 2026-11-30

| Phase | Implemented | Evidence still pending |
| --- | --- | --- |
| 1. Verified pilot | English collection checklist, empty template, verified-only evidence gate (`ea54a1d`) | Physical observations, measurements and a second walkthrough |
| 2. Constraints | Stairs/elevator preferences, service intervals, outages, persistence and tests (`2fad6a6`) | Actual opening-hour and accessibility evidence |
| 3. Evaluation | Repeated multi-size/seed/fraction runner, separate memory replay, versioned JSON/CSV (`71b341c`, `7054478`) | Larger held-out workloads and independent replication |
| 4. Engineering | Cross-platform CI, schema compatibility rules, English guard and native launcher smoke test | CI results to be recorded; desktop Finder validation remains pending |

The plan above is retained as the original milestone intent. Later status snapshots and CHANGELOG.md document actual progress without rewriting prior updates. Current data remain synthetic until physical evidence passes review.

The [estimated pilot worksheet](data/pilot/talbert-capen-norton.estimated.json) is ready for field collection. Use the [Mac checklist](docs/MAC_VALIDATION.md) to record desktop acceptance and the [evaluation summary](docs/EVALUATION_RESULTS.md) to choose the next benchmark workload.
