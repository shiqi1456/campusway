"""Stop only the matching locally launched CampusWay Python service."""
import json
import os
from pathlib import Path
import signal
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def main():
    metadata_path = ROOT/'data/runtime/server.json'
    if not metadata_path.exists():
        print('No launched Python backend was recorded.')
        return
    metadata = json.loads(metadata_path.read_text(encoding='utf-8'))
    if Path(metadata['projectRoot']).resolve() != ROOT:
        raise RuntimeError('Service metadata belongs to another project.')
    try:
        with urllib.request.urlopen(f'http://127.0.0.1:{metadata["port"]}/health', timeout=2) as response:
            live = json.load(response)
    except (OSError, ValueError):
        print('Python backend is already stopped.')
        return
    if (live.get('app') != 'campusway-api' or Path(live['projectRoot']).resolve() != ROOT
            or live['engine']['pid'] != metadata['pid'] or live['engine']['instanceId'] != metadata['instanceId']):
        raise RuntimeError('Running service does not match the recorded process; it was not stopped.')
    os.kill(metadata['pid'], signal.SIGTERM)
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{metadata["port"]}/health', timeout=.5) as response:
                current = json.load(response)
            if current.get('engine', {}).get('instanceId') != metadata['instanceId']:
                break
        except (OSError, ValueError):
            break
        time.sleep(.1)
    else:
        raise RuntimeError('Shutdown was requested but not confirmed. Check data/runtime/backend-server.log.')
    print('CampusWay Python backend stopped. SQLite data and exports are preserved.')


if __name__ == '__main__':
    main()
