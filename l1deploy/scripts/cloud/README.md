# Database bootstrap assets

These files are bundled under `assets/cloud` in the Resource Manager stack ZIP. Rebuild the ZIP from the repository root with `python scripts/build_packages.py`.

The supported process is [Lab 1](../../deploying.md). Resource Manager runs `scripts/run_configuration.sh`, which copies these assets into a private working directory and invokes `bin/install.sh` with credentials inherited through the environment.

The bootstrap:

1. Obtains checksum-verified SQLcl 25.4.0.346.1855 and uses Java 17/21; Terraform installs Temurin Java 21 if needed.
2. Unpacks the mTLS wallet and connects to Autonomous AI Database 26ai.
3. Creates missing database/APEX accounts and workspace mappings while preserving existing account passwords.
4. Runs `model/controller.xml` through Liquibase. `current_indexes.xml` creates the four model indexes in the connected schema, including JSON search indexes.
5. Recompiles invalid dependencies with `DBMS_UTILITY.COMPILE_SCHEMA`, then verifies the six lab tables, all four indexes and the validity of views/functions/procedures.

The existing Liquibase changeSet IDs and recorded checksums are preserved. The model bootstrap is separate from the [APEXlang application import](../../../l3apex/import-custom-apex-app.md), which workshop participants perform manually through App Builder.

Keep wallets, credentials, logs and working directories out of source control. See the [README](../../../README.md#build-and-validate) for package checks and validation helpers.
