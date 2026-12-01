"""Application boundary: per-session locks, optimistic revisions and durable events."""
from __future__ import annotations

import copy
import hashlib
import logging
import os
import platform
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4

from .config import dataset_hash
from .hierarchy import route_levels
from .routing import Graph, RoutingExperiment, check_query
from .storage import RevisionConflict, Store, encode

LOGGER = logging.getLogger('campusway.calculations')


def utc_now():
    return datetime.now(timezone.utc).isoformat()


class ServiceError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


@dataclass
class Session:
    id: str
    graph: Graph
    conditions: dict
    origin: str
    destination: str
    revision: int = 0
    penalty: float = 0.0
    weather: str = 'clear'
    experiment: RoutingExperiment | None = None
    record: dict | None = None
    preferences: dict = field(default_factory=lambda: {'avoidStairs': False, 'preferElevators': False, 'atMinute': 720})


@dataclass
class Entry:
    session: Session
    lock: threading.RLock = field(default_factory=threading.RLock)


class RoutingService:
    def __init__(self, dataset, store: Store, *, dataset_sha=None):
        self.dataset, self.store = dataset, store
        self.dataset_sha = dataset_sha or dataset_hash()
        self.entries, self.lock, self.request_locks = {}, threading.RLock(), {}
        self.engine = {'language': 'Python', 'framework': 'FastAPI', 'pythonVersion': platform.python_version(),
                       'pid': os.getpid(), 'instanceId': str(uuid4())}

    def _new_session(self, origin, destination):
        graph = Graph(self.dataset)
        check_query(graph, origin, destination)
        return Session(str(uuid4()), graph, {e: {'closed': False, 'delayS': 0.0} for e in graph.edges}, origin, destination)

    def _restore(self, state):
        if state.get('stateSchemaVersion', 1) not in (1, 2):
            raise ServiceError(409, 'Unsupported session schema version. Start a new session; saved data is preserved.')
        if state['datasetSha256'] != self.dataset_sha:
            raise ServiceError(409, 'Stored graph belongs to another dataset version. Start a new session.')
        session = self._new_session(state['origin'], state['destination'])
        session.id, session.revision = state['id'], state['revision']
        session.conditions, session.penalty, session.weather = state['conditions'], state['penalty'], state['weather']
        session.preferences = state.get('preferences', session.preferences)
        session.graph.update(self.costs(session))
        session.graph.version = state['graphVersion']
        session.record = state['record']
        session.experiment = RoutingExperiment(session.graph, session.origin, session.destination)
        return session

    def _entry(self, session_id):
        with self.lock:
            if session_id not in self.entries:
                state = self.store.session(session_id)
                if state is None:
                    raise ServiceError(404, 'Session not found. Start a new navigation session.')
                self.entries[session_id] = Entry(self._restore(state))
            return self.entries[session_id]

    def _refresh(self, entry):
        state = self.store.session(entry.session.id)
        if state and state['revision'] != entry.session.revision:
            entry.session = self._restore(state)

    def costs(self, session):
        result = []
        for edge_id, edge in session.graph.edges.items():
            condition = session.conditions[edge_id]
            stairs = edge.get('connectionType') in ('stairs', 'outdoor-steps')
            hours = condition.get('openingHours', [])
            outside_hours = bool(hours) and not any(start <= session.preferences['atMinute'] < end for start, end in hours)
            blocked = condition['closed'] or outside_hours or (stairs and session.preferences['avoidStairs'])
            cost = float('inf') if blocked else (edge['baseTimeS'] + condition['delayS']
                + session.penalty * edge.get('outdoorM', 0)
                + (120 if stairs and session.preferences['preferElevators'] else 0))
            result.append({'id': edge_id, 'cost': cost})
        return result

    def _state(self, session):
        return {'stateSchemaVersion': 2, 'id': session.id, 'revision': session.revision, 'graphVersion': session.graph.version,
                'datasetSha256': self.dataset_sha, 'origin': session.origin, 'destination': session.destination,
                'conditions': session.conditions, 'penalty': session.penalty, 'weather': session.weather,
                'record': session.record, 'preferences': session.preferences}

    def _snapshot(self, session):
        return {'sessionId': session.id, 'revision': session.revision, 'graphVersion': session.graph.version,
                'origin': session.origin, 'destination': session.destination, 'outdoorPenalty': session.penalty,
                'weather': session.weather, 'conditions': [{'id': edge_id, **value} for edge_id, value in session.conditions.items()],
                'record': session.record, 'engine': self.engine, 'preferences': session.preferences}

    def _with_history(self, snapshot):
        history = self.store.history(snapshot['sessionId'], snapshot['revision'])
        snapshot = {**snapshot, 'engine': self.engine, 'historyTotal': snapshot['revision']}
        snapshot['history'] = [{key: event[key] for key in ('revision', 'version', 'phase', 'description', 'agreement', 'origin', 'destination')}
                               | {'changes': event['changes'], 'results': {'hybrid': {'action': event['results']['hybrid']['action']}}}
                               for event in history]
        return snapshot

    def get(self, session_id):
        entry = self._entry(session_id)
        with entry.lock:
            self._refresh(entry)
            return self._with_history(self._snapshot(entry.session))

    def _replayed(self, request, fingerprint):
        cached = self.store.command(str(request.request_id))
        if cached:
            if cached[0] != fingerprint:
                raise ServiceError(409, 'requestId was already used with a different command.')
            return self._with_history(cached[1])
        return None

    def command(self, request, *, is_update=False):
        with self.lock:
            request_lock = self.request_locks.setdefault(str(request.request_id), threading.RLock())
        with request_lock:
            return self._command(request, is_update=is_update)

    def _command(self, request, *, is_update=False):
        fingerprint = hashlib.sha256(encode(request.model_dump(mode='json', by_alias=True)).encode()).hexdigest()
        with self.lock:
            replayed = self._replayed(request, fingerprint)
            if replayed:
                return replayed
            if request.session_id:
                entry = self._entry(str(request.session_id))
            else:
                if is_update:
                    raise ServiceError(422, 'An update needs a session.')
                entry = Entry(self._new_session(request.origin, request.destination))
        with entry.lock:
            self._refresh(entry)
            replayed = self._replayed(request, fingerprint)
            if replayed:
                return replayed
            current = entry.session
            if request.session_id and request.expected_revision != current.revision:
                raise ServiceError(409, f'Session revision changed. Current revision is {current.revision}; reload before retrying.')
            candidate = copy.deepcopy(current)
            if request.preferences is not None:
                candidate.preferences = request.preferences.model_dump(by_alias=True)
            if is_update:
                for edge in request.edge_updates:
                    if edge.edge_id not in candidate.graph.edges:
                        raise ServiceError(422, f'Unknown edge: {edge.edge_id}')
                if request.reset:
                    candidate.conditions = {e: {'closed': False, 'delayS': 0.0} for e in candidate.graph.edges}
                    candidate.penalty, candidate.weather = 0.0, 'clear'
                if request.weather is not None:
                    candidate.weather = request.weather
                    candidate.penalty = {'clear': 0.0, 'rain': 0.8, 'snow': 1.6}[request.weather]
                elif request.outdoor_penalty is not None:
                    candidate.penalty, candidate.weather = request.outdoor_penalty, 'custom'
                for edge in request.edge_updates:
                    if edge.closed is not None:
                        candidate.conditions[edge.edge_id]['closed'] = edge.closed
                    if edge.delay_s is not None:
                        candidate.conditions[edge.edge_id]['delayS'] = edge.delay_s
                    if edge.opening_hours is not None:
                        candidate.conditions[edge.edge_id]['openingHours'] = edge.opening_hours
                candidate.record = candidate.experiment.update(self.costs(candidate))
            else:
                check_query(candidate.graph, request.origin, request.destination)
                candidate.origin, candidate.destination = request.origin, request.destination
                candidate.graph.update(self.costs(candidate))
                candidate.experiment = RoutingExperiment(candidate.graph, candidate.origin, candidate.destination)
                candidate.record = candidate.experiment.initialize()
            candidate.revision += 1
            event = candidate.record
            for result in event['results'].values():
                selected = [candidate.graph.edges[edge_id] for edge_id in result['edges']]
                result['summary'] = {
                    'walkS': sum(e['baseTimeS'] + candidate.conditions[e['id']]['delayS'] for e in selected),
                    'distanceM': sum(e.get('lengthM', 0) for e in selected),
                    'outdoorM': sum(e.get('outdoorM', 0) for e in selected),
                    'floorChanges': sum(e.get('connectionType') in ('stairs', 'elevator') for e in selected),
                    'stairsSegments': sum(e.get('connectionType') in ('stairs', 'outdoor-steps') for e in selected),
                    'elevatorSegments': sum(e.get('connectionType')=='elevator' for e in selected)}
                if self.dataset['schemaVersion']>=10:
                    result['environmentMeters'] = {context: 0.0 for context in ('indoor', 'outdoor', 'covered', 'entrance')}
                    for edge in selected:
                        result['environmentMeters'][edge['environment']] += edge['lengthM']
                result['levelItinerary'] = route_levels(self.dataset, result['nodes'], selected)
            event.update(revision=candidate.revision, description=request.description, origin=candidate.origin,
                         preferences=copy.deepcopy(candidate.preferences),
                         destination=candidate.destination, penalty=candidate.penalty,
                         conditions=[{'id': edge_id, **value} for edge_id, value in candidate.conditions.items()],
                         costSnapshot=[{'id': update['id'], 'cost': update['cost'] if update['cost'] != float('inf') else None}
                                       for update in self.costs(candidate)], requestId=str(request.request_id),
                         computedAt=utc_now(), computedBy=self.engine, datasetSha256=self.dataset_sha)
            snapshot = self._snapshot(candidate)
            try:
                self.store.commit(candidate.id, current.revision, self._state(candidate), event,
                                  str(request.request_id), fingerprint, snapshot)
            except RevisionConflict as error:
                raise ServiceError(409, str(error)) from error
            entry.session = candidate
            with self.lock:
                self.entries[candidate.id] = entry
            LOGGER.info(encode({'event': 'route_calculated', 'requestId': str(request.request_id),
                                'sessionId': candidate.id, 'revision': candidate.revision,
                                'graphVersion': candidate.graph.version, 'phase': event['phase'],
                                'hybridAction': event['results']['hybrid']['action'], 'agreement': event['agreement'],
                                'cost': event['results']['dijkstra']['cost'], 'pid': os.getpid()}))
            return self._with_history(snapshot)

    def export(self, session_id):
        entry = self._entry(session_id)
        with entry.lock:
            self._refresh(entry)
            return {'schema': 'campusway-session/v1', 'exportedAt': utc_now(), 'dataset': self.dataset,
                    'datasetSha256': self.dataset_sha, 'engine': self.engine,
                    'units': {'cost': 'seconds-equivalent', 'infiniteCost': 'null indicates closed/unreachable',
                              'time': 'modeled seconds', 'distance': 'synthetic meters'},
                    'hybridRule': {'restartFraction': 0.25, 'minRestartEdges': 3},
                    'records': self.store.history(session_id, limit=100000)}
