#!/usr/bin/env bash
set -euo pipefail
umask 077
INSTALL_HOME=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$INSTALL_HOME"

while getopts 'd:z:' flag; do
  case "$flag" in d) WALLET_INSTALL_DIR="$OPTARG";; z) WALLET_ZIPFILE="$OPTARG";; *) exit 2;; esac
done
: "${WALLET_INSTALL_DIR:?}" "${WALLET_ZIPFILE:?}"
WALLET_DIR="$WALLET_INSTALL_DIR/$(basename "$WALLET_ZIPFILE" .zip)"
mkdir -p "$WALLET_DIR"
chmod 700 "$WALLET_DIR"
unzip -oq "$WALLET_ZIPFILE" -d "$WALLET_DIR"
WALLET_DIR=$(realpath "$WALLET_DIR")
printf 'WALLET_LOCATION = (SOURCE = (METHOD = file) (METHOD_DATA = (DIRECTORY=%s)))\nSSL_SERVER_DN_MATCH=yes\n' "$WALLET_DIR" > "$WALLET_DIR/sqlnet.ora"
