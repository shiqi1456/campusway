"""Cross-platform service launcher. No archive or application bundle is built."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import time
import urllib.error
import urllib.request
import webbrowser

from setup_backend import ROOT, ensure_environment


def health(port):
    try:
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=1) as response:
            result = json.load(response)
            return result if isinstance(result, dict) else None
    except (OSError, ValueError):
        return None


def belongs_to_project(result):
    return (result.get('app') == 'campusway-api'
            and isinstance(result.get('projectRoot'), str)
            and Path(result['projectRoot']).resolve() == ROOT
            and isinstance(result.get('engine'), dict)
            and isinstance(result['engine'].get('pid'), int)
            and result['engine']['pid'] > 0
            and bool(result['engine'].get('instanceId')))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--page', choices=['app', 'editor'], default='app')
    parser.add_argument('--no-browser', action='store_true')
    options = parser.parse_args()
    if not 1 <= options.port <= 65535:
        parser.error('--port must be between 1 and 65535')
    existing = health(options.port)
    if existing and not belongs_to_project(existing):
        raise RuntimeError('This port serves another project. Stop it or select a different --port.')
    if not existing:
        with socket.socket() as probe:
            # POSIX may retain TIME_WAIT sockets after a clean stop. Match
            # the server's reuse behavior without taking over a live listener.
            if os.name != 'nt':
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                probe.bind(('127.0.0.1', options.port))
            except OSError as error:
                raise RuntimeError(f'Port {options.port} is occupied; stop the previous local server first.') from error
        executable = ensure_environment()
        runtime = ROOT/'data/runtime'
        runtime.mkdir(parents=True, exist_ok=True)
        with (runtime/'backend-server.log').open('ab') as log:
            process = subprocess.Popen([str(executable), '-m', 'uvicorn', 'backend.main:create_app', '--factory',
                                        '--host', '127.0.0.1', '--port', str(options.port)], cwd=ROOT,
                                       stdout=log, stderr=subprocess.STDOUT,
                                       creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
                                       start_new_session=os.name != 'nt')
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            existing = health(options.port)
            if existing:
                # Windows venv's python.exe may delegate to a child interpreter;
                # its Popen PID need not equal the backend's actual serving PID.
                if not belongs_to_project(existing):
                    if process.poll() is None:
                        process.terminate()
                    raise RuntimeError('Port was taken by another service during startup. It was not stopped.')
                break
            if process.poll() is not None:
                raise RuntimeError('Backend exited. See data/runtime/backend-server.log.')
            time.sleep(.2)
        if not existing:
            process.terminate()
            raise RuntimeError('Backend did not become ready. See data/runtime/backend-server.log.')
    # Also repair missing metadata when reusing this project's live service.
    runtime = ROOT/'data/runtime'
    runtime.mkdir(parents=True, exist_ok=True)
    (runtime/'server.json').write_text(json.dumps({'pid': existing['engine']['pid'], 'port': options.port,
        'projectRoot': str(ROOT), 'instanceId': existing['engine']['instanceId']}, indent=2), encoding='utf-8')
    url = f'http://127.0.0.1:{options.port}/{options.page}/'
    print(f'Python backend ready: {url}\nAPI documentation: http://127.0.0.1:{options.port}/docs')
    if not options.no_browser:
        if not webbrowser.open(url):
            print('Open the app URL above in your browser.')


if __name__ == '__main__':
    main()
