"""Pure Python routing algorithms; no HTTP, browser, storage, or Node dependency.

The fixed edge universe supports nonnegative costs at or above each baseline.
Infinity represents closure. Float comparisons use a 1e-7 cost tolerance.
"""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass, field
from time import perf_counter
from typing import Callable

INF = math.inf
TOLERANCE = 1e-7


def equal_cost(a: float, b: float) -> bool:
    return a == b or (math.isfinite(a) and math.isfinite(b) and abs(a - b) <= TOLERANCE)


class Graph:
    def __init__(self, dataset: dict):
        self.nodes: dict[str, dict] = {}
        self.edges: dict[str, dict] = {}
        self.outgoing: dict[str, list[tuple[str, str]]] = {}
        self.incoming: dict[str, list[tuple[str, str]]] = {}
        self.costs: dict[str, float] = {}
        self.version = 0
        self.alpha = INF
        self.zero_baseline = False
        for node in dataset['nodes']:
            if node['id'] in self.nodes or not all(math.isfinite(node[k]) for k in ('x', 'y')):
                raise ValueError('Invalid or duplicate node.')
            self.nodes[node['id']] = node
            self.outgoing[node['id']] = []
            self.incoming[node['id']] = []
        for edge in dataset['edges']:
            edge_id, a, b, baseline = edge['id'], edge['a'], edge['b'], edge['baseTimeS']
            if edge_id in self.edges or a not in self.nodes or b not in self.nodes:
                raise ValueError('Invalid or duplicate edge.')
            if not math.isfinite(baseline) or baseline < 0:
                raise ValueError('Invalid baseline cost.')
            self.zero_baseline = self.zero_baseline or baseline == 0
            self.edges[edge_id] = edge
            self.costs[edge_id] = baseline
            self.outgoing[a].append((b, edge_id))
            self.incoming[b].append((a, edge_id))
            if edge.get('direction') != 'forward':
                self.outgoing[b].append((a, edge_id))
                self.incoming[a].append((b, edge_id))
            u, v = self.nodes[a], self.nodes[b]
            distance = math.hypot(u['x'] - v['x'], u['y'] - v['y'])
            if distance:
                self.alpha = min(self.alpha, baseline / distance)
        if not math.isfinite(self.alpha):
            self.alpha = 0.0

    def heuristic(self, goal: str) -> Callable[[str], float]:
        if goal not in self.nodes:
            raise ValueError('Unknown destination.')
        target = self.nodes[goal]
        return lambda node: self.alpha * math.hypot(
            self.nodes[node]['x'] - target['x'], self.nodes[node]['y'] - target['y'])

    def update(self, updates: list[dict]) -> list[dict]:
        changed, seen = [], set()
        for update in updates:
            edge_id, cost = update['id'], update['cost']
            if edge_id not in self.edges or edge_id in seen:
                raise ValueError('Unknown or duplicate edge in update.')
            edge = self.edges[edge_id]
            if cost != INF and (not math.isfinite(cost) or cost < edge['baseTimeS']):
                raise ValueError('Cost must stay at or above its fixed baseline.')
            seen.add(edge_id)
            if self.costs[edge_id] != cost:
                changed.append({'id': edge_id, 'oldCost': self.costs[edge_id], 'newCost': cost,
                                'a': edge['a'], 'b': edge['b'], 'direction': edge.get('direction', 'both')})
        for item in changed:
            self.costs[item['id']] = item['newCost']
        if changed:
            self.version += 1
        return changed


@dataclass
class SearchResult:
    cost: float
    nodes: list[str]
    edges: list[str]
    expanded: int = 0
    relaxations: int = 0
    peak_queue: int = 0
    state_entries: int = 0
    runtime_ms: float = 0.0
    action: str = 'fresh'
    reason: str = ''
    distances: dict[str, float] = field(default_factory=dict, repr=False)

    def payload(self) -> dict:
        return {'cost': self.cost if math.isfinite(self.cost) else None,
                'nodes': self.nodes, 'edges': self.edges, 'expanded': self.expanded,
                'relaxations': self.relaxations, 'peakQueue': self.peak_queue,
                'stateEntries': self.state_entries, 'runtimeMs': self.runtime_ms,
                'action': self.action, 'reason': self.reason}


def check_query(graph: Graph, start: str, goal: str) -> None:
    if start not in graph.nodes or goal not in graph.nodes:
        raise ValueError('Unknown start or destination.')


def fresh_search(graph: Graph, start: str, goal: str, *, astar=False, full=False) -> SearchResult:
    check_query(graph, start, goal)
    heuristic = graph.heuristic(goal) if astar else lambda _: 0
    distances, parents, closed = {start: 0.0}, {}, set()
    queue = [(heuristic(start), 0.0, start)]
    expanded, relaxations, peak = 0, 0, 1
    while queue:
        _, distance, node = heapq.heappop(queue)
        if node in closed or distance != distances.get(node):
            continue
        closed.add(node)
        expanded += 1
        if node == goal and not full:
            break
        for successor, edge_id in graph.outgoing[node]:
            cost = graph.costs[edge_id]
            if not math.isfinite(cost):
                continue
            relaxations += 1
            candidate = distance + cost
            if candidate < distances.get(successor, INF):
                distances[successor] = candidate
                parents[successor] = (node, edge_id)
                heapq.heappush(queue, (candidate + heuristic(successor), candidate, successor))
                peak = max(peak, len(queue))
    cost = distances.get(goal, INF)
    nodes, edges = [], []
    if math.isfinite(cost):
        node, seen = goal, {goal}
        nodes.append(node)
        while node != start:
            predecessor, edge_id = parents[node]
            if predecessor in seen:
                raise RuntimeError('Invalid shortest-path parent chain.')
            nodes.append(predecessor)
            edges.append(edge_id)
            seen.add(predecessor)
            node = predecessor
        nodes.reverse()
        edges.reverse()
    return SearchResult(cost, nodes, edges, expanded, relaxations, peak,
                        len(distances) + len(parents) + len(closed) + len(queue), distances=distances)


class KeyQueue:
    """Lexicographic heap with lazy invalidation and bounded stale-entry buildup."""
    def __init__(self):
        self.heap: list[tuple] = []
        self.active: dict[str, tuple] = {}
        self.sequence = 0

    def set(self, node, key):
        self.sequence += 1
        entry = (key[0], key[1], node, self.sequence)
        self.active[node] = entry
        heapq.heappush(self.heap, entry)
        if len(self.heap) > max(64, len(self.active) * 4):
            self.heap = list(self.active.values())
            heapq.heapify(self.heap)

    def delete(self, node):
        self.active.pop(node, None)

    def clean(self):
        while self.heap and self.active.get(self.heap[0][2]) != self.heap[0]:
            heapq.heappop(self.heap)

    def top(self):
        self.clean()
        return self.heap[0][:2] if self.heap else (INF, INF)

    def pop(self):
        self.clean()
        if not self.heap:
            raise RuntimeError('LPA* queue invariant violated.')
        entry = heapq.heappop(self.heap)
        self.active.pop(entry[2])
        return entry[2]


class LPAStar:
    def __init__(self, graph: Graph, start: str, goal: str):
        check_query(graph, start, goal)
        self.graph, self.start, self.goal = graph, start, goal
        self.heuristic = graph.heuristic(goal)
        self.g, self.rhs = {}, {start: 0.0}
        self.queue = KeyQueue()
        self.queue.set(start, self.key(start))
        self.state_version = graph.version

    def gv(self, node):
        return self.g.get(node, INF)

    def rv(self, node):
        return self.rhs.get(node, INF)

    def key(self, node):
        minimum = min(self.gv(node), self.rv(node))
        return minimum + self.heuristic(node), minimum

    def update_vertex(self, node):
        if node != self.start:
            self.rhs[node] = min((self.gv(pre) + self.graph.costs[edge_id]
                                  for pre, edge_id in self.graph.incoming[node]), default=INF)
        self.queue.delete(node)
        if not equal_cost(self.gv(node), self.rv(node)):
            self.queue.set(node, self.key(node))

    def notify(self, changes):
        affected = set()
        for change in changes:
            affected.add(change['b'])
            if change['direction'] != 'forward':
                affected.add(change['a'])
        for node in sorted(affected):
            self.update_vertex(node)
        self.state_version = self.graph.version

    def state_entries(self):
        return len(self.g) + len(self.rhs) + len(self.queue.active) + len(self.queue.heap)

    def compute(self) -> SearchResult:
        if self.state_version != self.graph.version:
            raise RuntimeError('LPA* state is stale; notify every graph update first.')
        # A disconnected zero-cost cycle can mutually support stale g/rhs values.
        # Explicitly fall back to a fresh tree for zero-baseline datasets.
        if self.graph.zero_baseline:
            result = fresh_search(self.graph, self.start, self.goal, full=True)
            self.rebuild(result)
            result.state_entries = self.state_entries()
            result.action = 'recompute'
            result.reason = 'Zero-baseline graph: fresh fallback avoids stale zero-cost cycles.'
            return result
        expanded, relaxations, peak = 0, 0, len(self.queue.active)
        while self.queue.top() < self.key(self.goal) or not equal_cost(self.rv(self.goal), self.gv(self.goal)):
            node = self.queue.pop()
            expanded += 1
            if self.gv(node) > self.rv(node):
                self.g[node] = self.rv(node)
            else:
                self.g[node] = INF
                self.update_vertex(node)
            for successor, _ in self.graph.outgoing[node]:
                self.update_vertex(successor)
                relaxations += 1
            peak = max(peak, len(self.queue.active))
        result = self.route()
        result.expanded, result.relaxations = expanded, relaxations
        result.peak_queue, result.state_entries = peak, self.state_entries()
        return result

    def route(self):
        cost = self.gv(self.goal)
        if not math.isfinite(cost):
            return SearchResult(INF, [], [])
        work, seen, next_hop = [self.goal], {self.goal}, {}
        index = 0
        while index < len(work) and self.start not in seen:
            current = work[index]
            index += 1
            for predecessor, edge_id in self.graph.incoming[current]:
                edge_cost = self.graph.costs[edge_id]
                if (predecessor not in seen and math.isfinite(edge_cost)
                        and math.isfinite(self.gv(predecessor))
                        and equal_cost(self.gv(predecessor) + edge_cost, self.gv(current))):
                    seen.add(predecessor)
                    next_hop[predecessor] = current, edge_id
                    work.append(predecessor)
        if self.start not in seen:
            raise RuntimeError('LPA* could not reconstruct a valid tight path.')
        current, nodes, edges = self.start, [self.start], []
        while current != self.goal:
            current, edge_id = next_hop[current]
            nodes.append(current)
            edges.append(edge_id)
        return SearchResult(cost, nodes, edges)

    def rebuild(self, result: SearchResult):
        self.g, self.rhs = dict(result.distances), dict(result.distances)
        self.rhs[self.start] = 0.0
        self.queue = KeyQueue()
        self.state_version = self.graph.version


def safe_reuse(previous: SearchResult | None, changes: list[dict]) -> bool:
    if previous is None or not math.isfinite(previous.cost):
        return False
    path = set(previous.edges)
    return all(c['newCost'] >= c['oldCost']
               and (c['id'] not in path or c['oldCost'] == c['newCost']) for c in changes)


class HybridPlanner:
    def __init__(self, graph, start, goal, restart_fraction=0.25):
        self.graph, self.start, self.goal = graph, start, goal
        self.restart_fraction = restart_fraction
        self.lpa = LPAStar(graph, start, goal)
        self.previous = None

    def run(self, changes, initial=False):
        if initial:
            result = self.lpa.compute()
            if result.action != 'recompute':
                result.action = 'initialize'
                result.reason = 'New start–destination query; build search state.'
        else:
            self.lpa.notify(changes)
            if safe_reuse(self.previous, changes):
                return SearchResult(self.previous.cost, list(self.previous.nodes), list(self.previous.edges),
                                    peak_queue=len(self.lpa.queue.active), state_entries=self.lpa.state_entries(),
                                    action='reuse', reason='No cost decreases; every edge on the old optimal route is unchanged.')
            if len(changes) >= 3 and len(changes) / len(self.graph.edges) >= self.restart_fraction:
                result = fresh_search(self.graph, self.start, self.goal, full=True)
                self.lpa.rebuild(result)
                result.state_entries = self.lpa.state_entries()
                result.action = 'recompute'
                result.reason = 'Exploratory restart threshold reached; full Dijkstra rebuilt the cache.'
            else:
                result = self.lpa.compute()
                if result.action != 'recompute':
                    result.action = 'repair'
                    result.reason = 'Safe reuse does not apply; repair inconsistent LPA* states.'
        self.previous = result
        return result


def measured(function) -> SearchResult:
    start = perf_counter()
    result = function()
    result.runtime_ms = (perf_counter() - start) * 1000
    return result


def valid_route(graph, start, goal, result):
    if not math.isfinite(result.cost):
        return not result.nodes and not result.edges
    if not result.nodes or result.nodes[0] != start or result.nodes[-1] != goal:
        return False
    if len(result.edges) != len(result.nodes) - 1:
        return False
    total = 0.0
    for index, edge_id in enumerate(result.edges):
        edge = graph.edges.get(edge_id)
        a, b = result.nodes[index:index + 2]
        if edge is None or not (edge['a'] == a and edge['b'] == b
                                or edge.get('direction') != 'forward' and edge['a'] == b and edge['b'] == a):
            return False
        total += graph.costs[edge_id]
    return equal_cost(total, result.cost)


class RoutingExperiment:
    """One fixed endpoint pair. Caches belong to this query, never the UI."""
    def __init__(self, graph, start, goal):
        check_query(graph, start, goal)
        self.graph, self.start, self.goal = graph, start, goal
        self.lpa = self.hybrid = None

    def initialize(self):
        return self._run([], initial=True)

    def update(self, updates):
        cache_setup = {}
        # Restarted servers restore durable graph state, then explicitly rebuild
        # only the incremental caches. This work is included in their metrics.
        if self.lpa is None:
            def warm_lpa():
                self.lpa = LPAStar(self.graph, self.start, self.goal)
                return self.lpa.compute()
            def warm_hybrid():
                self.hybrid = HybridPlanner(self.graph, self.start, self.goal)
                return self.hybrid.run([], initial=True)
            cache_setup = {'lpa': measured(warm_lpa), 'hybrid': measured(warm_hybrid)}
        started = perf_counter()
        changes = self.graph.update(updates)
        graph_update_ms = (perf_counter() - started) * 1000
        return self._run(changes, graph_update_ms=graph_update_ms, cache_setup=cache_setup)

    def _run(self, changes, *, initial=False, graph_update_ms=0.0, cache_setup=None):
        def run_lpa():
            if initial:
                self.lpa = LPAStar(self.graph, self.start, self.goal)
            else:
                self.lpa.notify(changes)
            result = self.lpa.compute()
            if result.action != 'recompute':
                result.action = 'initialize' if initial else 'repair'
            return result
        def run_hybrid():
            if initial:
                self.hybrid = HybridPlanner(self.graph, self.start, self.goal)
            return self.hybrid.run(changes, initial)
        results = {
            'dijkstra': measured(lambda: fresh_search(self.graph, self.start, self.goal)),
            'astar': measured(lambda: fresh_search(self.graph, self.start, self.goal, astar=True)),
            'lpa': measured(run_lpa), 'hybrid': measured(run_hybrid),
        }
        for method, setup in (cache_setup or {}).items():
            result = results[method]
            result.runtime_ms += setup.runtime_ms
            result.expanded += setup.expanded
            result.relaxations += setup.relaxations
            result.peak_queue = max(result.peak_queue, setup.peak_queue)
        started = perf_counter()
        agreement = all(equal_cost(results['dijkstra'].cost, result.cost)
                        and valid_route(self.graph, self.start, self.goal, result) for result in results.values())
        validation_ms = (perf_counter() - started) * 1000
        if not agreement:
            raise RuntimeError('Algorithm cost/path validation failed; result was not committed.')
        return {'phase': 'initial' if initial else 'update', 'version': self.graph.version,
                'changes': [{**c, 'oldCost': c['oldCost'] if math.isfinite(c['oldCost']) else None,
                             'newCost': c['newCost'] if math.isfinite(c['newCost']) else None} for c in changes],
                'graphUpdateMs': graph_update_ms, 'validationMs': validation_ms, 'agreement': agreement,
                'cacheRebuilt': bool(cache_setup),
                'cacheInitializationMs': {k: v.runtime_ms for k, v in (cache_setup or {}).items()},
                'results': {method: result.payload() for method, result in results.items()}}
