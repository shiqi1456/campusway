# CampusWay research implementation

> Runtime migration: the live app now calls the Python/FastAPI backend. This JavaScript implementation is retained as a regression reference and is no longer imported by the navigation UI. Current instructions are in `backend/README.md` and `app/methodology.html`; commands below describe the earlier implementation.

CampusWay is an English navigation-shaped research prototype. Start it with `Start CampusWay.cmd` in the project root, then open `http://127.0.0.1:8765/app/`.

## Boundaries

- `campus-demo.mjs` is explicitly **synthetic and unverified**, despite using real UB building names and approximate basemap placement. It does not represent verified indoor connections or measured lengths/times.
- Public campus and floor-plan references remain in `data/raw/` and `data/derived/`. The English app exposes them through its floor-plan viewer. They are not automatically converted into routing data.
- `routing.mjs` contains actual heap-based Dijkstra, A*, persistent LPA*, and a hybrid policy. Four displayed choices are separate implementations, not UI labels for one solver.
- Safe reuse requires a finite old optimal route, no cost decreases, and no changed edge on that route. Update notification still maintains the LPA* queue before reuse.
- At least 3 changes and a changed-edge fraction of 0.25 trigger a full Dijkstra tree and g/rhs rebuild; otherwise LPA* repairs. This threshold is exploratory.
- Edge universe is fixed. Closures are infinity; reopening is a decrease. Costs below fixed baseline and topology additions require a rebuilt heuristic/state and are outside this version.
- All new endpoint pairs get new search states. No GPS navigation or Lean proof is claimed.

## Verification

```powershell
node --test research/routing.test.mjs research/trial.test.mjs
node research/run-benchmark.mjs --size 20 --updates 40 --seed 7
node research/replay-session.mjs "data/experiments/example-session.json"
```

Tests compare against Dijkstra and an independent Floyd–Warshall oracle, including 729 small-graph configurations and 30 × 80 randomized update batches. Unit tests also cover safe reuse followed by repair, reopening, unreachable goals, zero-cost cycles, directed and parallel edges, new endpoint queries and the heuristic bound.

CLI trials save their graph, seed, query, ordered updates and measurements to `data/experiments/`. The browser runs the same pure workload in a separate Web Worker. `replay-session.mjs` checks every saved route cost and the recorded node/edge path sequence against the exported cost snapshots.

Per-method timers include initial state setup or update notifications, decisions, searches, cache rebuilds and extraction. Shared graph updates and validation are reported separately; render time is excluded. Entry counts are not bytes or peak memory. Results from a small graph or one seed are diagnostics, not proof of a general speedup. Browser zero-duration readings are below timer resolution.

## Next research milestones

1. Create and verify a small floor-aware pilot graph; record source pages, entrance/floor alignment and weight assumptions.
2. Substitute that graph for the simulation without changing the algorithm interfaces.
3. Evaluate multiple recorded seeds and query pairs, separate held-out policy workloads, randomize execution order and add warmups.
4. Expand synthetic sizes and measure process memory in isolated runs.
5. Complete the safe-reuse mathematical argument and, separately, a Lean formalization if feasible.

LPA* reference: Koenig, Likhachev & Furcy, *Lifelong Planning A\**, [author-hosted paper](https://www.cs.cmu.edu/afs/cs/Web/People/maxim/files/aij04.pdf). The implementation notes at `app/methodology.html` explain the cost and heuristic rules.
