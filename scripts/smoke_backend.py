"""Test launch/reuse/restart/stop on a fresh checkout; never stop a live owner.

Intended for CI or a disposable fresh checkout, not an active user's server.
"""
import json
from pathlib import Path
import subprocess
import sys
import urllib.error
import urllib.request
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]


def request(path, body=None):
    encoded=json.dumps(body).encode() if body is not None else None
    req=urllib.request.Request('http://127.0.0.1:8765'+path,data=encoded,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=10) as response:
        return json.load(response)


def command(script, *args):
    subprocess.run([sys.executable,str(ROOT/'scripts'/script),*args],cwd=ROOT,check=True,timeout=180)


def main():
    try:
        request('/health')
    except (OSError, ValueError):
        pass
    else:
        raise SystemExit('A live server is present. Use a fresh checkout; nothing was stopped.')
    started=False
    try:
        command('start_backend.py','--no-browser')
        started=True
        first=request('/health')
        command('start_backend.py','--no-browser')
        assert request('/health')['engine']['instanceId']==first['engine']['instanceId']
        route=request('/api/routes',{'requestId':str(uuid4()),'origin':'jarvis-lobby','destination':'jarvis-2-study','preferences':{'avoidStairs':True,'atMinute':720}})
        assert route['record']['agreement'] and route['record']['results']['hybrid']['summary']['elevatorSegments']==2
        command('stop_backend.py')
        started=False
        command('start_backend.py','--no-browser')
        started=True
        assert request('/health')['engine']['instanceId']!=first['engine']['instanceId']
        restored=request('/api/sessions/'+route['sessionId'])
        assert restored['preferences']==route['preferences']
        assert request('/api/hierarchy')['counts']['buildings']==13
        print('Native launcher lifecycle and persisted preferences: passed.')
    finally:
        if started:
            command('stop_backend.py')


if __name__=='__main__':
    main()
