# Network Annotation Editor

Start CampusWay and open http://127.0.0.1:8765/editor/. Windows also provides Start Annotation Editor.cmd. The Python backend serves the editor.

Select a reference sheet, add nodes and connect them with polylines. Select objects to edit properties; drag nodes in Select/Move mode. Undo restores recent changes. Drafts save in browser localStorage. Export JSON backups to data/annotations/.

Normalized image positions do not establish real distances. Connection verification requires dated evidence. Weights require a separate source and evidence. Historical maps do not establish current availability. Import checks source hashes, dimensions, IDs and endpoint alignment. Annotation is currently limited to same-sheet connections.

Data rules: model.mjs. Interaction: app.js. Manifest: maps.json. Run node --test editor/model.test.mjs. See guide.html for instructions.
