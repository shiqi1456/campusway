"""A bounded process-based job runner for reproducible experiments."""
import hashlib
import multiprocessing
import threading
from concurrent.futures import ProcessPoolExecutor
from uuid import uuid4

from .service import ServiceError, utc_now
from .storage import encode
from .trials import run_trial


class ExperimentJobs:
    def __init__(self, store):
        self.store, self.lock = store, threading.RLock()
        self.pool = ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context('spawn'))
        self.active = None
        self.store.interrupt_old_jobs()

    def submit(self, request):
        fingerprint = hashlib.sha256(encode(request.model_dump(mode='json', by_alias=True)).encode()).hexdigest()
        job_id = str(request.request_id)
        with self.lock:
            existing = self.store.job(job_id)
            if existing:
                if existing[0] != fingerprint:
                    raise ServiceError(409, 'Trial requestId was already used with other parameters.')
                return self._public(existing[1])
            if self.active is not None and not self.active.done():
                raise ServiceError(409, 'An experiment is already running. Wait for it to finish.')
            payload = {'id': job_id, 'status': 'running', 'submittedAt': utc_now(),
                       'parameters': {'seed': request.seed, 'size': request.size, 'updates': request.updates}}
            self.store.save_job(job_id, fingerprint, payload)
            try:
                future = self.pool.submit(run_trial, request.seed, request.size, request.updates)
            except Exception:
                self.store.save_job(job_id, fingerprint, payload | {'status': 'failed', 'error': 'Worker could not start.'})
                raise
            self.active = future
            def completed(done):
                try:
                    result = done.result()
                    final = payload | {'status': 'completed', 'completedAt': utc_now(), 'result': result}
                except Exception as error:
                    final = payload | {'status': 'failed', 'completedAt': utc_now(), 'error': str(error)}
                self.store.save_job(job_id, fingerprint, final)
            future.add_done_callback(completed)
            return self._public(payload)

    @staticmethod
    def _public(payload):
        return {key: value for key, value in payload.items() if key != 'result'}

    def get(self, job_id, include_result=False):
        value = self.store.job(job_id)
        if value is None:
            raise ServiceError(404, 'Experiment not found.')
        return value[1] if include_result else self._public(value[1])

    def close(self):
        self.pool.shutdown(wait=False, cancel_futures=True)
