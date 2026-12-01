# CampusWay

A campus navigation research prototype with a **Python/FastAPI backend** for dynamic shortest-path routing and incremental replanning. The English web interface lets you compare routes as closures, congestion and outdoor travel penalties change.

![CampusWay navigation interface](data/testing/campusway-navigation.jpg)

## What it does

- Computes Dijkstra, A*, Lifelong Planning A* (LPA*) and an exploratory hybrid in Python on each submitted navigation query or network update.
- Shows when the hybrid reuses a valid route, repairs its search state or recomputes from scratch.
- Stores sessions and events in SQLite, supports export/replay, and runs synthetic experiments in a separate Python process.
- Includes public map references for seven buildings near Capen Hall at the University at Buffalo.
- Covers 59 buildings and arrivals in 13 areas, with mapped pedestrian paths, crossing points, building floors and explicit stairs and elevator transitions.
- Switches between a campus overview and a single modeled level; browse the place tree or select an entrance, landing, corridor junction or study point.

**Research prototype:** the active v11 model contains 163 level or approach records, 2,003 nodes and 2,352 edges. A campus-wide audit checks coordinates, edge endpoints, floor ownership and reachability. Direction labels and line patterns distinguish indoor, outdoor, covered and doorway segments. See [Campus topology audit](docs/TOPOLOGY_AUDIT.md).

The campus map shows the selected route, its endpoints, and short notes by buildings where you change floors or use a passage. Read **Route overview** for the indoor instructions in walking order. See [the passage and geometry audit](docs/PASSAGE_VISUALIZATION.md) for the floor pairs, supporting evidence, and display checks.

Browse by area in the app. See [North Campus coverage](docs/NORTH_CAMPUS_MODEL.md) for source data and [Capen closure case](docs/CAPEN_CLOSURE_CASE.md) for a reproducible cross-building, cross-level example.

## Quick start

Clone or download the entire repository. Install **Python 3.11+**; Python 3.12 is recommended. First startup needs internet to install the pinned dependencies.

| Platform | Start | Stop |
| --- | --- | --- |
| Windows | Double-click `Start CampusWay.cmd` | `Stop CampusWay.cmd` |
| macOS | Double-click `Start CampusWay.command` | `Stop CampusWay.command` |

The launcher creates a local environment, starts the backend and opens the browser. Repeated launches reuse this project's running service. Closing the browser does not stop the backend.

If macOS removes executable permissions during a download, open Terminal in the project folder and run:

```bash
chmod +x "Start CampusWay.command" "Stop CampusWay.command"
```

Or start directly with `/bin/bash "Start CampusWay.command"`. Windows startup has been tested. macOS shell checks pass, but native Mac execution remains untested.

- App: http://127.0.0.1:8765/app/
- API docs: http://127.0.0.1:8765/docs
- Setup details: [START_HERE.txt](START_HERE.txt)
- Backend/API details: [backend/README.md](backend/README.md)

## How it works

```text
English browser UI -> HTTP API -> Python routing algorithms
                                  |-- SQLite sessions and events
                                  `-- Separate process for experiments
```

The browser sends requests and renders results. Routing runs in the backend; there is no browser search fallback. HTTP/server time and algorithm time are reported separately. The hybrid's reuse, repair and restart rule is exploratory; see [methodology](app/methodology.html).

`GET /api/hierarchy` exposes building/floor ownership and member nodes. Route results include a level itinerary and vertical-transition counts. Stairs and elevators are graph edges: closing stairs can force an elevator route, and closing all vertical connections can disconnect an upper level. Accessibility remains unverified. This release organizes data hierarchically; the algorithms still search the complete graph. A gateway-based hierarchical search is a future research extension.

## Project layout

| Directory | Purpose |
| --- | --- |
| `app/` | English navigation and research interface; JavaScript, HTML and CSS |
| `backend/` | Python routing, FastAPI, SQLite and experiments |
| `data/datasets/` | Synthetic campus demonstration graph |
| `data/derived/` | Selected map images/PDFs used by the interface |
| `data/raw/` | Source URLs and provenance metadata |
| `data/experiments/` | Saved synthetic session fixtures |
| `research/` | Earlier JavaScript implementation and regression references |
| `editor/` | Auxiliary graph annotation tool |
| `scripts/` | Startup, data preparation and utility scripts |

Python environments, local databases, logs and most generated outputs are excluded from Git. Large original map archives remain local; the selected assets needed to run the app are included. See [data sources](DATA_SOURCES.md).

## Verify and reproduce

Use the project environment's Python (`.venv/Scripts/python.exe` on Windows or `.venv-macos/bin/python` on macOS):

```bash
python -m unittest discover -s backend/tests -v
python -m unittest discover -s scripts/tests -v
node --test app/api.test.mjs app/levels.test.mjs
python scripts/build_hierarchical_dataset.py --check
python scripts/build_floor_transfers.py --check
python -m backend.floor_transfer_cases
python scripts/build_union_passages.py --check
python -m backend.union_passage_case
python scripts/build_spine_expansion.py --check
python -m backend.spine_case
python scripts/build_arts_expansion.py --check
python -m backend.arts_case
python scripts/build_ellicott_expansion.py --check
python -m backend.ellicott_case
python scripts/build_route_context.py --check
python -m unittest backend.tests.test_route_context
python scripts/build_audited_campus.py --check
python scripts/audit_campus_topology.py --check
python -m backend.benchmark --size 20 --updates 40 --seed 7
python -m backend.replay data/experiments/python-backend-ui-session.json
```

Backend tests compare results with independent shortest-path checks and cover concurrent requests, persistence and process isolation. Launcher shell tests require Bash and skip when it is unavailable.

The v2 dataset is generated reproducibly by `scripts/build_hierarchical_dataset.py`; v1 remains unchanged for regression/replay. Changing dataset versions starts a new browser session rather than reinterpreting old graph state. Older sessions remain in the local database.

See [ROADMAP.md](ROADMAP.md) for the current direction and historical milestones.

## Milestone history and validation

See [CHANGELOG.md](CHANGELOG.md) for append-only milestone notes and [the commit history](https://github.com/shiqi1456/campusway/commits/main/) for exact changes. Current project-owned text is English-only; historical revisions remain intact.

Route preferences support Avoid stairs, Prefer elevators, simulated time, service intervals and elevator outages. These are demo constraints, not actual UB operating hours or accessibility guarantees.

Run `python -m backend.evaluate` for the repeated synthetic evaluation. See [evaluation results](docs/EVALUATION_RESULTS.md) for the versioned baseline, methodology and limitations.

Field collection: [FIELD_PILOT.md](docs/FIELD_PILOT.md). Dataset/session policy: [DATA_VERSIONING.md](docs/DATA_VERSIONING.md). Native desktop Mac checklist: [MAC_VALIDATION.md](docs/MAC_VALIDATION.md). Automated cross-platform results: [GitHub Actions](https://github.com/shiqi1456/campusway/actions).
