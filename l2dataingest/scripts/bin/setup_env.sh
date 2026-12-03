#!/usr/bin/env bash
set -euo pipefail
F1SIM_HOME=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$F1SIM_HOME"

PYTHON_BIN=${PYTHON_BIN:-python3.11}
"$PYTHON_BIN" -c 'import sys; assert sys.version_info >= (3, 11), "Python 3.11+ required"'
"$PYTHON_BIN" -m venv dev
dev/bin/python -m pip install --upgrade pip
dev/bin/python -m pip install -r requirements.txt
# Thin-mode python-oracledb uses the PEM wallet, without Instant Client.
printf 'export F1SIM_HOME=%q\nexport PYTHONPATH=%q/lib:%q/src:${PYTHONPATH:-}\nexport TNS_ADMIN=%q/Wallet\n' "$F1SIM_HOME" "$F1SIM_HOME" "$F1SIM_HOME" "$F1SIM_HOME" > f1env.sh
