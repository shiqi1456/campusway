# Dataset and session versioning

- Dataset identity is a SHA-256 of the dataset file. The current dataset and older snapshots are versioned in `data/datasets`.
- A stored session with a different dataset hash returns HTTP 409. If the browser can reach the server, it reloads the active graph and starts a new navigation session. An open tab keeps its last confirmed endpoints if those nodes still exist. The browser leaves the previous session in SQLite.
- A revision conflict within the same dataset reloads the confirmed session. The browser does not replay an update against a different graph or revision.
- Session state schema: 2. Missing versions are read as legacy schema 1, with standard preferences. Versions beyond 2 return HTTP 409 and preserve stored data.
- Session exports retain the v1 export envelope and ordered cost snapshots, with additive preference fields. Replay validates each saved path and cost independently of current UI state.
- Never silently map old node IDs to new positions or floors. A future migration must document the mapping, source/target hashes, evidence, script revision and validation results, while preserving an original export.

Changes must append a CHANGELOG.md entry, update the relevant plan status and include validation evidence. Every major milestone is committed and pushed independently. The original reference language remains visible only in historical Git revisions; current project-owned text is checked as English-only. Original third-party binary sheets and raw source documents are preserved without translation or alteration.
