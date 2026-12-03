#!/usr/bin/env bash
set -euo pipefail
umask 077
: "${INSTALL_HOME:?}" "${ASSET_DIR:?}" "${WALLET_DIR:?}" "${ADB_NAME:?}"
mkdir -p "$INSTALL_HOME"
INSTALL_HOME=$(realpath "$INSTALL_HOME")
WALLET_DIR=$(realpath "$WALLET_DIR")
# Resource Manager runs on Linux. Use installed Java 17/21, otherwise install
# the maintained Java 21 build into the private working directory.
JAVA_VERSION=$(java -version 2>&1 | head -n 1 | cut -d '"' -f 2 | cut -d '.' -f 1 || true)
if [[ "$JAVA_VERSION" != 17 && "$JAVA_VERSION" != 21 ]]; then
  bash scripts/install_java21.sh "$INSTALL_HOME/java"
  export JAVA_HOME="$INSTALL_HOME/java"
  export PATH="$JAVA_HOME/bin:$PATH"
fi
cp -R "$ASSET_DIR/." "$INSTALL_HOME/"
chmod +x "$INSTALL_HOME"/bin/*.sh
# Passwords stay in the inherited environment, outside command arguments.
bash "$INSTALL_HOME/bin/install.sh" -d "$INSTALL_HOME" -z "$WALLET_DIR/wallet.zip" -t "${ADB_NAME,,}_low" -u "$DB_USER" -s "$DB_SCHEMA" -w "$APEX_WORKSPACE"
