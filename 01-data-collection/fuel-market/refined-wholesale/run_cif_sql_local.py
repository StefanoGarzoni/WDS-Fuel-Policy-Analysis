#!/usr/bin/env python3
"""Verify frozen real report rows on disposable local SQL Server 2022, no Actions.

Use --publish-source to archive the exact owner-supplied ZIP in a private GitHub Release.
The output is evidence, not an S09 certificate; independent review is required.
"""
import argparse, collections, csv, datetime as dt, gzip, hashlib, io, json, os, re, secrets, subprocess, time, zipfile
from decimal import Decimal
from pathlib import Path

REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis'
TAG='cif-med-original-handoff-20261124'
ARCHIVE_NAME='WDS_CIF_MED_SOURCE_HANDOFF.zip'
ARCHIVE_SHA='ce236d714fa0d67cfba20f9ceb2441bced85a74dade049cc093a8ec0056fbc9d'
SOURCE_IDS={'wholesale':'FUEL_MARKET__REFINED_WHOLESALE','margin':'FUEL_MARKET__RETAIL_MARGINS'}
SLUGS={'wholesale':'refined-wholesale','margin':'retail-margins'}
FUEL=Path('01-data-collection/fuel-market')
DDL=Path('01-data-collection/database/schema')
EXPORTS={'wholesale': (2718, '4f79950430b464e5816cfdef88857523766425d4a97a4b9d4e20662b55c17ce2'), 'margin': (1157, 'a231894fb397de413fe675aa2f57c201cf978ee4ebecdcb1ef410089fbe1b244')}
COLS=('observation_id','source_id','source_snapshot_sha256','dataset','series','product','market','service','frequency','period_start','period_end','unit','value','original_text','original_label','source_path','source_url','report_label','pdf_page','locator')
GROUP_COLS=('source_id','series','product','market','service','frequency','period_start','period_end','unit')
SHA=lambda b:hashlib.sha256(b).hexdigest()
def now():return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
def command(*args, env=None, check=True):
    p=subprocess.run(args,env=env,text=True,encoding='utf-8',errors='replace',capture_output=True)
    if check and p.returncode:raise RuntimeError(f'{args[0]} {args[1]} failed: {p.stderr.strip()}')
    return p

def preflight(root, archive):
    if SHA(archive.read_bytes())!=ARCHIVE_SHA:raise ValueError('Original handoff ZIP SHA mismatch')
    with zipfile.ZipFile(archive) as z:
        if z.testzip():raise ValueError('Original ZIP CRC failure')
        checks={p:h for h,p in (line.split('  ',1) for line in z.read('SHA256SUMS.txt').decode().splitlines())}
        if len(checks)!=46 or set(checks)!=set(z.namelist())-{'SHA256SUMS.txt'}:raise ValueError('Original ZIP inventory mismatch')
        if not all(SHA(z.read(p))==h for p,h in checks.items()):raise ValueError('Original ZIP internal SHA mismatch')
        manifest=json.loads(z.read('manifest.json'))
        originals={r['sha256']:r for r in manifest['files'] if r['kind']=='pdf'}
        if len(originals)!=38:raise ValueError('Unexpected source PDF count')
        for r in manifest['files']:
            data=z.read(r['relative_path'])
            if len(data)!=r['size_bytes'] or SHA(data)!=r['sha256']:raise ValueError('Manifest mismatch')
    rows=[]; hashes={}; seen=set()
    for kind,(count,expected) in EXPORTS.items():
        path=root/FUEL/SLUGS[kind]/'processed'/f'{kind}_observations.csv.gz'
        compressed=path.read_bytes(); raw=gzip.decompress(compressed)
        if SHA(raw)!=expected:raise ValueError(f'Normalized {kind} CSV SHA mismatch')
        rr=list(csv.DictReader(io.StringIO(raw.decode('utf8')))); hashes[kind]={'rows':len(rr),'csv_sha256':SHA(raw),'gzip_sha256':SHA(compressed)}
        if len(rr)!=count:raise ValueError('Unexpected CSV count')
        for r in rr:
            meta=originals.get(r['source_sha256'])
            if r['dataset']!=kind or not meta or (meta['relative_path'],meta['requested_url'],meta['link_label'])!=(r['source_path'],r['source_url'],r['report_label']):raise ValueError('CSV provenance mismatch')
            # Independent check of the original displayed decimal and stable observation key.
            if Decimal(r['original_text'].replace('.','').replace(',','.'))!=Decimal(r['value']):raise ValueError('Source number differs from normalized number')
            k=(r['source_sha256'],int(r['pdf_page']),r['locator'],r['series'],r['product'],r['market'],r['service'],r['period_start'],r['unit'])
            if SHA(json.dumps(k,ensure_ascii=False,separators=(',',':')).encode())!=r['observation_id'] or r['observation_id'] in seen:raise ValueError('Observation ID mismatch or duplicate')
            seen.add(r['observation_id']);r['source_id']=SOURCE_IDS[kind];r['source_snapshot_sha256']=r['source_sha256'];r['pdf_page']=int(r['pdf_page']);r['value']=Decimal(r['value']);r['period_start']=dt.date.fromisoformat(r['period_start']);r['period_end']=dt.date.fromisoformat(r['period_end']);rows.append(r)
    return rows,originals,hashes

def expected_views(rows):
    groups=collections.defaultdict(list);pairs=collections.defaultdict(dict)
    for r in rows:
        groups[tuple(r[c] for c in GROUP_COLS)].append(r['value'])
        if r['series'].startswith('MIMIT_'):
            family=r['series'].split('_')[1]
            k=(family,r['source_snapshot_sha256'],r['product'],r['period_start'],r['period_end'],r['frequency'],r['service'],r['unit'])
            if r['dataset'] in pairs[k]:raise ValueError('Ambiguous same-report component')
            pairs[k][r['dataset']]=r
    gg={k+(len(v),min(v),max(v),min(v) if min(v)==max(v) else None) for k,v in groups.items()}
    jj=set()
    for v in pairs.values():
        if set(v)=={'wholesale','margin'}:
            q,m=v['wholesale'],v['margin'];jj.add((q['observation_id'],m['observation_id'],q['source_snapshot_sha256'],q['product'],q['period_start'],q['period_end'],q['series'],m['series'],q['value'],m['value']))
    return gg,jj

def retain_source(archive,root):
    # Idempotent upload: never overwrite an existing asset or retag another vintage.
    p=command('gh','api',f'repos/{REPO}/releases/tags/{TAG}',check=False)
    if p.returncode:
        if '404' not in p.stderr:raise RuntimeError('Cannot read release: '+p.stderr.strip())
        target=command('git','-C',str(root),'rev-parse','HEAD').stdout.strip()
        command('gh','release','create',TAG,str(archive), '--repo',REPO,'--target',target,'--title','CIF MED original source handoff 2026-11-24','--notes','Immutable original academic source handoff. SHA-256: '+ARCHIVE_SHA)
    else:
        data=json.loads(p.stdout)
        if not any(a['name']==ARCHIVE_NAME for a in data['assets']):
            command('gh','release','upload',TAG,str(archive),'--repo',REPO)
    r=json.loads(command('gh','api',f'repos/{REPO}/releases/tags/{TAG}').stdout)
    assets=[a for a in r['assets'] if a['name']==ARCHIVE_NAME]
    if len(assets)!=1:raise ValueError('Release asset absent or ambiguous')
    a=assets[0]
    if a['size']!=archive.stat().st_size or a.get('digest')!='sha256:'+ARCHIVE_SHA or a.get('state')!='uploaded':raise ValueError('Release asset size or SHA-256 mismatch; do not overwrite')
    return {k:a[k] for k in ('id','name','size','digest','browser_download_url','state')}

def run_sql(root,rows,originals):
    import pyodbc
    if 'ODBC Driver 18 for SQL Server' not in pyodbc.drivers():raise RuntimeError('ODBC Driver 18 not installed')
    if command('docker','info','--format','{{.OSType}}').stdout.strip()!='linux':raise RuntimeError('Docker Desktop must use Linux containers')
    image='mcr.microsoft.com/mssql/server:2022-latest';name='wds-cif-'+secrets.token_hex(5);password='Wds!A9'+secrets.token_urlsafe(24)
    env=os.environ.copy();env['MSSQL_SA_PASSWORD']=password
    conn=None;admin=None
    try:
        p=command('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env,check=False)
        if p.returncode:raise RuntimeError('Docker start failed: '+p.stderr.replace(password,'[REDACTED]'))
        port=command('docker','port',name,'1433/tcp').stdout.strip().splitlines()[0].rsplit(':',1)[1]
        def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={password};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
        for attempt in range(60):
            try:admin=connect('master',True);break
            except pyodbc.Error:
                if attempt%10==0:print('Waiting for SQL Server readiness...',flush=True)
                time.sleep(2)
        if admin is None:raise RuntimeError('SQL Server readiness timeout; inspect Docker Desktop')
        major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone()
        if major!=16 or 'Developer' not in edition:raise ValueError('Expected SQL Server 2022 Developer')
        admin.cursor().execute('CREATE DATABASE WDS_CIF_TEST');admin.cursor().execute('ALTER DATABASE WDS_CIF_TEST SET RECOVERY SIMPLE');admin.close();admin=None
        conn=connect('WDS_CIF_TEST',False);cur=conn.cursor();cur.execute('SET NOCOUNT OFF')
        names=['001_provenance.sql','026_reported_fuel_market_observations.sql','027_reported_fuel_market_views.sql']
        for n in names:cur.execute((root/DDL/n).read_text(encoding='utf8'))
        for kind,sid in SOURCE_IDS.items():cur.execute('INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url) VALUES (?,?,?,?)',sid,'fuel-market',SLUGS[kind],'https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/relazione-trimestrale-carburanti')
        snaps={(r['source_id'],r['source_snapshot_sha256']) for r in rows}
        for sid,h in sorted(snaps):
            meta=originals[h];retrieved=dt.datetime.fromisoformat(meta['retrieved_at_utc']).replace(tzinfo=None)
            cur.execute('INSERT INTO wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at) VALUES (?,?,?,?,NULL)',sid,h,meta['relative_path'],retrieved)
        conn.commit();cols=','.join(f'[{c}]' for c in COLS);params=','.join('?' for _ in COLS)
        expected={tuple(r[c] for c in COLS) for r in rows}
        gg,jj=expected_views(rows)
        cur.execute(f'SELECT TOP(0) {cols} INTO #stage FROM wds.reported_fuel_market_observations')
        cur.executemany(f'INSERT INTO #stage ({cols}) VALUES ({params})',[tuple(r[c] for c in COLS) for r in rows]);conn.commit()
        if cur.execute('SELECT COUNT(*) FROM #stage').fetchone()[0]!=len(rows):raise ValueError('Staging count mismatch')
        def load():
            before=cur.execute('SELECT COUNT(*) FROM wds.reported_fuel_market_observations').fetchone()[0]
            cur.execute(f'INSERT INTO wds.reported_fuel_market_observations ({cols}) SELECT '+','.join('s.['+c+']' for c in COLS)+' FROM #stage s WHERE NOT EXISTS(SELECT 1 FROM wds.reported_fuel_market_observations t WHERE t.observation_id=s.observation_id)')
            after=cur.execute('SELECT COUNT(*) FROM wds.reported_fuel_market_observations').fetchone()[0];conn.commit();return after-before
        def verify():
            got=[tuple(x) for x in cur.execute(f'SELECT {cols} FROM wds.reported_fuel_market_observations').fetchall()]
            if len(got)!=len(rows) or set(got)!=expected:raise ValueError('Full original row/field comparison failed')
        first=load();verify();print(f'First SQL import: {first:,} rows, all fields match',flush=True)
        second=load();verify();print(f'Second SQL import: {second:,} new rows',flush=True)
        if first!=len(rows) or second!=0:raise ValueError('Idempotency failure')
        cur.execute('UPDATE wds.reported_fuel_market_observations SET value=value+0.01 WHERE observation_id=?',rows[0]['observation_id'])
        try:verify()
        except ValueError:detected=True
        else:detected=False
        conn.rollback();verify()
        if not detected:raise ValueError('Mutation not detected')
        gsql={tuple(x) for x in cur.execute('SELECT '+','.join(GROUP_COLS)+',evidence_count,minimum_reported_value,maximum_reported_value,agreed_value FROM wds.v_reported_fuel_market_series').fetchall()}
        jsql={tuple(x) for x in cur.execute('SELECT quote_id,margin_id,source_snapshot_sha256,product,period_start,period_end,quote_series,margin_series,cif_med_eur_l,gross_margin_eur_l FROM wds.v_mimit_report_components').fetchall()}
        if gsql!=gg or jsql!=jj:raise ValueError('Analytical group or same-report component join mismatch')
        matched=cur.execute('SELECT COUNT(*) FROM wds.reported_fuel_market_observations o JOIN wds.source_snapshots s ON o.source_id=s.source_id AND o.source_snapshot_sha256=s.snapshot_sha256 AND o.source_path=s.raw_file_path').fetchone()[0]
        if matched!=len(rows):raise ValueError('Source FK lineage mismatch')
        image_id=command('docker','inspect','--format','{{.Image}}',name).stdout.strip()
        return dict(sql_server_major_version=major,sql_server_version=version,sql_server_edition=edition,docker_image=image,docker_image_id=image_id,first_load_inserts=first,second_load_inserts=second,full_fields_compared_twice=True,mutation_detected_and_rolled_back=True,source_lineage_rows=matched,source_snapshots=len(snaps),series_group_rows=len(gsql),same_report_component_join_rows=len(jsql),ddl_sha256={n:SHA((root/DDL/n).read_bytes()) for n in names},per_dataset_rows=dict(collections.Counter(r['dataset'] for r in rows)),persistent_database=False)
    finally:
        if conn is not None:conn.close()
        if admin is not None:admin.close()
        command('docker','rm','-f',name,check=False)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archive',type=Path,default=Path.home()/ARCHIVE_NAME);p.add_argument('--out',type=Path,default=Path.home()/'WDS_CIF_MED_SQL_EVIDENCE.json');p.add_argument('--publish-source',action='store_true');p.add_argument('--preflight-only',action='store_true');p.add_argument('--repo-root',type=Path,default=Path(__file__).resolve().parents[3]);a=p.parse_args();root=a.repo_root.resolve();archive=a.archive.resolve()
    if not a.preflight_only and a.out.exists():p.error('Evidence output already exists; preserve it or use --out')
    rows,originals,hashes=preflight(root,archive);gg,jj=expected_views(rows)
    print(f'PREFLIGHT PASS: {len(rows):,} original printed rows, {len(gg):,} series groups, {len(jj):,} same-report component joins',flush=True)
    if a.preflight_only:return
    if a.publish_source:print('Retaining original ZIP in private GitHub Release...',flush=True);retained=retain_source(archive,root);print('Release SHA-256 PASS',flush=True)
    else:retained=None
    sql=run_sql(root,rows,originals)
    result=dict(stage='S07/S08 real original report SQL evidence; not S09',created_at_utc=now(),git_commit=command('git','-C',str(root),'rev-parse','HEAD').stdout.strip(),source_archive_sha256=ARCHIVE_SHA,source_release_asset=retained,exports=hashes,sql=sql)
    a.out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print('CIF_MED_SQL_PASS '+json.dumps(result,separators=(',',':')),flush=True);print('Evidence: '+str(a.out),flush=True)
if __name__=='__main__':main()
