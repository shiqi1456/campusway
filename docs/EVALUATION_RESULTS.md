# Synthetic evaluation baseline

The baseline compares four methods on 8×8 and 16×16 grids, with two seeds, two distributed change fractions, two repetitions and one warmup. All 64 method runs agreed with fresh Dijkstra. Each run checked the initial query and 12 update events.

For the 16×16 grid with a 5% distributed selection, the median of run-level median update times was 0.264 ms for Dijkstra, 0.376 ms for A*, 0.058 ms for LPA*, and 0.030 ms for Hybrid. Median peak traced Python allocations were 142, 144, 126, and 126 KiB respectively.

On the 8×8 grid with a 30% distributed selection, the corresponding times were 0.086, 0.072, 0.154, and 0.080 ms. The workload mixes single-edge events with distributed updates. These summaries pool those event types within each run. The JSON records actual changed-edge counts and per-event timings for deeper analysis.

Memory figures come from separate tracing runs and cover Python allocations only. Timing covers algorithm work and excludes HTTP, SQLite, and the correctness oracle. The small synthetic sample supports further experiments across update sizes and distributions. Raw results and source revision are in [JSON](../data/experiments/evaluation-baseline.json) and [CSV](../data/experiments/evaluation-baseline.csv).
