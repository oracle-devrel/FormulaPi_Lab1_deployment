#!/usr/bin/env python3
"""Operate the isolated FormulaPi validation stack from an OCI-configured shell.

State, credentials and downloads are stored privately under ~/.local/share,
never in this checkout. Run create/plan/status/logs/apply/outputs/wallet.
"""
import argparse
import base64
import json
import os
from pathlib import Path
import secrets
import string
import subprocess
import urllib.request

import oci

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = Path.home() / '.local/share/formulapi-lab-validation'


def write_private(path, value):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    descriptor = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, 'w') as file:
        json.dump(value, file, indent=2)
    path.chmod(0o600)


def password():
    return 'Aa7!' + ''.join(secrets.choice(string.ascii_letters + string.digits + '!_-') for _ in range(20))


def download(response, path):
    descriptor = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, 'wb') as file:
        for chunk in response.data.raw.stream(1024 * 1024, decode_content=True):
            file.write(chunk)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['create', 'plan', 'status', 'logs', 'apply', 'outputs', 'wallet', 'update'])
    parser.add_argument('--profile', help='OCI config profile; defaults to saved validation profile or OCI_CLI_PROFILE/DEFAULT')
    parser.add_argument('--tail', type=int, default=8000, help='Maximum job-log characters to display')
    parser.add_argument('--compartment-id')
    parser.add_argument('--image-id')
    parser.add_argument('--paid-db', action='store_true', help='Create a billable 2-ECPU/20-GB ADB instead of requesting free tier')
    args = parser.parse_args()
    os.umask(0o077)
    PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    state_path = PRIVATE / 'deployment.json'
    secret_path = PRIVATE / 'credentials.json'
    state = json.loads(state_path.read_text()) if state_path.exists() else {}
    credentials = json.loads(secret_path.read_text()) if secret_path.exists() else {}
    profile = args.profile or state.get('profile') or os.environ.get('OCI_CLI_PROFILE', 'DEFAULT')
    cfg = oci.config.from_file(profile_name=profile)
    rm = oci.resource_manager.ResourceManagerClient(cfg)

    def safe(text):
        for value in credentials.values():
            if isinstance(value, str) and value:
                text = text.replace(value, '[REDACTED]')
        return text

    if args.action == 'create':
        if state.get('stack_id'):
            print(json.dumps({'stack_id': state['stack_id'], 'message': 'Existing validation stack retained'}))
            return
        if not args.compartment_id or not args.image_id:
            parser.error('create requires --compartment-id and --image-id')
        existing = rm.list_stacks(compartment_id=args.compartment_id, display_name='FormulaPi Lab validation').data
        if existing:
            raise SystemExit('A matching stack already exists; inspect it before creating another')
        key = PRIVATE / 'id_ed25519'
        if not key.exists():
            subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(key), '-C', 'formulapi-validation'], check=True)
        if not credentials:
            credentials = {'admin_password': password(), 'schema_password': password()}
            write_private(secret_path, credentials)
        with urllib.request.urlopen('https://checkip.amazonaws.com', timeout=20) as response:
            source_ip = response.read().decode().strip()
        import ipaddress
        source_cidr = str(ipaddress.IPv4Address(source_ip)) + '/32'
        variables = dict(
            region=cfg['region'], tenancy_ocid=cfg['tenancy'],
            compartment_ocid=args.compartment_id, source_ocid=args.image_id,
            ssh_public_keys=Path(str(key) + '.pub').read_text().strip(),
            local_cidr_block=source_cidr, ssh_cidr_block='0.0.0.0/0',
            IS_FREE_TIER='true', ADB_NAME='f1labdb', db_version='26ai',
            DB_USER='SIMUSER', DB_SCHEMA='SIMUSER', APEX_WORKSPACE='LIVELAPS',
            ADMIN_PASSWORD=credentials['admin_password'], DB_PASSWORD=credentials['schema_password'],
            instance_display_name='FormulaPi validation ingestion', shape='VM.Standard.E4.Flex',
            instance_flex_ocpus='1', instance_flex_memory_in_gbs='8')
        if args.paid_db:
            variables.update(IS_FREE_TIER='false', autonomous_database_compute_model='ECPU',
                             autonomous_database_compute_count='2', autonomous_database_data_storage_size_in_gb='20')
        archive = ROOT / 'l1deploy/terraform/f1-simulator-tf.zip'
        stack = rm.create_stack(oci.resource_manager.models.CreateStackDetails(
            compartment_id=args.compartment_id, display_name='FormulaPi Lab validation',
            description='Isolated validation of the upgraded FormulaPi deployment and APEX application',
            terraform_version='1.5.x', variables=variables,
            config_source=oci.resource_manager.models.CreateZipUploadConfigSourceDetails(
                zip_file_base64_encoded=base64.b64encode(archive.read_bytes()).decode(), working_directory=''),
            freeform_tags={'project': 'FormulaPi', 'purpose': 'upgrade-validation'})).data
        state.update(stack_id=stack.id, compartment_id=args.compartment_id,
                     region=cfg['region'], profile=profile, database_name='f1labdb',
                     ssh_key=str(key), local_cidr_block=source_cidr)
        write_private(state_path, state)
        print(json.dumps({'stack_id': stack.id, 'state': stack.lifecycle_state,
                          'region': cfg['region'], 'local_cidr_block': source_cidr,
                          'private_directory': str(PRIVATE)}, indent=2))
        return
    if not state.get('stack_id'):
        raise SystemExit('Create the validation stack first')
    if args.action == 'update':
        archive = ROOT / 'l1deploy/terraform/f1-simulator-tf.zip'
        rm.update_stack(state['stack_id'], oci.resource_manager.models.UpdateStackDetails(
            config_source=oci.resource_manager.models.UpdateZipUploadConfigSourceDetails(
                zip_file_base64_encoded=base64.b64encode(archive.read_bytes()).decode(), working_directory='')))
        print('Updated validation stack configuration')
        return
    if args.action in ['plan', 'apply']:
        if args.action == 'plan':
            operation = oci.resource_manager.models.CreatePlanJobOperationDetails()
        else:
            plan = rm.get_job(state['plan_job_id']).data
            if plan.lifecycle_state != 'SUCCEEDED':
                raise SystemExit('Apply requires the validation plan to have succeeded')
            operation = oci.resource_manager.models.CreateApplyJobOperationDetails(
                execution_plan_strategy='FROM_PLAN_JOB_ID', execution_plan_job_id=plan.id)
        job = rm.create_job(oci.resource_manager.models.CreateJobDetails(
            stack_id=state['stack_id'], display_name='FormulaPi validation ' + args.action,
            job_operation_details=operation)).data
        state[args.action + '_job_id'] = job.id
        state['latest_job_id'] = job.id
        write_private(state_path, state)
        print(json.dumps({'job_id': job.id, 'operation': job.operation, 'state': job.lifecycle_state}))
        return
    if args.action in ['status', 'logs']:
        job = rm.get_job(state['latest_job_id']).data
        print(json.dumps({k: getattr(job, k) for k in ['id', 'operation', 'lifecycle_state', 'failure_details']}, default=str))
        if args.action == 'logs':
            logs = oci.util.to_dict(oci.pagination.list_call_get_all_results(rm.get_job_logs, job.id).data)
            write_private(PRIVATE / 'latest-job-logs.json', logs)
            rows = logs.get('entries', logs.get('items', [])) if isinstance(logs, dict) else logs
            print(safe('\n'.join(row.get('message', str(row)) for row in rows)[-args.tail:]))
        return
    if args.action == 'outputs':
        job_id = state.get('apply_job_id', state['latest_job_id'])
        path = PRIVATE / 'terraform.tfstate'
        download(rm.get_job_tf_state(job_id), path)
        tfstate = json.loads(path.read_text())
        outputs = tfstate.get('outputs', {})
        print(json.dumps({k: v['value'] for k, v in outputs.items() if not v.get('sensitive')}, indent=2))
        return
    if args.action == 'wallet':
        db = oci.database.DatabaseClient(cfg)
        rows = db.list_autonomous_databases(compartment_id=state['compartment_id']).data
        matches = [row for row in rows if row.db_name.lower() == state['database_name'] and row.lifecycle_state != 'TERMINATED']
        if len(matches) != 1:
            raise SystemExit('Expected one validation database')
        adb = matches[0]
        if adb.lifecycle_state != 'AVAILABLE':
            raise SystemExit('Validation database is not AVAILABLE: ' + adb.lifecycle_state)
        path = PRIVATE / 'wallet.zip'
        download(db.generate_autonomous_database_wallet(adb.id,
            oci.database.models.GenerateAutonomousDatabaseWalletDetails(
                password=credentials['admin_password'], generate_type='SINGLE')), path)
        import zipfile
        wallet = PRIVATE / 'wallet'
        wallet.mkdir(mode=0o700, exist_ok=True)
        with zipfile.ZipFile(path) as archive:
            archive.extractall(wallet)
        for member in wallet.iterdir():
            if member.is_file(): member.chmod(0o600)
        state['database_id'] = adb.id
        state['wallet_directory'] = str(wallet)
        write_private(state_path, state)
        print(json.dumps({'database_id': adb.id, 'wallet_directory': str(wallet),
                          'apex_url': adb.connection_urls.apex_url}, indent=2))


if __name__ == '__main__':
    main()
