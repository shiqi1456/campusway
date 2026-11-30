# Floor transfers and outdoor expansion

The v5 graph covers 59 buildings and arrivals, 159 levels or approaches, 1,948 nodes and 2,290 edges. It uses a passage node on each building floor and a separate edge between the nodes, so the search must reach the correct landing before it can change buildings. The app lists both floors in the itinerary and marks passage nodes with P in the floor view.

| Link | Modeled endpoints | Public evidence and estimates |
| --- | --- | --- |
| Baldy–Lockwood | Baldy Level 1 ↔ Lockwood Level 1 | UB directs visitors through the Baldy elevator to the first floor. Lockwood’s Level 1 plan labels the Baldy approach. Portal coordinates and distance are modeled. [UB accessibility directions](https://www.buffalo.edu/access/physical/routes/north.html), [Lockwood Level 1 plan](https://library.buffalo.edu/content/dam/library/pdf/libraries/floor-plans/lockwood-1flr.pdf) |
| Lockwood public arrival | Mapped outdoor approach ↔ Lockwood Level 2 public entrance | UB Libraries specifies the public entry floor. The path from the mapped west approach to the entry is estimated. [UB Libraries directions](https://cms.lib.buffalo.edu/about/contact/directions/lml.html), [Lockwood Level 2 plan](https://library.buffalo.edu/content/dam/library/pdf/libraries/floor-plans/lockwood-2flr.pdf) |
| Lockwood–Clemens | Lockwood Level 2 ↔ modeled Clemens Level 2 | UB’s historical article identifies the second-floor Quick Connect corridor. The Clemens landing floor is inferred from that description. Local geometry and present access remain unverified. [UB English newsletter, p. 14](https://www.buffalo.edu/content/dam/cas/english/Newsletters/20142015.pdf#page=14), [Lockwood Level 2 plan](https://library.buffalo.edu/content/dam/library/pdf/libraries/floor-plans/lockwood-2flr.pdf) |

Lockwood Level 1 now includes government documents and group study destinations. Level 2 includes a public entrance corridor and a connection to the services desk. The Lockwood plans also supply directional landmarks. The Student Union landmark has no inter-building edge until the floor at its other end can be identified.

The outdoor extension adds 153 segments, including 25 steps segments, over 1.70 km of mapped geometry. Service roads require an affirmative OSM foot-access tag. Shared OSM node IDs determine connections and where existing polylines are split. The model estimates walking speeds at 1.25 m/s on level paths and 0.65 m/s on steps. The Avoid stairs preference disables indoor and outdoor steps. Current street conditions and actual accessibility remain unverified. [OSM snapshot and license](../data/osm/README.md)

## Reproduce the cases

```bash
python scripts/build_floor_transfers.py --check
python -m backend.floor_transfer_cases
```

All four methods agreed on the minimum modeled costs in each case. Both indoor cases use Avoid stairs.

| Query | Initial result | Simulated change |
| --- | --- | --- |
| Baldy lobby → Lockwood Level 1 group study | 142.848 s via the Baldy elevator and Level 1 passage | Closing the passage routes via the public Level 2 entrance in 202.049 s. Closing that entrance and Quick Connect as well disconnects the destination. Reopening restores the original cost. |
| Lockwood public entrance → Clemens Level 2 corridor | 167.917 s via Quick Connect | Closing Quick Connect routes outdoors and via Clemens’ elevator in 320.588 s. |
| Mapped outdoor stairs near Student Union | 15.209 s via the stairs | Avoid stairs finds a 173.303 s alternative. The alternative uses modeled Student Union interior links. |

The [versioned report](../data/experiments/floor-transfer-closures.json) records the dataset hash, path edges, exact floor sequence, costs and step counts for Dijkstra, A*, LPA* and Hybrid. The paths are software acceptance cases using modeled costs.

In the app, choose **Baldy Hall → Ground → Modeled lobby** and **Lockwood Library → Level 1 → Group study area**. Select **Avoid stairs** and calculate the route. Select **Close building passage** to send the closure to the Python backend, then select **Reset conditions** to reopen it.
