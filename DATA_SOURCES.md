# Data sources and scope

CampusWay uses two separate kinds of data:

- **Active routing graph:** North Campus v7 combines [OpenStreetMap pedestrian data](data/osm/README.md), published UB floor references and explicitly estimated links. See [Academic Spine expansion](docs/SPINE_EXPANSION.md), [Student Union passages](docs/UNION_PASSAGES.md) and [Floor transfers and outdoor expansion](docs/FLOOR_TRANSFERS.md) for source comparison and reproducibility.
- **Map references:** selected publicly accessible campus/library/event/wayfinding drawings provide visual context. Some are historical or partial. They are not a complete current architectural floor-plan set and have not been field-verified.

Source URLs, retrieval metadata and hashes are recorded in `data/raw/ub_north_capen/sources.json`. `editor/maps.json` and `data/derived/ub_north_capen/indoor_index.json` identify the selected sheets and source pages used in the app. Source attribution remains with the original publishers; inclusion here does not imply UB endorsement.

The v3 roster uses public campus maps, building profiles and housing directories. The archived viewer still covers the original seven buildings. Reference documents are separate from the routing model, with no assumed coordinate registration.

The repository includes the selected floor-reference PDFs/previews and campus basemap image required by the interface. Large original downloads, archived webpages, redundant previews and the combined reference atlas remain in the local working folder and are excluded from Git. Source acquisition and preparation scripts are retained in `scripts/`; rebuilding the full collection requires their separate document-processing dependencies.

Useful starting points:

- [UB campus maps](https://www.buffalo.edu/administrative-services/managing-facilities/planning-designing-and-construction/campus-maps.html)
- [UB building floor-plan access information](https://www.buffalo.edu/administrative-services/managing-facilities/planning-designing-and-construction/psi/ub-building-floor-plans.html)
- [UB Libraries floor plans](https://library.buffalo.edu/use/floor-plans/)

The collection scripts use public resources and do not authenticate to the restricted UB floor-plan service.
