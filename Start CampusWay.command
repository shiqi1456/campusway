#!/bin/bash
ROOT="$(cd -- "$(dirname -- "$0")" && pwd)" || exit 1
exec /bin/bash "$ROOT/scripts/run_macos.sh" start "$@"
