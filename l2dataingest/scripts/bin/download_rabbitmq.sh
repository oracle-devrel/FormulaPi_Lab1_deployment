#!/usr/bin/env bash
set -euo pipefail
F1SIM_HOME=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$F1SIM_HOME"

[[ "$(uname -m)" == x86_64 ]] || { echo "Install RabbitMQ for your architecture from https://www.rabbitmq.com/docs/download, then run setup_env.sh and setup_rabbitmq.sh" >&2; exit 1; }
source /etc/os-release
case "${ID}:${VERSION_ID%%.*}" in ol:8|ol:9|rhel:8|rhel:9|rocky:8|rocky:9|almalinux:8|almalinux:9) el=${VERSION_ID%%.*};; *) echo "Use the RabbitMQ installation guide for this OS" >&2; exit 1;; esac
for key in rabbitmq-release-signing-key.asc cloudsmith.rabbitmq-erlang.E495BB49CC4BBE5B.key cloudsmith.rabbitmq-server.9F4587F226208342.key; do
  sudo rpm --import "https://github.com/rabbitmq/signing-keys/releases/download/3.0/$key"
done
# Generate four repositories: Erlang/server, each with native and noarch RPMs.
repo=$(mktemp)
trap 'rm -f "$repo"' EXIT
for component in erlang rabbitmq; do
  if [[ "$component" == erlang ]]; then key=cloudsmith.rabbitmq-erlang.E495BB49CC4BBE5B.key; else key=cloudsmith.rabbitmq-server.9F4587F226208342.key; fi
  for arch in x86_64 noarch; do
    cat >> "$repo" <<REPO
[formulapi-${component}-${arch}]
name=Team RabbitMQ ${component} EL${el} ${arch}
baseurl=https://yum1.rabbitmq.com/${component}/el/${el}/${arch}
        https://yum2.rabbitmq.com/${component}/el/${el}/${arch}
enabled=1
repo_gpgcheck=1
gpgcheck=1
sslverify=1
gpgkey=https://github.com/rabbitmq/signing-keys/releases/download/3.0/${key}
       https://github.com/rabbitmq/signing-keys/releases/download/3.0/rabbitmq-release-signing-key.asc
REPO
  done
done
sudo install -m 0644 "$repo" /etc/yum.repos.d/formulapi-rabbitmq.repo
sudo dnf install -y erlang rabbitmq-server
sudo systemctl enable --now rabbitmq-server
sudo rabbitmqctl await_startup
