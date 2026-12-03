#!/usr/bin/env bash
set -euo pipefail
umask 077
INSTALL_HOME=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$INSTALL_HOME"

# Noninteractive bootstrap: credentials are inherited from Terraform.
: "${ADMIN_PASSWORD:?Set ADMIN_PASSWORD}" "${DB_PASSWORD:?Set DB_PASSWORD}"
export ADMIN_PASSWORD DB_PASSWORD
while getopts 'd:z:t:u:s:w:' flag; do
  case "$flag" in
    d) WALLET_INSTALL_DIR="$OPTARG";; z) WALLET_ZIPFILE="$OPTARG";;
    t) TNS_PROFILE="$OPTARG";; u) DB_USER="$OPTARG";;
    s) DB_SCHEMA="$OPTARG";; w) APEX_WORKSPACE="$OPTARG";; *) exit 2;;
  esac
done
: "${WALLET_INSTALL_DIR:?}" "${WALLET_ZIPFILE:?}" "${TNS_PROFILE:?}" "${DB_USER:?}" "${DB_SCHEMA:?}" "${APEX_WORKSPACE:?}"
bash bin/download_sqlcl.sh
bash bin/setup_wallet.sh -z "$WALLET_ZIPFILE" -d "$WALLET_INSTALL_DIR"
WALLET_DIR="$WALLET_INSTALL_DIR/$(basename "$WALLET_ZIPFILE" .zip)"
mkdir -p log
bash bin/create_user.sh -t "$TNS_PROFILE" -d "$WALLET_DIR" -u "$DB_USER" -s "$DB_SCHEMA" -w "$APEX_WORKSPACE"
bash bin/deploy_model.sh -t "$TNS_PROFILE" -d "$WALLET_DIR" -u "$DB_USER" -f controller.xml
