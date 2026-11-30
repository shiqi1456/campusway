"""SQLite persistence for session snapshots, ordered events and idempotent commands."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path


class RevisionConflict(Exception):
    pass


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


class Store:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as connection:
            connection.execute('PRAGMA journal_mode=WAL')
            connection.executescript('''
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY, revision INTEGER NOT NULL, state TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS events (
                    session_id TEXT NOT NULL, revision INTEGER NOT NULL, payload TEXT NOT NULL,
                    PRIMARY KEY (session_id, revision), FOREIGN KEY (session_id) REFERENCES sessions(id));
                CREATE TABLE IF NOT EXISTS commands (
                    request_id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, response TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, payload TEXT NOT NULL);
            ''')

    @contextmanager
    def connection(self):
        connection = sqlite3.connect(self.path, timeout=10)
        connection.execute('PRAGMA foreign_keys=ON')
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def session(self, session_id):
        with self.connection() as connection:
            row = connection.execute('SELECT state FROM sessions WHERE id=?', (session_id,)).fetchone()
        return json.loads(row[0]) if row else None

    def command(self, request_id):
        with self.connection() as connection:
            row = connection.execute('SELECT fingerprint,response FROM commands WHERE request_id=?', (request_id,)).fetchone()
        return (row[0], json.loads(row[1])) if row else None

    def history(self, session_id, through_revision=None, limit=100):
        through_revision = through_revision if through_revision is not None else 2**63 - 1
        with self.connection() as connection:
            rows = connection.execute('SELECT payload FROM events WHERE session_id=? AND revision<=? '
                                      'ORDER BY revision DESC LIMIT ?', (session_id, through_revision, limit)).fetchall()
        return [json.loads(row[0]) for row in reversed(rows)]

    def commit(self, session_id, previous_revision, state, event, request_id, fingerprint, response):
        with self.connection() as connection:
            if previous_revision == 0:
                connection.execute('INSERT INTO sessions(id,revision,state) VALUES(?,?,?)',
                                   (session_id, state['revision'], encode(state)))
            else:
                cursor = connection.execute('UPDATE sessions SET revision=?,state=? WHERE id=? AND revision=?',
                                            (state['revision'], encode(state), session_id, previous_revision))
                if cursor.rowcount != 1:
                    raise RevisionConflict('Session changed before this command could commit.')
            connection.execute('INSERT INTO events(session_id,revision,payload) VALUES(?,?,?)',
                               (session_id, state['revision'], encode(event)))
            connection.execute('INSERT INTO commands(request_id,fingerprint,response) VALUES(?,?,?)',
                               (request_id, fingerprint, encode(response)))

    def job(self, job_id):
        with self.connection() as connection:
            row = connection.execute('SELECT fingerprint,payload FROM jobs WHERE id=?', (job_id,)).fetchone()
        return (row[0], json.loads(row[1])) if row else None

    def save_job(self, job_id, fingerprint, payload):
        with self.connection() as connection:
            connection.execute('INSERT INTO jobs(id,fingerprint,payload) VALUES(?,?,?) '
                               'ON CONFLICT(id) DO UPDATE SET payload=excluded.payload',
                               (job_id, fingerprint, encode(payload)))

    def interrupt_old_jobs(self):
        with self.connection() as connection:
            rows = connection.execute('SELECT id,payload FROM jobs').fetchall()
            for job_id, raw in rows:
                payload = json.loads(raw)
                if payload['status'] in ('queued', 'running'):
                    payload.update(status='interrupted', error='Backend restarted; submit a new trial.')
                    connection.execute('UPDATE jobs SET payload=? WHERE id=?', (encode(payload), job_id))
