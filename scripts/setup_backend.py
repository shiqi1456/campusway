"""Create an isolated local Python environment and install the pinned backend."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parents[1]


def environment_python():
    directory = ROOT / ('.venv' if os.name == 'nt' else '.venv-macos' if sys.platform == 'darwin' else '.venv-linux')
    return directory / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def ensure_environment():
    if sys.version_info < (3, 11):
        raise RuntimeError('Python 3.11 or newer is required; Python 3.12 is the tested version.')
    executable = environment_python()
    if not executable.exists():
        print('Creating the project Python environment…', flush=True)
        venv.EnvBuilder(with_pip=True).create(executable.parents[1])
    requirements = ROOT/'backend/requirements.lock'
    digest = hashlib.sha256(requirements.read_bytes()).hexdigest()
    stamp = executable.parents[1]/'.campusway-requirements.sha256'
    try:
        probe = subprocess.run([str(executable), '-c', 'import fastapi,uvicorn,httpx'], capture_output=True)
    except OSError as error:
        raise RuntimeError(f'The local Python environment is unusable: {executable}. '
                           'Rename its environment folder and launch again to recreate it.') from error
    if probe.returncode or not stamp.exists() or stamp.read_text(encoding='utf-8').strip() != digest:
        print('Installing pinned backend dependencies (first run needs internet)…', flush=True)
        subprocess.run([str(executable), '-m', 'pip', 'install', '-r', str(requirements)], check=True)
        stamp.write_text(digest + '\n', encoding='utf-8')
    return executable


if __name__ == '__main__':
    print(ensure_environment())
