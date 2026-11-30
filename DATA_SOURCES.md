# Data sources and scope

CampusWay uses two separate kinds of data:

- **Routing demonstration:** `data/datasets/capen-area-demo-v2.json` is the active synthetic, unverified graph: 13 buildings, 39 modeled levels, 179 nodes and 214 undirected edges. Its G / 1 / 2 level sets do not describe actual building floor counts. Coordinates, passage connections, stair/elevator placement, lengths and walking times are modeling assumptions. The original `capen-area-demo-v1.json` is retained for regression references.
- **Map references:** selected publicly accessible campus/library/event/wayfinding drawings provide visual context. Some are historical or partial. They are not a complete current architectural floor-plan set and have not been field-verified.

Source URLs, retrieval metadata and hashes are recorded in `data/raw/ub_north_capen/sources.json`. `editor/maps.json` and `data/derived/ub_north_capen/indoor_index.json` identify the selected sheets and source pages used in the app. Source attribution remains with the original publishers; inclusion here does not imply UB endorsement.

The building extension uses names appearing in UB's public campus maps and [building profiles](https://www.buffalo.edu/administrative-services/managing-facilities/planning-designing-and-construction/building-profiles.html). Adding a building to the demo does not establish any physical passage or floor plan. The six added buildings have no archived reference sheets in this collection. The reference viewer remains separate from the G / 1 / 2 simulation, with no assumed registration between their floor labels or coordinates.

The repository includes the selected floor-reference PDFs/previews and campus basemap image required by the interface. Large original downloads, archived webpages, redundant previews and the combined reference atlas remain in the local working folder and are excluded from Git. Source acquisition and preparation scripts are retained in `scripts/`; rebuilding the full collection requires their separate document-processing dependencies.

Useful starting points:

- [UB campus maps](https://www.buffalo.edu/administrative-services/managing-facilities/planning-designing-and-construction/campus-maps.html)
- [UB building floor-plan access information](https://www.buffalo.edu/administrative-services/managing-facilities/planning-designing-and-construction/psi/ub-building-floor-plans.html)
- [UB Libraries floor plans](https://library.buffalo.edu/use/floor-plans/)

The collection scripts use public resources and do not authenticate to the restricted UB floor-plan service.
