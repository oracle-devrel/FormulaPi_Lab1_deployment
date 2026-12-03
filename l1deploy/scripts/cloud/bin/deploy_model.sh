#!/usr/bin/env bash
set -euo pipefail
umask 077
INSTALL_HOME=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$INSTALL_HOME"

while getopts 'd:t:u:f:' flag; do
  case "$flag" in d) export TNS_ADMIN="$OPTARG";; t) TNS_PROFILE="$OPTARG";;
    u) DB_USER="$OPTARG";; f) MODEL_FILE="$OPTARG";; *) exit 2;; esac
done
: "${TNS_ADMIN:?}" "${TNS_PROFILE:?}" "${DB_USER:?}" "${MODEL_FILE:?}" "${DB_PASSWORD:?}"
cd model
"$INSTALL_HOME/sqlcl/bin/sql" -S -L /NOLOG <<SQL
whenever oserror exit failure rollback
whenever sqlerror exit sql.sqlcode rollback
set define off echo off verify off
connect ${DB_USER}/"${DB_PASSWORD}"@${TNS_PROFILE}
lb update -changelog-file ${MODEL_FILE}

-- SQLcl creates its details view before the changelog tables exist.
-- Compile dependencies after Liquibase finishes, then check schema validity.
begin
  dbms_utility.compile_schema(schema => user, compile_all => false);
end;
/

declare
  n number;
begin
  select count(*) into n from user_tables where table_name in ('DEVICE','SESSION','LAPDATA','LAPTIME','MOTION','TELEMETRY');
  if n <> 6 then raise_application_error(-20001, 'Required lab tables are missing; inspect Liquibase output'); end if;
  select count(*) into n from user_indexes where index_name in ('SESSION_PK','IDX_MOTION_1','IDX_LAPDATA_1','IDX_TELEMETRY_1') and status = 'VALID' and (domidx_status is null or domidx_status = 'VALID') and (domidx_opstatus is null or domidx_opstatus = 'VALID');
  if n <> 4 then raise_application_error(-20003, 'Required model indexes are missing or invalid'); end if;
  select count(*) into n from user_objects where status = 'INVALID' and object_type in ('VIEW','FUNCTION','PROCEDURE');
  if n > 0 then raise_application_error(-20002, 'Invalid schema objects; inspect USER_ERRORS'); end if;
end;
/
exit success
SQL
