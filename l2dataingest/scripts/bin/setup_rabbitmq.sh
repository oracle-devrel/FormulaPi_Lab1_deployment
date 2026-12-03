#!/usr/bin/env bash
set -euo pipefail
F1SIM_HOME=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$F1SIM_HOME"

read -r -p "RabbitMQ user: " RMQ_USER
read -r -s -p "RabbitMQ password: " RMQ_PASS
printf '\n'
export RMQ_USER RMQ_PASS
if sudo rabbitmqctl list_users --quiet | cut -f1 | grep -Fxq "$RMQ_USER"; then
  sudo rabbitmqctl change_password "$RMQ_USER" "$RMQ_PASS"
else
  sudo rabbitmqctl add_user "$RMQ_USER" "$RMQ_PASS"
fi
sudo rabbitmqctl set_user_tags "$RMQ_USER" administrator
sudo rabbitmqctl set_permissions -p / "$RMQ_USER" '.*' '.*' '.*'
sudo rabbitmq-plugins enable rabbitmq_management rabbitmq_mqtt rabbitmq_web_mqtt
# rabbitmqadmin v1 is no longer shipped by current management plugins.
# Declare topology through the local management HTTP API instead.
dev/bin/python - <<'PY'
import base64, json, os, time, urllib.request, urllib.error
credentials = base64.b64encode((os.environ['RMQ_USER'] + ':' + os.environ['RMQ_PASS']).encode()).decode()
def call(method, path, body):
    request = urllib.request.Request('http://127.0.0.1:15672/api/' + path,
        data=json.dumps(body).encode(), method=method,
        headers={'Authorization': 'Basic ' + credentials, 'Content-Type': 'application/json'})
    for attempt in range(30):
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return response.read()
        except (urllib.error.URLError, OSError):
            if attempt == 29: raise
            time.sleep(1)
call('PUT', 'queues/%2F/PacketData', {'durable': True, 'auto_delete': False, 'arguments': {}})
call('POST', 'bindings/%2F/e/amq.topic/q/PacketData', {'routing_key': '#', 'arguments': {}})
PY
