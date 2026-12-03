# FormulaPi Hands on Lab

[![License: UPL](https://img.shields.io/badge/license-UPL-green)](https://img.shields.io/badge/license-UPL-green)

## Introduction

Deploy a FormulaPi telemetry lab with OCI Resource Manager, stream F1 game packets through RabbitMQ into Oracle Autonomous AI Database 26ai, and explore lap times in an Oracle APEX leaderboard. The lab includes the database model, ingestion services and an APEXlang application package.

## FormulaPi kit lab structure

The hands-on lab will take you through the following steps:  
        ***Lab 1*** - Deploying Infrastructure with Resource Manager  
        ***Lab 2*** - Setting up the Data Ingestion Engine  
        ***Lab 3*** - Exploring Data in APEX  

## Getting Started

Check the [introduction and prerequisites](introduction/introduction.md), then follow [Lab 1](l1deploy/deploying.md), [Lab 2](l2dataingest/data-ingestion.md), and [Lab 3](l3apex/import-custom-apex-app.md).

The lab deploys Oracle Autonomous AI Database **26ai**, using the **Transaction Processing** workload, **2 ECPUs** and **20 GB** of storage. **Always Free** is selected by default; paid deployment uses the same starting capacity. The compute VM is provisioned separately and may incur charges.

The stack uses OCI Resource Manager Terraform **1.5.x** (CLI **1.5.7**), OCI provider **9.15.0**, Oracle Linux **8 x86_64**, Python **3.11**, Java **21** and SQLcl **25.4**. The APEX application is packaged in **APEXlang**, requires **26.2.1 or newer**, and includes Universal Theme **26.2**. Workshop participants import the APEXlang ZIP manually through **App Builder**. Maintainer automation testing uses **SQLcl 26.3.2 or newer with Java 21**. UDP decoders support **F1 2021 and F1 2022**.

## Architecture

![FormulaPi architecture: simulator UDP to a public-subnet ingestion VM, then mTLS to managed ADB 26ai and APEX](l1deploy/images/architecture.png)

The VM hosts the producer, durable RabbitMQ queue and database consumer. Autonomous AI Database and APEX are managed services outside the VM's VCN. The VCN uses an internet gateway; database connections use an mTLS wallet. Lab 3 imports the APEXlang ZIP separately from infrastructure provisioning.

### Prerequisites

* An OCI account with permission to create networking, compute and Autonomous AI Database resources
* Always Free database quota in your home region, or a paid database allocation
* An SSH public key and the simulator network's public egress IPv4 CIDR
* [Familiarity with the OCI console](https://docs.oracle.com/en-us/iaas/Content/GSG/Concepts/console.htm)

## Build and validate

From the repository root:

```bash
python -m pip install -r l2dataingest/scripts/requirements.txt
python -m unittest discover -s tests -v
python scripts/build_packages.py
python scripts/build_packages.py --check
terraform -chdir=l1deploy/terraform/f1-simulator-tf init -backend=false -input=false -lockfile=readonly
terraform -chdir=l1deploy/terraform/f1-simulator-tf fmt -check -recursive
terraform -chdir=l1deploy/terraform/f1-simulator-tf validate
```

The build produces the self-contained [Resource Manager stack](l1deploy/terraform/f1-simulator-tf.zip) and [APEXlang application ZIP](l3apex/files/APEXapps.zip). The maintained APEXlang source is `l3apex/apexlang`; upload its ZIP directly in App Builder as described in Lab 3. CI checks packaging, Python behavior, Bash syntax and Terraform configuration. Dependency ranges bound Python major versions; they are not a full dependency lock. Large optional 3D models are downloaded separately using the checksum-verifying utility described in Lab 2.

For live SQL validation, set `FORMULAPI_LIVE_TEST=1`, `DB_USER`, `DB_PASSWORD` and `DB_DSN`, plus `TNS_ADMIN` and `DB_WALLET_PASSWORD` for mTLS, then run the test suite against a test schema. The Oracle fixture test inserts isolated rows and rolls them back. Local SQLite formatting shims do not establish Oracle compatibility. Complete the end-to-end ingestion and APEX checks in Labs 2 and 3 on the target database.

### Maintainer automation testing

SQLcl application import is used only for automation testing; it is not a workshop step.

The optional `scripts/oci_validate.py` helper creates and inspects an isolated test stack using an OCI SDK profile; `--paid-db` selects a billable 2-ECPU/20-GB database. `scripts/oci_validate_database.py` checks its schema and imports/exports the maintained APEXlang application. Use `--sqlcl-home` for the SQLcl 26.3.2+ installation directory. Credentials, wallet, keys, state and logs stay outside the repository under `~/.local/share/formulapi-lab-validation` with restricted permissions.

For the APEXlang automation test, connect SQLcl 26.3.2+ as the parsing schema and use an unused application ID:

```sql
apex validate -input l3apex/files/APEXapps.zip
apex import -input l3apex/files/APEXapps.zip -id 120 -workspace LIVELAPS -schema SIMUSER
begin
  apex_application_admin.set_application_alias(
    p_application_id => 120,
    p_application_alias => 'LIVELAPS-120');
end;
/
commit;
```

Check the imported report, then remove only the disposable test application. The validation helper uses these commands. See [Oracle's APEXlang commands](https://docs.oracle.com/en/database/oracle/apex/26.2/apxdc/using-sqlcl-apexlang.html).

To refresh maintained source, export the accepted app in APEXlang through App Builder and copy the project contents into `l3apex/apexlang`, preserving `.apex/apexlang.json` and static assets. Retain the portable `deployments/default.json` settings and omit the live application's `sessionStateProtection.checksumSalt`. Match the Page Help filename to its `PAGE_HELP` alias (`p10011-page_help.apx`). Synchronize the readable query/CSS in `l3apex/application`, validate the project, and rebuild the ZIP. These are maintainer tasks.

## Documentation diagrams

The original architecture and ingestion PNGs are retained. The manual APEX import diagram is generated from `scripts/build_diagrams.py`, with an editable SVG beside its PNG. Check its freshness with `python scripts/build_diagrams.py --check`. To regenerate the APEX import SVG and PNG together:

```bash
python -m pip install resvg-py==0.5.0
python scripts/build_diagrams.py --png
```

## Automation

The active workflows validate the source and build release ZIPs. Previous organization-specific upstream workflows remain available in Git history.

## Contributing

This project is open source.  Please submit your contributions by forking this repository and submitting a pull request!  Oracle appreciates any contributions that are made by the open source community.

## License

Copyright (c) 2022 Oracle and/or its affiliates.

Licensed under the Universal Permissive License (UPL), Version 1.0.

See [LICENSE](LICENSE) for more details.

ORACLE AND ITS AFFILIATES DO NOT PROVIDE ANY WARRANTY WHATSOEVER, EXPRESS OR IMPLIED, FOR ANY SOFTWARE, MATERIAL OR CONTENT OF ANY KIND CONTAINED OR PRODUCED WITHIN THIS REPOSITORY, AND IN PARTICULAR SPECIFICALLY DISCLAIM ANY AND ALL IMPLIED WARRANTIES OF TITLE, NON-INFRINGEMENT, MERCHANTABILITY, AND FITNESS FOR A PARTICULAR PURPOSE.  FURTHERMORE, ORACLE AND ITS AFFILIATES DO NOT REPRESENT THAT ANY CUSTOMARY SECURITY REVIEW HAS BEEN PERFORMED WITH RESPECT TO ANY SOFTWARE, MATERIAL OR CONTENT CONTAINED OR PRODUCED WITHIN THIS REPOSITORY. IN ADDITION, AND WITHOUT LIMITING THE FOREGOING, THIRD PARTIES MAY HAVE POSTED SOFTWARE, MATERIAL OR CONTENT TO THIS REPOSITORY WITHOUT ANY REVIEW. USE AT YOUR OWN RISK.
