# Dataset and session versioning

- Active dataset schema: 3. The hierarchy validator also reads preserved v2 data. Unknown schema versions are rejected before navigation. IDs and floor ownership are checked separately.
- Dataset identity is a SHA-256 of the versioned dataset file. A stored session with a different dataset hash returns HTTP 409. The browser starts a new session; saved data is not overwritten.
- Session state schema: 2. Missing versions are read as legacy schema 1, with standard preferences. Versions beyond 2 return HTTP 409 and preserve stored data.
- Session exports retain the v1 export envelope and ordered cost snapshots, with additive preference fields. Replay validates each saved path and cost independently of current UI state.
- Never silently map old node IDs to new positions or floors. A future migration must document the mapping, source/target hashes, evidence, script revision and validation results, while preserving an original export.

Changes must append a CHANGELOG.md entry, update the relevant plan status and include validation evidence. Every major milestone is committed and pushed independently. The original reference language remains visible only in historical Git revisions; current project-owned text is checked as English-only. Original third-party binary sheets and raw source documents are preserved without translation or alteration.
