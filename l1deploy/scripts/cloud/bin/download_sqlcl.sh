#!/usr/bin/env bash
set -euo pipefail
umask 077
INSTALL_HOME=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$INSTALL_HOME"

if [[ ! -x sqlcl/bin/sql ]]; then
  mkdir -p dist
  curl --fail --location --retry 3 -o dist/sqlcl.zip https://download.oracle.com/otn_software/java/sqldeveloper/sqlcl-25.4.0.346.1855.zip
  echo "62e97f6d994b12e3693e156ec50291c29c801bbfae141fbb2f2aa2f178416001  dist/sqlcl.zip" | sha256sum -c -
  unzip -oq dist/sqlcl.zip
fi
