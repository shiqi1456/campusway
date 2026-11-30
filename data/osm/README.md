# OpenStreetMap pedestrian snapshot

The compact JSON extract and the derived `../datasets/north-campus-mapped-v4.json` routing database incorporate data © OpenStreetMap contributors under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). See [OpenStreetMap attribution](https://www.openstreetmap.org/copyright). This database license applies to the snapshot and derived routing database. It does not change the licensing of the code or public reference documents.

The snapshot was retrieved on 2026-11-30 through the [OSM map API](https://api.openstreetmap.org/api/0.6/map?bbox=-78.798,42.997,-78.777,43.014). It retains selected way and node identifiers, geometry, and routing-related tags. Changeset user metadata and unrelated map features are omitted.

To reproduce the extract, save the API XML and run `python scripts/extract_north_campus_osm.py path/to/map.xml`. To reproduce the active graph from the committed snapshot, run `python scripts/build_mapped_campus.py`. A future API download may contain newer edits.
