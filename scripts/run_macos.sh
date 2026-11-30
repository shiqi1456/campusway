#!/bin/bash
# Invoked through /bin/bash so this helper does not require an executable bit.
set -u
PROJECT_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)" || exit 1
cd -- "$PROJECT_ROOT" || exit 1

fail() {
    printf '\nCampusWay could not %s.\n%s\n' "$MODE" "$1" >&2
    if [ -t 0 ]; then
        printf '\nPress Return to close this window. '
        read -r _
    fi
    exit 1
}

MODE="${1:-start}"
shift || true
case "$MODE" in
    start) SCRIPT="start_backend.py" ;;
    stop) SCRIPT="stop_backend.py" ;;
    *) fail "Unknown launcher action: $MODE" ;;
esac

PYTHON=""
# Finder has a limited PATH. Cover Homebrew on Apple Silicon and Intel as well
# as python.org's standard framework location. Prefer the tested Python 3.12.
for candidate in \
    "$PROJECT_ROOT/.venv-macos/bin/python" \
    python3.12 /opt/homebrew/bin/python3.12 /usr/local/bin/python3.12 \
    /Library/Frameworks/Python.framework/Versions/3.12/bin/python3 \
    python3.13 /opt/homebrew/bin/python3.13 /usr/local/bin/python3.13 \
    python3.14 /opt/homebrew/bin/python3.14 /usr/local/bin/python3.14 \
    python3.11 /opt/homebrew/bin/python3.11 /usr/local/bin/python3.11 \
    python3 /opt/homebrew/bin/python3 /usr/local/bin/python3
do
    if command -v "$candidate" >/dev/null 2>&1 && \
       "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1; then
        PYTHON="$candidate"
        break
    fi
done

[ -n "$PYTHON" ] || fail 'Install Python 3.12 for macOS from https://www.python.org/downloads/macos/ and try again. Python 3.11+ is required.'
printf 'CampusWay | %s\nProject: %s\nPython: %s\n\n' "$MODE" "$PROJECT_ROOT" "$PYTHON"
"$PYTHON" "$PROJECT_ROOT/scripts/$SCRIPT" "$@"
status=$?
[ "$status" -eq 0 ] || fail 'See the error above. Startup logs: data/runtime/backend-server.log'
