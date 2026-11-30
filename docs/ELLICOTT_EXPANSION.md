# Ellicott public routes

The v9 graph includes The Landing in Fargo Quad, classrooms and services in the Academic Center, and the C3 dining entry. It models publicly described circulation and common destinations. Residence room access is outside this dataset's scope.

| Destination or link | Floor or route evidence |
| --- | --- |
| The Landing reception and Social Stairs | UB places reception on Level 1. The Social Stairs reach Level 2, where Campus Living lists the Ellicott Area Office. [UB opening report](https://www.buffalo.edu/ubnow/stories/2025/01/the-landing-opening.html) · [Campus Living Fargo guide](https://www.buffalo.edu/campusliving/for-current-students/residential-calendar/move-in/move-in-day-guide/digital-move-in-guide/fargo-move-in.html) |
| Katharine Cornell Theatre | Department directions start at The Landing and follow the corridor beside the recreation area toward the theatre. The graph places the theatre approach on the entry level. [Theatre directions](https://arts-sciences.buffalo.edu/theatre-dance/about/directions-to-venues.html) |
| Fargo–Academic Center passage | The Fargo guide describes walking from The Landing past reception and the Social Stairs toward the Academic Center. The public circulation link is modeled on Level 1 at both ends. The Academic Center landing is inferred. Its separate outdoor approach remains routable. [Fargo guide](https://www.buffalo.edu/campusliving/for-current-students/residential-calendar/move-in/move-in-day-guide/digital-move-in-guide/fargo-move-in.html) · [UB accessibility directions](https://www.buffalo.edu/access/physical/routes/north.html) |
| Blake Center and Registrar | UB identifies Blake Center on the first floor and the Registrar in room 220 on the second floor, reachable by stairs or elevator. [Campus Living](https://www.buffalo.edu/campusliving/for-current-students/academic-support/academic-success-centers-and-study-spaces.html) · [Registrar directions](https://www.buffalo.edu/registrar/faculty-staff-resources/contact-form.html) |
| C3 dining entrance | UB places C3 on Level 1. Campus Living directs visitors to its entrance from Moody Terrace. The graph's door position is approximate. [UB opening notice](https://www.buffalo.edu/news/releases/2012/10/13767.html) · [Red Jacket approach directions](https://www.buffalo.edu/campusliving/welcome-home-fall/digital-move-in-guide/red-jacket-move-in.html) |

## Routing checks

| Query | Result |
| --- | --- |
| The Landing reception → Registrar, Avoid stairs | 170.217 modeled seconds through the Level 1 passage and Academic Center elevator. Closing the passage forces an outdoor detour of 845.727 modeled seconds. Reopening restores the initial route. The outdoor detour reflects gaps in the modeled local network. |
| The Landing reception → Ellicott Area Office | 58.811 modeled seconds via the Social Stairs. Avoid stairs yields no route in the model because a public step-free path to that landing has yet to be documented. |
| Greiner entrance → Katharine Cornell Theatre, Avoid stairs | 215.906 modeled seconds using the existing outdoor network and the corridor beside the recreation area. |

All four algorithms agree in each state. Indoor position, distances and availability remain unverified. [Versioned experiment](../data/experiments/ellicott-public-routes.json)

```bash
python scripts/build_ellicott_expansion.py --check
python -m backend.ellicott_case
```
