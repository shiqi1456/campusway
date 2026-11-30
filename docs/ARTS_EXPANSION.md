# Clemens, Baird and Slee passages

The v8 graph expands the campus route model to 162 levels or approaches, 1,980 nodes and 2,329 edges. It retains the Commons, Bell and Furnas routes and connects the arts buildings through Clemens.

| Feature | Model and evidence |
| --- | --- |
| Baird–Slee bridge | Baird Level 2 ↔ Slee Level 2. The Baird plan identifies the Slee bridge. Music Department rehearsal directions specify entry from Baird to Slee Level 2. The stage approach is associated with event access. [Baird Level 2 plan](https://calendarmedia.blob.core.windows.net/assets/9d18b844-dbc1-4961-a189-8274593df2d2.pdf#page=1) · [Music Department directions](https://arts-sciences.buffalo.edu/music/ensembles/symphony-orchestra/auditions.html) |
| Clemens–Baird passage | Clemens Level 2 ↔ Baird Level 2. The plan identifies the Clemens side of Baird Level 2. The Clemens landing is inferred from a historical walk description. [Baird Level 2 plan](https://calendarmedia.blob.core.windows.net/assets/9d18b844-dbc1-4961-a189-8274593df2d2.pdf#page=1) · [Historical directions](https://www.reddit.com/r/UBreddit/comments/lad90h/) |
| Arts destinations | Baird Recital Hall 250 approach, the Slee Level 2 stage approach, Center for the Arts second-floor gallery and the CFA basement WEPA kiosk. [UB Events Calendar](https://calendar.buffalo.edu/location/a0410a2a-03be-4f7e-9314-12ebadf03641/) · [UB arts venue guide](https://www.buffalo.edu/cai/create-art-in-buffalo/residency-planning/ub-creative-arts.host.html/content/shared/www/cai/ub-art/performance-venues.detail.html) · [UB Art Department kiosk directions](https://arts-sciences.buffalo.edu/art/research/studios/emerging-practices-and-graphic-design-labs/lab-assistants/lab-assistant-checklist.html) |

UB places the CFA side of the Alumni Arena tunnel by the basement kiosk and lists the connecting link on a door-access form. The model includes the kiosk as an indoor landmark. The passage needs evidence for the Alumni landing and ordinary public access before it can be included as a route. [UB Art Department kiosk directions](https://arts-sciences.buffalo.edu/art/research/studios/emerging-practices-and-graphic-design-labs/lab-assistants/lab-assistant-checklist.html) · [CFA access form](https://arts-sciences.buffalo.edu/content/dam/arts-sciences/art/documents-forms/CFA%20Door%20Access%20Application%2025Aug2023.pdf#page=1)

## Progressive closure experiment

The scenario runs from Clemens Level 2 to the Slee stage approach under simulated Snow with Avoid stairs. All four algorithms agreed on minimum cost at every stage.

| State | Modeled cost | Route |
| --- | ---: | --- |
| Both links open | 97.574 s-eq | Clemens Level 2 → Baird Level 2 → Slee Level 2 |
| Clemens–Baird closed | 619.785 s-eq | Outdoor approach to Baird, then the remaining bridge |
| Both closed | 686.612 s-eq | Outdoor approach to Slee |
| Both reopened | 97.574 s-eq | Original indoor route |

```bash
python scripts/build_arts_expansion.py --check
python -m backend.arts_case
```

The [stored experiment](../data/experiments/arts-passage-closures.json) includes each algorithm's path, floor sequence and number of expanded nodes. Cost and corridor geometry are modeled.
