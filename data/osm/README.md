# OpenStreetMap pedestrian snapshot

The compact JSON extracts and the derived v4 and v5 routing databases incorporate data © OpenStreetMap contributors under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). See [OpenStreetMap attribution](https://www.openstreetmap.org/copyright). This database license applies to the snapshots and derived routing databases. It does not change the licensing of the code or public reference documents.

The snapshot was retrieved on 2026-11-30 through the [OSM map API](https://api.openstreetmap.org/api/0.6/map?bbox=-78.798,42.997,-78.777,43.014). It retains selected way and node identifiers, geometry, and routing-related tags. Changeset user metadata and unrelated map features are omitted.

To reproduce the base extract, save the API XML and run `python scripts/extract_north_campus_osm.py path/to/map.xml`. The committed v5 extension records retain outdoor stairs and roads tagged for pedestrian access, omitting restricted and conditional links. Reproduce v4 with `python scripts/build_mapped_campus.py` and v5 with `python scripts/build_floor_transfers.py`. A future API download may contain newer edits.
