# Diagnostic experiment artifacts

The generated grid JSON records its synthetic graph, seed, query, ordered updates, route costs, timing and operation counts. `ui-session-demo.json` is a browser-exported demonstration with four events: initialization, off-route delay, a route-edge closure, and a simulated snow penalty. The replay script verified all four saved events and paths.

These files contain synthetic conditions and networks, not observed campus travel data. One run does not establish an algorithmic speedup. Browser and Node timings use different environments and must not be pooled as equivalent measurements. Peak process memory, warmup/execution-order controls, held-out policy workloads, and full multi-seed reporting are not yet implemented.
