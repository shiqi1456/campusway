"""Reject CJK ideographs in current project-owned tracked text and filenames.

Binary reference sheets and original third-party raw documents are excluded;
their pixels/source language must never be altered by this check.
"""
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
HAN = re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff\U00020000-\U0002ffff]')


def check():
    files = subprocess.check_output(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'], cwd=ROOT).decode('utf-8').split('\0')
    failures = []
    for name in sorted(set(filter(None, files))):
        path = ROOT/name
        if not path.is_file():
            continue
        if HAN.search(name):
            failures.append(name + ': non-English filename')
        if name.startswith('data/raw/') or path.suffix.lower() in ('.pdf', '.jpg', '.png'):
            continue
        try:
            content = path.read_text(encoding='utf-8')
        except UnicodeError:
            continue
        for line_number, line in enumerate(content.splitlines(), 1):
            if HAN.search(line):
                failures.append(f'{name}:{line_number}: CJK text')
    if failures:
        raise SystemExit('\n'.join(failures))
    print('English-only project text and filenames: passed.')


if __name__ == '__main__':
    check()
