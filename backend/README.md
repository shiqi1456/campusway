# CampusWay Python computation backend

The current navigation app calls this backend. All four algorithms execute in Python; the browser renders confirmed responses and has no search fallback. No package/archive has been produced.

## Run locally

Windows: double-click `Start CampusWay.cmd` in the project root. Stop with `Stop CampusWay.cmd`.

Mac: Python 3.11+ is required (3.12 is tested on Windows). From the project root:

```bash
/bin/bash "Start CampusWay.command"
```

Or double-click `Start CampusWay.command` in Finder. Stop with `Stop CampusWay.command` (or `/bin/bash "Stop CampusWay.command"`). Copied files may need `chmod +x "Start CampusWay.command" "Stop CampusWay.command"` once before Finder can launch them. See `START_HERE.txt` in the project root. The launcher detects compatible Python installations, creates `.venv-macos` and opens the app. Native Mac execution has not been tested. First setup needs internet to install `backend/requirements.lock`. Environments are platform-specific and must not be copied between operating systems.

App: `http://127.0.0.1:8765/app/`; interactive API documentation: `http://127.0.0.1:8765/docs`; health: `/health`.

For development, activate/use the environment Python and run:

```text
python -m uvicorn backend.main:create_app --factory --host 127.0.0.1 --port 8765
python -m unittest discover -s backend/tests -v
python -m backend.benchmark --size 20 --updates 40 --seed 7
python -m backend.replay data/experiments/python-backend-ui-session.json
```

Use one API worker for this local milestone. Synthetic experiments use their own bounded Python process pool. Algorithm requests run through FastAPI's synchronous request handlers; large-scale concurrent navigation is not yet evaluated.

## Architecture

- `main.py`: FastAPI input/output boundary and explicit static asset mounts.
- `models.py`: Pydantic request schemas and validation.
- `service.py`: session isolation, revision checks, idempotency, query orchestration and transaction boundaries.
- `routing.py`: pure Python Dijkstra, A*, LPA*, hybrid, validation and algorithm timing.
- `storage.py`: SQLite sessions, ordered events, command replay and experiment results.
- `trials.py` / `jobs.py`: deterministic synthetic workload and a separate-process job runner.
- `app/api.mjs`: browser HTTP transport only. `app/app.mjs` handles display and interaction.

The active dataset is `data/datasets/capen-area-demo-v2.json`: 13 buildings, 39 modeled levels, 179 nodes and 214 edges. `hierarchy.py` validates building/floor ownership and explicit stairs/elevator transitions; every level and connection remains synthetic and unverified. Public floor-plan references are separate. G/1/2 do not assert actual floor counts. Regenerate with `python scripts/build_hierarchical_dataset.py`; validate reproducibility with `--check`. The immutable v1 dataset remains as a regression reference.

## HTTP contract

| Endpoint | Purpose |
| --- | --- |
| `GET /api/graph` | Dataset, source hash and Python engine identity |
| `GET /api/hierarchy` | Campus, buildings, ordered levels and owned nodes |
| `POST /api/routes` | Create a session or calculate a new endpoint query |
| `POST /api/graph/updates` | Apply closures, delays, weather/penalty changes or reset |
| `GET /api/sessions/{id}` | Read confirmed state and the latest 100 history entries |
| `GET /api/sessions/{id}/export` | Export every event for independent replay |
| `POST /api/experiments` | Submit a bounded seeded Python trial |
| `GET /api/experiments/{id}` | Poll job status |
| `GET /api/experiments/{id}/result` | Download the durable result |

Create a query with JSON:

```json
{"requestId":"a unique UUID", "origin":"cp-lobby", "destination":"l-lobby"}
```

The response includes `sessionId`, `revision`, `graphVersion`, `record`, `conditions`, `history`, and `engine`. Subsequent commands include the returned `sessionId`, `expectedRevision`, and a new UUID `requestId`.

```json
{"requestId":"a new UUID", "sessionId":"the returned UUID", "expectedRevision":1,
 "edgeUpdates":[{"edgeId":"capen-exit", "closed":true}], "description":"Test closure"}
```

Invalid IDs/weights are rejected. Stale revisions return 409 without a mutation. Repeating the same request ID and body returns the saved result without calculating again; reusing that ID for another body returns 409. Each committed command advances the session revision; the graph version advances only when an effective edge cost changes. Conditions and endpoint changes are committed atomically with their calculation record.

## Persistence and computation provenance

`data/runtime/campusway.sqlite3` stores session conditions, graph versions, results, events, idempotency keys and trial outputs. `calculations.jsonl` records actual Python calculations, request IDs, process IDs, decisions and costs. `backend-server.log` contains service/access logs. Runtime files are excluded from static HTTP mounts and version control.

The browser stores only a session reference in localStorage. On page load it restores confirmed conditions/history and submits a new query, so the page initialization computes again. The server keeps incremental g/rhs states in memory. After a server restart, the first update rebuilds cold incremental caches, adds that initialization to their reported time/work, and sets `cacheRebuilt` plus `cacheInitializationMs`. Selecting new endpoints or Find route creates fresh query state.

Each result includes `requestId`, `computedAt`, `computedBy`, graph version, method results, and modeled route summaries. HTTP responses include `X-CampusWay-Engine`, instance ID, and `X-Server-Time-Ms`. Algorithm timing includes state initialization/maintenance, decisions, search and path extraction; HTTP, storage and rendering are outside algorithm timers. Research shows HTTP/server time separately.

The service deep-copies a session before applying a transactional command. That shared application snapshot/copy cost and SQLite work are included in server time, outside per-method kernel timers. Use the independent benchmark runner for kernel experiments; a future end-to-end evaluation must include this service overhead rather than treating the UI table as complete request latency.

If the loaded page loses the backend, it fades the last confirmed route and displays an unavailable message. It does not calculate locally. Reconnect reloads confirmed server state and issues a new query.

## Current scope

Routing preferences accept `avoidStairs`, `preferElevators`, and `atMinute` (0–1439). Preferences may be set in route or update requests. Avoid-stairs removes stairs; prefer-elevators adds a modeled 120 s-equivalent penalty per stair edge. `openingHours` on an edge update is a list of [start, end] minute intervals, with inclusive starts and exclusive ends; empty means unrestricted. Split overnight schedules. Explicit closure overrides schedules. These are simulation settings, not actual UB opening hours. Reset clears per-edge schedules/closures and retains preferences. Older session states default to standard preferences. Exports preserve ordered cost snapshots and preferences for replay.

Zero-baseline graphs explicitly use a fresh full-tree fallback inside the LPA* path to avoid stale zero-cost cycles; this action is reported as recompute and timed. The current campus and grid datasets have strictly positive baselines, so their LPA* runs remain incremental. Safe route reuse still follows the same mathematical condition.

The graph is fixed within a session and its connections/costs are unverified simulation assumptions. Route summaries include `floorChanges`, `stairsSegments`, `elevatorSegments` and a `levelItinerary`. Search still operates over the complete graph; building/floor hierarchy is not a hierarchical search optimization. The restart fraction applies to the full fixed edge set, so expanding the graph can change a weather update's hybrid decision. Dataset-hash mismatches return 409 and require a new session; saved data is preserved.

There is no GPS, field-verified indoor navigation, formal Lean proof, general speedup claim or production multi-user deployment. Correctness tests cover exhaustive small graphs, randomized updates, the prior JavaScript fixture, restart accounting, concurrency conflicts, persistence, process isolation, hierarchy ownership and vertical closures/reopening. Further scientific evaluation needs multiple seeds, warmups, held-out workloads and memory profiling.
