#!/usr/bin/env python3
"""Validate the isolated lab DB and import/export its APEX application.

Uses credentials and wallet already retrieved by oci_validate.py into the private
WSL validation directory. Never writes credentials into the repository.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import oracledb

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = Path.home() / '.local/share/formulapi-lab-validation'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['inspect', 'test', 'import-apex', 'export-apex'])
    parser.add_argument('--app-id', type=int, default=110)
    parser.add_argument('--sqlcl-home', type=Path, help='SQLcl home; APEXlang requires 26.3.2 or newer')
    args = parser.parse_args()
    os.umask(0o077)
    state = json.loads((PRIVATE / 'deployment.json').read_text())
    credentials = json.loads((PRIVATE / 'credentials.json').read_text())
    wallet = state['wallet_directory']
    dsn = state['database_name'].lower() + '_low'
    options = dict(user='SIMUSER', password=credentials['schema_password'], dsn=dsn,
                   config_dir=wallet, wallet_location=wallet,
                   wallet_password=credentials['admin_password'])
    if args.action == 'inspect':
        with oracledb.connect(**options) as connection, connection.cursor() as cursor:
            cursor.execute('select version_no from apex_release')
            print('APEX version:', cursor.fetchone()[0])
            cursor.execute("select table_name from user_tables where table_name in ('DEVICE','SESSION','LAPDATA','LAPTIME','MOTION','TELEMETRY') order by 1")
            print('Lab tables:', ', '.join(row[0] for row in cursor))
            cursor.execute("select object_name, object_type from user_objects where status='INVALID'")
            print('Invalid schema objects:', cursor.fetchall())
        return
    if args.action == 'test':
        env = os.environ.copy()
        env.update(FORMULAPI_LIVE_TEST='1', DB_USER='SIMUSER',
                   DB_PASSWORD=credentials['schema_password'], DB_DSN=dsn,
                   TNS_ADMIN=wallet, DB_WALLET_PASSWORD=credentials['admin_password'])
        subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', str(ROOT / 'tests'), '-p', 'test_oracle_live.py', '-v'], env=env, check=True)
        return
    if args.action == 'import-apex':
        tools = PRIVATE / 'tools'
        sqlcl_home = args.sqlcl_home or tools / 'sqlcl26/sqlcl'
        env = os.environ.copy()
        env.update(JAVA_HOME=str(tools / 'java'), TNS_ADMIN=wallet)
        env['PATH'] = str(tools / 'java/bin') + ':' + env['PATH']
        commands = [
            'whenever oserror exit failure rollback',
            'whenever sqlerror exit sql.sqlcode rollback',
            'set define off echo off verify off',
            'connect SIMUSER/"' + credentials['schema_password'] + '"@' + dsn]
        commands += ['apex import -input ' + str(ROOT / 'l3apex/files/APEXapps.zip')
            + ' -id ' + str(args.app_id) + ' -workspace LIVELAPS -schema SIMUSER',
            'begin',
            "  apex_application_admin.set_application_alias(p_application_id=>" + str(args.app_id)
            + ",p_application_alias=>'LIVELAPS-" + str(args.app_id) + "');",
            'end;', '/', 'commit;']
        script = '\n'.join(commands + ['exit success', ''])
        result = subprocess.run([str(sqlcl_home / 'bin/sql'), '-S', '-L', '-cloudconfig', str(PRIVATE / 'wallet.zip'), '/NOLOG'],
                                input=script, text=True, capture_output=True, env=env, timeout=600)
        log = result.stdout + result.stderr
        for value in credentials.values():
            log = log.replace(value, '[REDACTED]')
        (PRIVATE / 'apex-import.log').write_text(log)
        print(log[-10000:])
        if result.returncode or re.search(r'ORA-\d+|PLS-\d+|SP2-\d+|APEXlang Compile Errors', log) or 'Import successful' not in log:
            raise SystemExit('APEX import failed; see the private apex-import.log')
        if args.app_id == 110:
            state['apex_application_id'] = args.app_id
            (PRIVATE / 'deployment.json').write_text(json.dumps(state, indent=2))
        return
    if args.action == 'export-apex':
        from datetime import datetime, timezone
        tools = PRIVATE / 'tools'
        sqlcl_home = args.sqlcl_home or tools / 'sqlcl26/sqlcl'
        destination = PRIVATE / ('apexlang-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
        destination.mkdir(mode=0o700)
        env = os.environ.copy()
        env.update(JAVA_HOME=str(tools / 'java'), TNS_ADMIN=wallet)
        env['PATH'] = str(tools / 'java/bin') + ':' + env['PATH']
        script = '\n'.join(['whenever sqlerror exit sql.sqlcode rollback',
            'set define off echo off verify off',
            'connect SIMUSER/"' + credentials['schema_password'] + '"@' + dsn,
            'apex export -applicationid ' + str(args.app_id) + ' -exptype APEXLANG -skipExportDate -expOriginalIds -dir ' + str(destination),
            'exit success', ''])
        result = subprocess.run([str(sqlcl_home / 'bin/sql'), '-S', '-L', '-cloudconfig', str(PRIVATE / 'wallet.zip'), '/NOLOG'],
            input=script, text=True, capture_output=True, env=env, timeout=600)
        log = result.stdout + result.stderr
        for value in credentials.values():
            log = log.replace(value, '[REDACTED]')
        (PRIVATE / 'apexlang-export.log').write_text(log)
        if result.returncode or not list(destination.rglob('application.apx')):
            raise SystemExit('APEXlang export failed; see the private apexlang-export.log')
        print('Native APEXlang export saved privately:', destination)
        return


if __name__ == '__main__':
    main()
