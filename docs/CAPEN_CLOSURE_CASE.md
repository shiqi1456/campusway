# Capen route and closure case

The modeled route starts in Talbert and ends at the Career Design Center, Suite 259, in Capen. [UB Career Design Center directions](https://www.buffalo.edu/career/about/directions.html) place the destination on the second floor and describe ground-floor stairs and elevator alternatives. A [historical UB notice](https://ed.buffalo.edu/news-events/news.host.html/content/shared/university/news/ub-reporter-articles/stories/2020/01/owc-construction-update.detail.html) describes ground-floor travel between Talbert, Capen and Norton. These sources support the scenario at a coarse level. The indoor geometry, intermediate landings, door availability, weights and cost values remain modeled.

Run `python -m backend.capen_case --check` from the project root. It issues the same route and update requests as the app against a temporary database. Detailed results and costs for each method are in [capen-closure-v3.json](../data/experiments/capen-closure-v3.json).

| Event | Cost across four methods | Expanded nodes, Dijkstra / A* / LPA* / Hybrid |
| --- | --- | --- |
| Initial route by stairs | 170 s | 45 / 38 / 38 / 38 |
| Close stairs, use elevators | 198 s | 55 / 45 / 19 / 19 |
| Close both vertical options | Unreachable | 532 / 532 / 501 / 501 |
| Reopen stairs | 170 s | 45 / 38 / 7 / 7 |

The two reachable alternatives are each 154 modeled meters. The test checks minimum-cost agreement and expected changes in route type. Node expansions describe this single workload.
