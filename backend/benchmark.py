"""Run and save a reproducible Python workload without the HTTP/UI layer."""
import argparse
import json
from time import time_ns

from .config import ROOT
from .trials import run_trial


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--size', type=int, default=20)
    parser.add_argument('--updates', type=int, default=40)
    parser.add_argument('--seed', type=int, default=7)
    args = parser.parse_args()
    result = run_trial(args.seed, args.size, args.updates)
    directory = ROOT/'data/experiments'
    directory.mkdir(parents=True, exist_ok=True)
    file = directory/f'python-grid-{args.size}-seed-{args.seed}-{time_ns()}.json'
    file.write_text(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'file': str(file), 'correctnessPassed': result['correctnessPassed'],
                      'nodes': result['nodes'], 'updates': args.updates, 'summary': result['summary']}, indent=2))
    if not result['correctnessPassed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
