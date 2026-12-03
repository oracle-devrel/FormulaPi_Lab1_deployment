#!/usr/bin/env bash
set -euo pipefail
umask 077
INSTALL_HOME=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$INSTALL_HOME"

while getopts 'd:t:u:s:w:' flag; do
  case "$flag" in d) export TNS_ADMIN="$OPTARG";; t) TNS_PROFILE="$OPTARG";;
    u) DB_USER="$OPTARG";; s) DB_SCHEMA="$OPTARG";; w) APEX_WORKSPACE="$OPTARG";; *) exit 2;; esac
done
: "${TNS_ADMIN:?}" "${TNS_PROFILE:?}" "${DB_USER:?}" "${DB_SCHEMA:?}" "${APEX_WORKSPACE:?}" "${DB_PASSWORD:?}" "${ADMIN_PASSWORD:?}"
for identifier in "$DB_USER" "$DB_SCHEMA" "$APEX_WORKSPACE"; do
  [[ "$identifier" =~ ^[A-Za-z][A-Za-z0-9_]{0,29}$ ]] || { echo "Invalid identifier" >&2; exit 1; }
done
DB_USER=${DB_USER^^}; DB_SCHEMA=${DB_SCHEMA^^}; APEX_WORKSPACE=${APEX_WORKSPACE^^}
[[ "$DB_USER" == "$DB_SCHEMA" ]] || { echo "DB_USER and DB_SCHEMA must match" >&2; exit 1; }
# Reject SQL delimiters in credentials before interpolation into the SQL input.
for secret in "$ADMIN_PASSWORD" "$DB_PASSWORD"; do
  [[ "$secret" != *\"* && "$secret" != *\'* && "$secret" != *$'\n'* && "$secret" != *$'\r'* ]] || { echo "Passwords cannot contain quotes or newlines" >&2; exit 1; }
done
"$INSTALL_HOME/sqlcl/bin/sql" -S -L /NOLOG <<SQL
whenever oserror exit failure rollback
whenever sqlerror exit sql.sqlcode rollback
set define off echo off verify off
connect ADMIN/"${ADMIN_PASSWORD}"@${TNS_PROFILE}
declare
  n number;
begin
  select count(*) into n from dba_users where username = '${DB_USER}';
  if n = 0 then
    execute immediate 'create user ${DB_USER} identified by "${DB_PASSWORD}"';
  end if;
end;
/
grant DWROLE, CONNECT, RESOURCE, SODA_APP, CTXAPP, unlimited tablespace to ${DB_USER};
grant create view, create materialized view, create procedure to ${DB_USER};
declare
  n number;
begin
  select count(*) into n from apex_workspaces where workspace = '${APEX_WORKSPACE}';
  if n = 0 then
    apex_instance_admin.add_workspace(p_workspace => '${APEX_WORKSPACE}', p_primary_schema => '${DB_SCHEMA}');
  end if;
  apex_util.set_workspace(p_workspace => '${APEX_WORKSPACE}');
  if not apex_util.is_username_unique(p_username => '${DB_USER}') then
    null; -- Preserve the existing developer account and password.
  else
    apex_util.create_user(
      p_user_name => '${DB_USER}', p_web_password => '${DB_PASSWORD}',
      p_developer_privs => 'ADMIN:CREATE:DATA_LOADER:EDIT:HELP:MONITOR:SQL',
      p_email_address => '${DB_USER}@example.com', p_default_schema => '${DB_SCHEMA}',
      p_change_password_on_first_use => 'Y');
  end if;
end;
/
exit success
SQL
