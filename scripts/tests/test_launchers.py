"""Launcher checks; shell tests use stubs and never start a second backend."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SHELL = os.environ.get('CAMPUSWAY_TEST_BASH') or shutil.which('bash')


@unittest.skipUnless(SHELL, 'Set CAMPUSWAY_TEST_BASH to a Bash executable for shell checks.')
class MacLauncherShellTests(unittest.TestCase):
    def test_shell_syntax(self):
        for script in ('Start CampusWay.command', 'Stop CampusWay.command', 'scripts/run_macos.sh'):
            with self.subTest(script=script):
                subprocess.run([SHELL, '-n', script], cwd=ROOT, check=True, capture_output=True)

    def test_start_and_stop_forward_paths_with_spaces_and_arguments(self):
        # A fresh copy has no Mac environment, so the fake python3.12 is selected.
        # This validates quoting, version probing and argument forwarding in Bash;
        # it is not a native macOS/Python compatibility test.
        with tempfile.TemporaryDirectory(prefix='CampusWay launcher ') as temporary:
            directory = Path(temporary)
            project = directory/'project with spaces'
            scripts = project/'scripts'
            scripts.mkdir(parents=True)
            shutil.copyfile(ROOT/'scripts/run_macos.sh', scripts/'run_macos.sh')
            stub = directory/'python3.12'
            stub.write_text('#!/bin/sh\nif [ "$1" = "-c" ]; then exit 0; fi\n'
                            'printf "%s\\n" "$@" > "$CAMPUSWAY_LAUNCHER_RECORD"\n', encoding='utf-8', newline='\n')
            stub.chmod(0o755)
            record = directory/'arguments.txt'
            env = dict(os.environ, CAMPUSWAY_LAUNCHER_RECORD=str(record).replace('\\', '/'))
            # Git Bash uses a POSIX PATH; preserve its standard utilities.
            if os.name == 'nt':
                windows_path = str(directory).replace('\\', '/')
                prefix = '/' + windows_path[0].lower() + windows_path[2:]
                env['PATH'] = prefix + ':/usr/bin:/bin'
            else:
                env['PATH'] = str(directory) + os.pathsep + os.environ.get('PATH', '')
            for mode in ('start', 'stop'):
                with self.subTest(mode=mode):
                    result = subprocess.run([SHELL, './scripts/run_macos.sh', mode, '--no-browser', '--port', '18765'],
                                            cwd=project, env=env, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    arguments = record.read_text(encoding='utf-8').splitlines()
                    self.assertTrue(arguments[0].endswith('/project with spaces/scripts/' + mode + '_backend.py'))
                    self.assertEqual(arguments[1:], ['--no-browser', '--port', '18765'])


if __name__ == '__main__':
    unittest.main()
