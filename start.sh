#!/usr/bin/env bash
# Einstieg ohne Installation. Nur die Hardwarebefehle benötigen Root-Rechte.
set -eu
cd -- "$(dirname -- "$0")"
command -v python3 >/dev/null || { echo "Python 3.11+ required"; exit 1; }
python3 -c 'import sys; sys.exit(sys.version_info < (3,11))' || { echo "Python 3.11+ required"; exit 1; }
exec python3 -B -E -s main.py "$@"
