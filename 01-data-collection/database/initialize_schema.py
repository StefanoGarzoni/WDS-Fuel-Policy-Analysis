#!/usr/bin/env python3
"""Plan or initialize a NEW SQL Server 2022 WDS schema from immutable Git objects.
Schema only: never claims data load or a complete database build.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

PREFIX = '01-data-collection/database/schema/'
NAME = re.compile(r'WDS_build_[A-Za-z0-9_]{1,100}\Z')
GO = re.compile(r'^\s*GO\s*(?:--[^\n]*)?$', re.I)
UNSUPPORTED = re.compile(r'^\s*(?:GO\s+\d+\b|:|USE\s+|(?:DROP|ALTER|CREATE)\s+DATABASE\b)', re.I)


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args])


def split_batches(sql):
    # Current canonical migrations use standalone GO delimiters. This is not
    # a general T-SQL parser: SQLCMD directives, repeat counts and explicit
    # database-switching statements are rejected.
    out, buf = [], []
    for line in sql.splitlines():
        if GO.fullmatch(line):
            if '\n'.join(buf).strip():
                out.append('\n'.join(buf))
            buf = []
        elif UNSUPPORTED.match(line):
            raise ValueError('Unsupported migration directive: ' + line.strip())
        else:
            buf.append(line)
    if '\n'.join(buf).strip():
        out.append('\n'.join(buf))
    if not out:
        raise ValueError('Empty migration')
    return out


def plan(repo, ref):
    commit = git(repo, 'rev-parse', '--verify', ref+'^{commit}').decode().strip()
    entries = []
    for item in git(repo, 'ls-tree', '-r', '-z', commit, '--', PREFIX).split(b'\0'):
        if not item:
            continue
        meta, path = item.split(b'\t', 1)
        mode, kind, blob = meta.decode().split()
        path = path.decode('utf-8')
        # Only the root Git attributes file is metadata, not executable SQL.
        # Verify its original bytes too; reject every other unexpected artifact.
        if kind != 'blob' or mode not in ('100644', '100755'):
            raise ValueError('Unexpected schema object: '+path)
        if path != PREFIX+'.gitattributes' and not re.fullmatch(PREFIX+r'\d{3}_[A-Za-z0-9_]+\.sql', path):
            raise ValueError('Unexpected schema artifact: '+path)
        raw = git(repo, 'cat-file', 'blob', blob)
        if hashlib.sha1(('blob %d\0' % len(raw)).encode()+raw).hexdigest() != blob:
            raise ValueError('Git object mismatch: '+path)
        if path == PREFIX+'.gitattributes':
            continue
        batches = split_batches(raw.decode('utf-8-sig'))
        entries.append((dict(path=path, blob=blob, sha256=hashlib.sha256(raw).hexdigest(), batches=len(batches)), batches))
    entries.sort(key=lambda x:x[0]['path'])
    nums = [int(x[0]['path'][len(PREFIX):len(PREFIX)+3]) for x in entries]
    if not nums or nums != list(range(1,len(nums)+1)):
        raise ValueError('Missing/duplicate migration numbers')
    return commit, entries


def apply(entries, database, connection_string):
    if not NAME.fullmatch(database):
        raise ValueError('New database must be named WDS_build_<unique suffix>')
    import pyodbc
    conn = pyodbc.connect(connection_string, autocommit=True, timeout=15)
    try:
        cur = conn.cursor()
        if cur.execute('SELECT DB_NAME()').fetchone()[0] != 'master':
            raise ValueError('Admin connection must target master')
        version = cur.execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')), CONVERT(nvarchar(128),SERVERPROPERTY('ProductVersion'))").fetchone()
        if version[0] != 16:
            raise ValueError('SQL Server 2022 (major 16) required')
        if cur.execute('SELECT DB_ID(?)',database).fetchone()[0] is not None:
            raise ValueError('Refusing to modify an existing database')
        cur.execute('CREATE DATABASE ['+database+']')
        cur.execute('USE ['+database+']')
        conn.autocommit = False
        try:
            cur.execute('SET XACT_ABORT ON; SET NOCOUNT ON;')
            for info,batches in entries:
                for batch in batches:
                    cur.execute(batch)
                    while cur.nextset():
                        pass
                print('MIGRATION_EXECUTED',info['path'],flush=True)
            objects = [dict(name=r[0],type=r[1]) for r in cur.execute("SELECT name,type_desc FROM sys.objects WHERE schema_id=SCHEMA_ID('wds') AND type IN ('U','V') ORDER BY name")]
            if not {'data_sources','source_snapshots'} <= {r['name'] for r in objects}:
                raise ValueError('Shared provenance objects missing')
            invalid = cur.execute("SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1").fetchone()[0]
            if invalid:
                raise ValueError('Disabled or untrusted foreign keys')
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        return dict(database=database,server_version=version[1],objects=objects,untrusted_or_disabled_foreign_keys=invalid)
    finally:
        conn.close()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,required=True)
    p.add_argument('--ref',required=True)
    p.add_argument('--evidence',type=Path,required=True)
    p.add_argument('--apply',action='store_true')
    p.add_argument('--database')
    a=p.parse_args()
    if a.evidence.exists():
        raise FileExistsError(a.evidence)
    commit,entries=plan(a.repo,a.ref)
    result=dict(commit=commit,migrations=[i for i,_ in entries],migration_count=len(entries),batch_count=sum(i['batches'] for i,_ in entries),scope='schema only; no dataset facts loaded',status='PLAN_ONLY')
    if a.apply:
        if not a.database or not os.environ.get('WDS_SQLSERVER_ADMIN_CONNECTION'):
            p.error('--apply requires --database and WDS_SQLSERVER_ADMIN_CONNECTION')
        result.update(apply(entries,a.database,os.environ['WDS_SQLSERVER_ADMIN_CONNECTION']),status='SCHEMA_APPLIED')
    with a.evidence.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(result,f,indent=2); f.write('\n')
    print(result['status'],result['migration_count'],result['batch_count'])


if __name__=='__main__':
    main()
