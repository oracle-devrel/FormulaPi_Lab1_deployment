# Low-code eSports analytics with OCI and APEX

This lab deploys a complete telemetry path for F1 2021 and F1 2022: UDP packets enter an Oracle Linux VM, RabbitMQ buffers them, a Python consumer writes them to Autonomous AI Database 26ai, and Oracle APEX presents a lap leaderboard.

![Current FormulaPi deployment architecture](../l1deploy/images/architecture.png)

## Before you begin

- Use an existing OCI account, or start account registration from [Oracle Cloud Free Tier](https://www.oracle.com/cloud/free/). Follow the current registration prompts for your country.
- Choose your tenancy's home region if using Always Free ADB, and confirm that 26ai and Always Free quota are available there. Always Free ADB has a fixed 2-ECPU/20-GB shape; a paid database can use the same starting capacity. The compute VM is a separate chargeable resource.
- Use a compartment where you can create networking, compute and Autonomous AI Database resources. Have an SSH public key and your game's public egress IPv4 CIDR ready.
- Choose an Oracle Linux 8 x86_64 image compatible with VM.Standard.E4.Flex. The VM default is 1 OCPU and 8 GB RAM; this VM metric is separate from database ECPUs.
- Use an F1 game configured for the matching 2021 or 2022 UDP packet format. Send to the deployed VM's public IP, port 20777.
- Use APEX 26.2.1 or newer for the application. The workshop imports the application manually through App Builder.

For account and database limits, see [Always Free Autonomous AI Database](https://docs.oracle.com/en-us/iaas/autonomous-database-serverless/doc/autonomous-always-free.html).

## Complete the labs

1. [Lab 1: Deploy infrastructure and the database model](../l1deploy/deploying.md). Resource Manager uses Terraform 1.5.x, installs the model through SQLcl 25.4 and Liquibase, and places ingestion source and the wallet on the VM.
2. [Lab 2: Configure data ingestion](../l2dataingest/data-ingestion.md). Install RabbitMQ and the Python services, supply database/wallet credentials, and replay a valid lap.
3. [Lab 3: Import and configure APEX](../l3apex/import-custom-apex-app.md). Upload the APEXlang ZIP directly, sign in, select filters and verify desktop/mobile behavior.

For local builds and source checks, see the [repository README](../README.md#build-and-validate).

## Acknowledgements

Original authors: Stuart Coggins, Wojciech Pluta, Jason Lowe and the Oracle LiveLabs team.
