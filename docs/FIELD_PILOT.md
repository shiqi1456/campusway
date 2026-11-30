# Field pilot collection

Status: awaiting observations. Start with one safe, publicly accessible route across two or three buildings and at least one floor transition. The repository does not assert that any proposed passage exists.

Use [the Talbert–Capen–Norton candidate](../data/pilot/talbert-capen-norton.estimated.json) as a worksheet. Its ten segments total 263 estimated meters and 231 estimated seconds, copied from the v2 demonstration weights. Building selection is informed by the historical shared-building reference. The segment sequence, floor labels, and Norton stair landing are hypotheses to check in person. All segments are pending and the observation dates are empty.

1. Identify buildings, exact floor labels, entrance IDs and transition endpoints. Obtain any required source plans through the university's approved process.
2. Walk each passage and record observation date, source/page or observation reference, availability and connection evidence.
3. Measure length/time separately and record units, method and measurement evidence. Never infer measured distance from uncalibrated pixels.
4. Record stairs/elevator type and operating constraints. Do not infer accessibility from an elevator symbol.
5. Copy the candidate worksheet or use data/pilot/pilot.template.json. Replace estimated values with observations and retain pending status until the evidence is complete.
6. Run `python -m backend.pilot data/pilot/talbert-capen-norton.estimated.json` to see the candidate's pending status, then run the same command with your completed worksheet.

Acceptance: every route edge passes the verified-only gate, the endpoints/floors match observations, and a second walkthrough reproduces the route. Synthetic geometry must remain separate. Never overwrite the demonstration dataset with unreviewed observations.

Node fields: id, buildingId, floorId. Edge fields: id, a, b, status, observedOn (YYYY-MM-DD), evidence, lengthM, baseTimeS, outdoorM, weightSource, weightEvidence. Verified records require measured or calibrated weights. Optional notes may describe opening hours or outages.
