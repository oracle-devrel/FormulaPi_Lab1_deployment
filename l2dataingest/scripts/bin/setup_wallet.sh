#!/usr/bin/env bash
set -euo pipefail
F1SIM_HOME=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$F1SIM_HOME"

while getopts 'd:w:f' flag; do
  case "$flag" in d) WALLET_INSTALL_DIR="$OPTARG";; w) WALLET_ZIPFILE="$OPTARG";; f) :;; *) exit 2;; esac
done
: "${WALLET_INSTALL_DIR:?}" "${WALLET_ZIPFILE:?}"
umask 077
mkdir -p "$WALLET_INSTALL_DIR/Wallet"
chmod 700 "$WALLET_INSTALL_DIR/Wallet"
unzip -oq "$WALLET_ZIPFILE" -d "$WALLET_INSTALL_DIR/Wallet"
[[ -f "$WALLET_INSTALL_DIR/Wallet/ewallet.pem" ]] || { echo "Download a current ADB wallet containing ewallet.pem for Thin mode" >&2; exit 1; }
