# North Campus mapped walking network

## Source comparison

| Source | Used for |
| --- | --- |
| [UB campus map](https://www.buffalo.edu/administrative-services/managing-facilities/planning-designing-and-construction/campus-maps.html) | Campus layout and building context |
| [UB North Campus accessibility directions](https://www.buffalo.edu/access/physical/routes/north.html) | Capen and Student Union entrance context, Lockwood via Baldy, and Greiner's Lee Road crossing from the Fargo lot |
| [UB walking estimates](https://www.buffalo.edu/parking/getting-around-UB/walk.html) | Travel-time context. UB's general estimates may use different endpoints or routes. |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | Way geometry, shared junctions, crossings, entrance nodes, building outlines and selected floor counts |

The mapped network contains 1,387 connected OSM route edges and 159 tagged crossing nodes. Ways split at shared routing nodes and semantic points. Bends remain in each edge's polyline, with source way IDs, node IDs and a link back to the source. Crossing lines that lack a shared node stay separate. Lengths are sums of consecutive segments in a campus-local metric projection. Times use a nominal 1.25 m/s walking speed.

An OSM door shares one node between outdoor and indoor links. Short gaps are marked as estimates, along with all indoor links. Buildings without a matched approach use an estimated connection to the pedestrian graph. Their positions may remain schematic. Entrance and crossing access may change. The mapped graph excludes outdoor steps, explicitly restricted ways, and disconnected components. This selection can produce a longer detour when a shorter path is absent from the connected data.

The map draws mapped outdoor route sections in teal, estimated outdoor links in amber, and modeled indoor sections in blue. Route steps link to source ways where available. The historical Capen crop opens separately because its coordinate system differs.

## Floors and public destinations

Coverage is 59 building or arrival destinations in 13 areas, with 159 level or approach records, 1,811 nodes and 2,121 edges. OSM level counts add 26 modeled floor records across eligible buildings. Published library floor labels and archived sheets retain separate provenance. Public destinations include the Silverman Welcome Desk and Grand Reading Room, Lockwood Services Desk and computing site, and the Law Library Services Desk. Their floor assignments use [UB Libraries](https://library.buffalo.edu/passport), [Study Spaces](https://library.buffalo.edu/use/studyspaces.html), and [UBIT](https://www.buffalo.edu/ubit/services/computing-sites/north-campus/lockwood-3.html). Their exact indoor positions and connectors remain estimates. Residential arrivals stay exterior.

## Walking acceptance cases

Run `python -m backend.walking_cases`. The command requests each route through the FastAPI application, closes a mapped segment and reopens it. Dijkstra, A*, LPA*, and Hybrid agree on model cost at every step. The [versioned report](../data/experiments/mapped-walk-closures.json) records each method's edges, distance, estimated time and expanded node count.

| Route | Open | After closure |
| --- | ---: | ---: |
| Capen mapped entrance → Student Union main entrance | 334.1 m | 356.3 m |
| Greiner → Ellicott Academic Center | 718.9 m | 736.7 m |
| Student Union south entrance → Lockwood | 105.2 m | 105.8 m |

The core cases use mapped edges throughout. The Greiner–Ellicott case uses mapped paths plus two estimated entrance gaps. These results check the encoded network and rerouting behavior. They rely on public records and estimates for geography and availability.
