#!/usr/bin/env bash
set -euo pipefail
F1SIM_HOME=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$F1SIM_HOME"

[[ -d /run/systemd/system ]] || { echo "systemd required; use bin/run_*.sh manually" >&2; exit 1; }
service_user=$(id -un)
# Use bash explicitly so SELinux can run scripts from the lab directory.
for service in producer consumer webserver; do
  sed -e "s|<F1SIM_HOME>|$F1SIM_HOME|g" -e "s|<USER>|$service_user|g" "bin/$service.service.template" > "bin/$service.service"
  sudo install -m 0644 "bin/$service.service" "/etc/systemd/system/f1sim-$service.service"
done
sudo systemctl daemon-reload
sudo systemctl enable f1sim-producer f1sim-consumer
echo "Services installed. Configure f1store.yaml before running bin/start.sh."
