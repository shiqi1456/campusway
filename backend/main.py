"""FastAPI entry point. All routing endpoints execute the Python implementation."""
from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from time import perf_counter
from uuid import UUID

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .config import DATASET_PATH, ROOT, dataset_hash, load_dataset
from .jobs import ExperimentJobs
from .hierarchy import hierarchy_payload
from .models import RouteRequest, TrialRequest, UpdateRequest
from .service import RoutingService, ServiceError
from .storage import Store


def create_app(database_path: Path | None = None, *, dataset_path: Path = DATASET_PATH):
    database_path = Path(database_path or os.environ.get('CAMPUSWAY_DB', ROOT / 'data/runtime/campusway.sqlite3'))
    store = Store(database_path)
    service = RoutingService(load_dataset(dataset_path), store, dataset_sha=dataset_hash(dataset_path))
    logger = logging.getLogger('campusway.calculations')
    logger.setLevel(logging.INFO)
    if database_path == ROOT / 'data/runtime/campusway.sqlite3' and not logger.handlers:
        handler = logging.FileHandler(database_path.parent / 'calculations.jsonl', encoding='utf-8')
        logger.addHandler(handler)
    @asynccontextmanager
    async def lifespan(application):
        application.state.jobs = ExperimentJobs(store)
        yield
        application.state.jobs.close()

    application = FastAPI(title='CampusWay Python Routing API', version='1.0.0', lifespan=lifespan)
    application.state.routing_service = service
    application.state.store = store
    application.add_middleware(TrustedHostMiddleware, allowed_hosts=['127.0.0.1', 'localhost', 'testserver', '[::1]'])

    @application.middleware('http')
    async def response_metadata(request: Request, call_next):
        started = perf_counter()
        # Static references are served locally; no remote CORS access is enabled.
        if request.method not in ('GET', 'HEAD', 'OPTIONS'):
            origin = request.headers.get('origin')
            expected = f'{request.url.scheme}://{request.url.netloc}'
            if origin is not None and origin != expected:
                return JSONResponse({'detail': 'Cross-origin mutations are not allowed.'}, status_code=403)
        response = await call_next(request)
        response.headers['X-CampusWay-Engine'] = 'Python'
        response.headers['X-CampusWay-Instance'] = service.engine['instanceId']
        response.headers['X-Server-Time-Ms'] = f'{(perf_counter()-started)*1000:.3f}'
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        return response

    @application.exception_handler(ServiceError)
    async def service_error(request, error):
        return JSONResponse({'detail': str(error)}, status_code=error.status)

    @application.exception_handler(ValueError)
    async def invalid_value(request, error):
        return JSONResponse({'detail': str(error)}, status_code=422)

    @application.get('/health')
    def health():
        return {'app': 'campusway-api', 'apiVersion': 1, 'engine': service.engine,
                'storage': 'SQLite', 'projectRoot': str(ROOT)}

    @application.get('/__ub_editor_health', include_in_schema=False)
    def old_health():
        return {'app': 'ub-route-workbench', 'version': 2, 'backend': 'FastAPI', 'pid': os.getpid()}

    @application.get('/api/graph')
    def graph():
        return {'dataset': service.dataset, 'datasetSha256': service.dataset_sha, 'engine': service.engine,
                'note': service.dataset['provenance']['note']}

    @application.post('/api/routes')
    def route(request: RouteRequest):
        return service.command(request)

    @application.get('/api/hierarchy')
    def hierarchy():
        return hierarchy_payload(service.dataset)

    @application.post('/api/graph/updates')
    def update(request: UpdateRequest):
        return service.command(request, is_update=True)

    @application.get('/api/sessions/{session_id}')
    def session(session_id: UUID):
        return service.get(str(session_id))

    @application.get('/api/sessions/{session_id}/export')
    def export(session_id: UUID):
        return JSONResponse(service.export(str(session_id)), headers={
            'Content-Disposition': f'attachment; filename="campusway-session-{session_id}.json"'})

    @application.post('/api/experiments', status_code=202)
    def submit_experiment(body: TrialRequest, request: Request):
        return request.app.state.jobs.submit(body)

    @application.get('/api/experiments/{job_id}')
    def experiment(job_id: UUID, request: Request):
        return request.app.state.jobs.get(str(job_id))

    @application.get('/api/experiments/{job_id}/result')
    def experiment_result(job_id: UUID, request: Request):
        job = request.app.state.jobs.get(str(job_id), include_result=True)
        if job['status'] != 'completed':
            raise ServiceError(409, f'Experiment is {job["status"]}.')
        return JSONResponse(job['result'], headers={
            'Content-Disposition': f'attachment; filename="campusway-python-trial-{job_id}.json"'})

    @application.get('/', include_in_schema=False)
    def home():
        return RedirectResponse('/app/')

    @application.get('/Map Reference Catalog.html', include_in_schema=False)
    def map_catalog():
        return FileResponse(ROOT / 'Map Reference Catalog.html')

    @application.get('/docs/history/MAP_COLLECTION_NOTES.md', include_in_schema=False)
    def map_notes():
        return FileResponse(ROOT / 'docs/history/MAP_COLLECTION_NOTES.md')

    @application.get('/Indoor Reference Atlas.pdf', include_in_schema=False)
    def atlas():
        return FileResponse(ROOT / 'Indoor Reference Atlas.pdf')

    for url, directory in [('/app', ROOT/'app'), ('/editor', ROOT/'editor'),
                           ('/data/raw', ROOT/'data/raw'), ('/data/derived', ROOT/'data/derived')]:
        application.mount(url, StaticFiles(directory=directory, html=True), name=url.strip('/').replace('/', '-'))
    # There is deliberately no /data/runtime, backend source, or .venv mount.
    return application


# Uvicorn loads create_app with --factory, keeping imports side-effect free.
