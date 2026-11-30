# CampusWay

A campus navigation research prototype with a **Python/FastAPI backend** for dynamic shortest-path routing and incremental replanning. The English web interface lets you compare routes as closures, congestion and outdoor travel penalties change.

![CampusWay navigation interface](data/testing/campusway-navigation.jpg)

## What it does

- Computes Dijkstra, A*, Lifelong Planning A* (LPA*) and an exploratory hybrid in Python on each submitted navigation query or network update.
- Shows when the hybrid reuses a valid route, repairs its search state or recomputes from scratch.
- Stores sessions and events in SQLite, supports export/replay, and runs synthetic experiments in a separate Python process.
- Includes public map references for seven buildings near Capen Hall at the University at Buffalo.

**Research prototype:** the current 31-node, 37-edge routing graph is synthetic and unverified. Reference floor plans do not establish real traversable connections. This is not a campus navigation service; algorithmic speedup has not been established.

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
python -m backend.benchmark --size 20 --updates 40 --seed 7
python -m backend.replay data/experiments/python-backend-ui-session.json
```

Backend tests compare results with independent shortest-path checks and cover concurrent requests, persistence and process isolation. Launcher shell tests require Bash and skip when it is unavailable.

The next research milestone is a small field-verified network with documented entrances, floors, connections and measured edge weights.
