# Commons, Bell and Furnas passages

The v7 experiment connects the UB Commons upper atrium to Furnas Level 2 through Student Union and Bell. It removes the legacy ground-floor Bell shortcuts. The overall campus graph contains 59 buildings and arrivals, 160 level or approach records, 1,966 nodes and 2,311 edges.

| Passage | Modeled endpoints | Evidence |
| --- | --- | --- |
| UB Commons bridge | Student Union Level 2 ↔ UB Commons Level 2 | UB identifies the Union floor and records the bridge as elevated and enclosed. A UB Foundation presentation shows the Commons upper atrium. The Commons landing position is inferred. The university reported a temporary closure in 2024. Current access is unverified. [UB renovation notice](https://www.buffalo.edu/grad/news.host.html/content/shared/university/news/ub-reporter-articles/stories/2024/08/student-union-reno-fall-update.detail.html) · [University Archives](https://library.buffalo.edu/specialcollections/archives/ubhistory/campuses/detail.html?ID=77) · [UB Foundation presentation](https://www.buffalo.edu/content/dam/www/administrative-services/BusinessDay/ub-business-day-2025/presentations/UB%20Foundation%20Exploring%20Its%20Capabilities.pdf#page=11) |
| Student Union–Bell walkway | Student Union Level 2 ↔ Bell Level 2 | UB documents the interior walkway. The floor pair comes from a historical firsthand route description. [UB construction report](https://www.buffalo.edu/ubreporter/archive/vol38/vol38n30/articles/PlazaConstruction.html) · [Walkthrough](https://www.reddit.com/r/UBreddit/comments/z1cbv0/) |
| Bell–Furnas bridge | Bell Level 3 ↔ Furnas Level 2 | A historical firsthand route description identifies both landings. UB Engineering lists those floors. The stair and elevator links are modeled, and the bridge's present access is unverified. [Walkthrough](https://www.reddit.com/r/UBreddit/comments/z1cbv0/) · [UB Engineering floor references](https://engineering.buffalo.edu/home/internal/communications/creative-services.html) |

For Knox Tunnel, current UB accessibility guidance describes outdoor routes to each building's barrier-free entrance. It gives no tunnel-specific step-free route or Union-side floor number. The model keeps the Union Level 1 assignment as inferred. Avoid stairs filters stairs represented in the graph. [UB accessibility directions](https://www.buffalo.edu/access/physical/routes/north.html) · [Historical Knox walkthrough](https://ubstudenttip.wordpress.com/2012/09/21/academic-spine/)

## Closure and elevator experiment

Route from **UB Commons → Level 2 → Upper atrium** to **Furnas → Level 2 → Modeled study point** with simulated **Snow**. The modeled indoor route goes via **Student Union Level 2 → Bell Level 2 → Bell Level 3**, then returns to **Level 2** at Furnas. All four methods agreed at each stage.

| Simulated state | Minimum cost | Outdoor distance |
| --- | ---: | ---: |
| All passages open, avoid stairs | 303.521 s-eq | 0 m |
| Three passages closed in one update | 606.252 s-eq | 143.109 m |
| Three passages reopened | 303.521 s-eq | 0 m |
| Bell Level 2–3 elevator closed, avoid stairs | 606.252 s-eq | 143.109 m |
| Bell elevator closed, stairs allowed | 289.521 s-eq | 0 m |

```bash
python scripts/build_spine_expansion.py --check
python -m backend.spine_case
```

The [versioned baseline](../data/experiments/spine-expansion-closures.json) contains the complete paths, floor sequences and expansion counts. In the app, **Close building passages** sends one update for all three passages on the modeled indoor route. **Reset conditions** reopens the passages and clears the simulated weather.
