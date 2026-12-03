# Deploy the FormulaPi backend with OCI Resource Manager

Estimated time: 20-30 minutes, excluding cloud provisioning.

You need an OCI account with permission to create a VCN, compute instance and Autonomous AI Database in the target compartment. Compute may incur charges.

![Deployment architecture and network boundaries](images/architecture.png)

The VM is in a public subnet. ADB and its APEX service use managed public endpoints outside that VCN. The stack creates an internet gateway and an NSG for SSH and UDP ingestion.

## Task 1: Download the stack

Download [f1-simulator-tf.zip](terraform/f1-simulator-tf.zip) from the branch you intend to deploy. In OCI Console, open **Developer Services > Resource Manager > Stacks > Create stack** and upload the ZIP. Select Terraform **1.5.x** (CLI 1.5.7).

The ZIP contains the Terraform modules, database model and ingestion source. To rebuild it locally, run `python scripts/build_packages.py` from the repository root.

## Task 2: Configure infrastructure

Choose the compartment and an Oracle Linux **8 x86_64** image compatible with the selected compute shape. **VM.Standard.E4.Flex, 1 OCPU and 8 GB RAM** is the VM default; availability varies by region. Supply an SSH public key and the game's public source IPv4 CIDR, for example `203.0.113.10/32` with your real address substituted. The VM's OCPU metric is separate from database ECPUs.

The separate SSH CIDR must allow the Resource Manager worker to connect during installation. Its lab default is public SSH with key authentication; restrict it after deployment while allowing future provisioning jobs.

## Task 3: Configure the database

Use these database settings:

| Setting | Value |
| --- | --- |
| Database | Oracle Autonomous AI Database 26ai |
| Workload | Transaction Processing (`OLTP`) |
| Compute | 2 ECPUs |
| Storage | 20 GB |
| Always Free | Enabled by default |
| Compute/storage auto scaling | Disabled |
| Connections | Mutual TLS with a database wallet |

Always Free has fixed capacity, supports up to 30 database sessions and allows up to two instances per tenancy, subject to available quota. It must be provisioned in the tenancy's home region. If quota is unavailable, disable **Always Free** to provision the same 2-ECPU/20-GB starting capacity as a paid database, and review the estimated cost before applying. See [Oracle's Always Free documentation](https://docs.oracle.com/en-us/iaas/autonomous-database-serverless/doc/autonomous-always-free.html).

The stack sets `db_version = "26ai"`. Confirm that 26ai is available for the selected workload and region. GB storage takes precedence over the alternative TB input.

To use an existing 26ai Autonomous AI Database, disable **Create New Database** and select it. Supply its actual ADMIN password and the existing schema password if the schema is already present.

Set ADMIN and schema passwords that you can retain securely. Keep **DB_USER** and **DB_SCHEMA** equal (**SIMUSER** by default). Passwords must not contain SQL quotes or newlines. The APEX workspace defaults to **LIVELAPS**. Bootstrap creates missing accounts and preserves passwords for accounts that already exist.

## Task 4: Plan and apply

Run **Plan**, inspect proposed resources and costs, then run **Apply**. The bootstrap installs the database model and checks that its six tables and four model indexes exist with no invalid views, functions or procedures. JSON search indexes are created in the connected schema; the bootstrap recompiles dependencies after Liquibase finishes.

Use the output `apex_url` to open App Builder and `ssh_command` to connect to the VM. Replace the example private-key path in `ssh_command` with the private key matching the public key you supplied. Database passwords are sensitive and are not printed in job logs; use the values supplied when creating the stack. For local Terraform with generated passwords, use `terraform output -raw admin_credentials` or `terraform output -raw dbpassword` privately. Protect Terraform state and restrict access to stack/state downloads.

Database bootstrap uses pinned SQLcl **25.4.0.346.1855** and Java **17/21**; it installs a checksum-verified Temurin Java 21 build if needed. The model deploys through Liquibase with its recorded checksums.

The ingestion source is installed at `/home/opc/FormulaPi_Lab1_deployment/l2dataingest/scripts`, together with `Wallet.zip`. Continue with [Lab 2: Data Ingestion](../l2dataingest/data-ingestion.md), then [Lab 3: APEX](../l3apex/import-custom-apex-app.md). Local build and validation commands are in the [README](../README.md#build-and-validate).

## Optional: connect from Cloud Shell

```bash
export ADBID='ocid1.autonomousdatabase...'
read -r -s -p 'Wallet password: ' WPWD; printf '\n'
oci db autonomous-database generate-wallet --autonomous-database-id "$ADBID" --password "$WPWD" --file wallet.zip
unset WPWD
sql -cloudconfig wallet.zip simuser@yourdbname_low
```

Use a current SQLcl installation and keep the wallet private.

## Acknowledgements

Original authors: Stuart Coggins, Wojciech Pluta, Jason Lowe and the Oracle LiveLabs team.
