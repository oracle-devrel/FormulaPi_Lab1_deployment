# Configure data ingestion

Estimated time: 15-30 minutes. Complete [Lab 1](../l1deploy/deploying.md) first.

The included UDP decoders support **F1 2021 and F1 2022** only. Configure the game to send the matching packet format to the VM public IP on UDP **20777**. The stack's `local_cidr_block` must match the game's public egress IP.

![Ingestion flow from the game through RabbitMQ and the database consumer into ADB and APEX](images/flow.png)

## Task 1: Install

Wait for Resource Manager Apply to finish successfully and for any other package installation to finish. SSH to the VM with your supplied key, then run:

```bash
cd /home/opc/FormulaPi_Lab1_deployment/l2dataingest/scripts
bash bin/install_di.sh
```

The stack has placed the ingestion source and `Wallet.zip` here. Installation uses Python 3.11, an isolated virtual environment and signed Team RabbitMQ repositories on Oracle Linux 8/9 x86_64. Enter a RabbitMQ username/password when prompted. The installer creates systemd units but leaves ingestion stopped until you configure it.

The installer configures a durable `PacketData` queue. Producer messages are persistent; the consumer acknowledges a message after successful forwarding and requeues failed writes.

## Task 2: Configure

Edit the generated `f1store.yaml` and set:

- `gamehost`: a stable unique simulator identifier, used as the leaderboard driver label.
- `devicename`, `version` (2021 or 2022) and `hometrack`.
- `rabbitmq.properties.rmqusername` and `rmqpassword`: the credentials entered during install.
- `oracledb.properties.dbusername`, `dbpassword`, `dburl`: the schema credentials and wallet TNS alias, for example `f1simdb_low`.
- `oracledb.properties.dbwalletpassword`: the password used to generate the wallet; the stack uses its database ADMIN password for this.
- Optional `leaderboard`, `registration` and `runningguide` URLs.

Set configuration permissions with `chmod 600 f1store.yaml`. The APEX workspace password can differ after its first-login change; ingestion continues to use the database schema password. The database adapter uses python-oracledb Thin mode and `Wallet/ewallet.pem`; no Instant Client is required. `f1env.sh` sets `TNS_ADMIN` to that directory. Old wallets without a PEM file must be regenerated from OCI.

## Task 3: Start and verify

```bash
bash bin/start.sh
sudo systemctl status f1sim-producer f1sim-consumer rabbitmq-server
sudo journalctl -u f1sim-producer -u f1sim-consumer -f
```

Drive a complete valid lap. Confirm LAPTIME records appear in the database and the corresponding track/year appears in APEX. Failed database forwarding leaves the message queued for retry. Delivery is at least once: a connection failure after a committed insert can produce duplicates; packet-level deduplication is not included.

To run the bundled synthetic end-to-end smoke replay from the VM, use `dev/bin/python test/smoke_replay.py 127.0.0.1 --version 2022`. It sends a session and a complete valid lap using the bundled packet layout. Match the version to `f1store.yaml`; the tool also supports 2021. Synthetic data is for validation, not real race results.

To replay trusted packet recordings, run `test/main.py` against the directory containing your recordings. A recording dataset is not bundled with the lab.

## Optional local administration UI

The Flask administration UI has no authentication and binds to **127.0.0.1:8080**. Start it with `sudo systemctl start f1sim-webserver`, then use an SSH tunnel from your computer:

```bash
ssh -L 8080:127.0.0.1:8080 -i ~/.ssh/yourkey opc@YOUR_VM_IP
```

Open `http://127.0.0.1:8080` locally. Do not expose the configuration/control UI on a public security rule. The main leaderboard is served separately by APEX.

For the optional 3D model viewer, run `dev/bin/python bin/install_visual_assets.py` on the VM. Large model binaries are excluded from the Resource Manager ZIP to stay within its upload limit; this utility downloads the original models from a pinned repository commit and checks their SHA-256 hashes.

## Optional edge device

On a supported 64-bit Linux edge device, copy this repository's `l2dataingest/scripts` directory and an OCI wallet. Install Python 3.11+ and a RabbitMQ build supported by your OS/architecture, then run these commands from the copied scripts directory:

```bash
bash bin/setup_env.sh
bash bin/setup_wallet.sh -d "$PWD" -w "$PWD/Wallet.zip"
bash bin/setup_rabbitmq.sh
bash bin/setup_service.sh
```

Configure `f1store.yaml` as above, then start the services with `bash bin/start.sh`. The automated RPM installer targets x86_64 Oracle Linux; it does not provision an ARM broker. Install and maintain the edge device OS separately from this cloud stack.

## Replace a wallet

Download a current wallet from the ADB instance. Stop the producer and consumer, replace `Wallet.zip`, run `bash bin/setup_wallet.sh -d "$PWD" -w "$PWD/Wallet.zip"`, update `dbwalletpassword` if the wallet password changed, and restart the services. Run these commands from the ingestion scripts directory.

Continue to [Lab 3: APEX](../l3apex/import-custom-apex-app.md).
