#!/usr/bin/env bash
set -euo pipefail
F1SIM_HOME=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$F1SIM_HOME"

bash bin/download_rabbitmq.sh
bash bin/setup_env.sh
sh bin/setup_wallet.sh -d "$F1SIM_HOME" -w "$F1SIM_HOME/Wallet.zip" -f
bash bin/setup_rabbitmq.sh
bash bin/setup_service.sh
if [[ ! -f f1store.yaml ]]; then
  cp f1store.yaml.template f1store.yaml
  chmod 600 f1store.yaml
fi
echo "Edit f1store.yaml (database/wallet/RabbitMQ credentials), then run bin/start.sh."
