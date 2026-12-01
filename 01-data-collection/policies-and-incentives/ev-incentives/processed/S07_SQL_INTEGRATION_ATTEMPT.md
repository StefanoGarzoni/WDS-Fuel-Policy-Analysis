# S07 SQL Integration Attempts — ev-incentives

Date: 2026-11-29

## Attempted environment checks

1. sqlcmd client detected on host:
- C:\Program Files\SqlCmd\sqlcmd.exe

2. LocalDB connection test attempted:
- Server: (localdb)\\MSSQLLocalDB
- Result: failed
- Error summary: no named pipe instance matching MSSQLLOCALDB returned from host

3. SQL Server discovery attempted:
- Command: sqlcmd -L
- Result: no servers listed

## DDL prepared

- Program DDL: `01-data-collection/database/schema/043_incentive_programs.sql`
- Linked event DDL: `01-data-collection/database/schema/044_policy_events.sql`

## Superseding successful execution

- After the initial LocalDB/network discovery failed, the user supplied a reachable SQL Server connection for `DB_WTS1`.
- Schema creation and transactional source load then succeeded; the loader was rerun and preserved counts (1 program, 7 events, 1 snapshot).
- Current S07 evidence: `S07_SQL_INTEGRATION_EVIDENCE.json`.
- Current S08 validation and cross-dataset gate: `S08_INTEGRATION_VALIDATION.md`.

## Superseded 2026-12-01

Migrations 043/044 above reused numbers of existing files; they were replaced by 048-051. Current evidence: `S07_SQL_INTEGRATION_EVIDENCE.json`.
