#!/usr/bin/env python3
"""B03D: Fiscal Policies & Incentives (8 v1 + 8 gap-recovery scopes, 15 source IDs) on the same persistent B03C instance.

Applies canonical migration 068 additively, runs the 16 certified policy loaders from pinned Git blobs twice (second
pass must change nothing), checks the exact census by table and source, runs the 19 policy validators with their exact
allowed-failure sets, and proves that every earlier scope is unchanged. The same block passed on a disposable full
schema: ../policies-and-incentives/integration/processed/POLICY_BLOCK_SQL_RUN.log.
"""
import argparse, hashlib, json, re, shutil, sys, time, types, zipfile
from pathlib import Path

DB='01-data-collection/database/'
P='01-data-collection/policies-and-incentives/'
AREF='47b0372e0b7a7c5b09d270a336394820ffbdd783'; ABLOB='aab765cb6dc9449ff0c98a41bb115709e1a055d3'
INITBLOB='cf101b04cfc0d400fb500d1ded709da22030ec4b'
MIG=('schema/068_incentive_utilization_reported.sql','e15048d3bb31e78f6bb48e2649d027115be833db')
NEWOBJ={('incentive_utilization_reported','U'),('incentive_utilization_reported_known_at','IF')}
PRIOR_TOTAL=6113542  # B03C census (63 tables), required before B03D
PRIOR_EVIDENCE='707550aa17acefe03552f41f0c9b98125ac5730272247731457df86d63764fee'
GUARD_BLOB='b3a9c116985bf94272c5f730e9e8e7a07becae48'
# Order matters: every v1 loader before any gap-recovery loader (cross-source checks need the v1 rows).
LOADERS=[
 ('ev-incentives/load_ev_incentives_sqlserver.sql','db8918ccc399676a71e89b62e0dd4df533782b3f'),
 ('ecobonus-bookings/load_ecobonus_bookings_sqlserver.sql','e14ae3bec94a3b1b68570ee1c35e4def3195eeff'),
 ('environmental-regulations/load_environmental_regulations_sqlserver.sql','00437675e97b5dfd987da6b88144af477fc9eef7'),
 ('local-emission-zones/load_local_emission_zones_sqlserver.sql','257944f97579f096036fd4214119b49e33dd9726'),
 ('ev-tax-benefits/load_ev_tax_benefits_sqlserver.sql','50464f6ffc98f4285d2698bcddfce56af40c3b0b'),
 ('eu-co2-standards/load_eu_co2_standards_sqlserver.sql','e48d73f42963529bcd6063c1948faadcc86a7e04'),
 ('afir-charging-mandates/load_afir_charging_mandates_sqlserver.sql','f8b9b294069949e0fdc89671eb93666cd109567f'),
 ('charging-grants/load_charging_grants_sqlserver.sql','af0ccd123b0d1ece5f32d4261bb32f12e932c999'),
 ('ev-incentives/gap-recovery/load_gap_recovery_sqlserver.sql','8f80a36bdfc6d36c4145a311917f9c33ccf31d25'),
 ('ecobonus-bookings/gap-recovery/load_gap_recovery_sqlserver.sql','a7a8560a1f995739992b8868dda1f051634f1db6'),
 ('environmental-regulations/gap-recovery/load_gap_recovery_sqlserver.sql','23cdd9f934d60051f538ec3bc850a89eab9c5ede'),
 ('local-emission-zones/gap-recovery/load_gap_recovery_sqlserver.sql','53607d8bcfe42974d463bfce1a78d4476e6e0028'),
 ('ev-tax-benefits/gap-recovery/load_gap_recovery_sqlserver.sql','8c82ff23ec5050e0c0f91121358e0b7344fba35f'),
 ('eu-co2-standards/gap-recovery/load_gap_recovery_sqlserver.sql','77ec6872f0599977e5018c81178aebef008b997e'),
 ('afir-charging-mandates/gap-recovery/load_gap_recovery_sqlserver.sql','60c4b835a7ae6c5623cc597bbf4fb3963cd64545'),
 ('charging-grants/gap-recovery/load_gap_recovery_sqlserver.sql','81412c86ff48c2bfb520757fc709d88f4ce8450b')]
# path, blob, exact set of checks allowed to fail with the whole block loaded (unfiltered single-dataset checks:
# EVI-020, ENV-017, AFIR-010, eu-co2-standards v1, absolute totals in two gap-recovery scripts).
VALIDATORS=[
 ('ecobonus-bookings/validate_ecobonus_bookings_s08.sql','b8ce66607af2592c13c9b6498492e05341705a13',()),
 ('local-emission-zones/validate_local_emission_zones_s08.sql','bcbefe91284a6f98e80da294a9c61e26c32b4b5c',()),
 ('ev-tax-benefits/validate_ev_tax_benefits_s08.sql','d4419016db1bb6b5e8789fbee365b8ab89635174',()),
 ('charging-grants/validate_charging_grants_s08.sql','f7b474bfa42a7ab6592ee181268baa5f7c72c7cb',()),
 ('ev-incentives/validate_ev_incentives_s08.sql','b7ede52d7e9adef4a65b394575440d16ba785cd6',('known_before_first_publication',)),
 ('environmental-regulations/validate_environmental_regulations_s08.sql','803d333c6f1d73a16f1a46a7aff19df93a37e10a',('no_obligation_attached_to_another_source','nothing_known_before_first_publication','shared_policy_events_sources_isolated')),
 ('afir-charging-mandates/validate_afir_charging_mandates_s08.sql','3bf099c6bf60364441838a557b4e2477f329b3e9',('no_obligation_attached_to_another_source',)),
 ('eu-co2-standards/validate_eu_co2_standards_s08.sql','2d277f5fdc5a0aa43707718cbf46ec2d0148043c',('no_target_attached_to_another_source_event',)),
 ('ev-incentives/gap-recovery/validate_ev_incentives_s08_source_filtered.sql','9c8611b1fadb55c6cbf447c144e80e24ff6e4e23',()),
 ('environmental-regulations/gap-recovery/validate_environmental_regulations_s08_source_filtered.sql','4be37317af845f43e14e57ccf350ef81594c7805',()),
 ('afir-charging-mandates/gap-recovery/validate_afir_charging_mandates_s08_source_filtered.sql','c767354d63287be46d30189c6387f584e87fe309',()),
 ('ev-incentives/gap-recovery/validate_gap_recovery.sql','32544688da039f74d362f3dc9213d4d0fc91960a',()),
 ('ecobonus-bookings/gap-recovery/validate_gap_recovery_s08.sql','1404b054aee266db0b79456ff7336fa66cf4e52f',()),
 ('environmental-regulations/gap-recovery/validate_gap_recovery.sql','49101653d30b560af5df409f403bec8dec3d421d',('v1_and_ev_incentives_counts_unchanged',)),
 ('local-emission-zones/gap-recovery/validate_gap_recovery.sql','c4cf2b06b6c1886e5d15711d9ea681047558eaea',()),
 ('ev-tax-benefits/gap-recovery/validate_gap_recovery.sql','686535d45f461d1537b5ceb4bddfa6f18fa01d96',()),
 ('eu-co2-standards/gap-recovery/validate_gap_recovery.sql','ed9c530ad401cdea9ac3882da7a4ae659ffd3686',()),
 ('afir-charging-mandates/gap-recovery/validate_gap_recovery.sql','3bdec2c036133b4ef1d882211a23cbe77feaf355',('v1_and_other_sources_counts_unchanged',)),
 ('charging-grants/gap-recovery/validate_gap_recovery.sql','622666c9547b4f52ee0311ce834b3fb2072c819e',())]
# Measured on the disposable full schema (POLICY_BLOCK_SQL_RUN.log); keys are (table, source suffix).
EXPECT={('access_restriction_conditions','LOCAL_EMISSION_ZONES'):23,('access_restriction_conditions','LOCAL_EMISSION_ZONES_GAP_RECOVERY'):6,('access_restriction_zone_municipalities','LOCAL_EMISSION_ZONES'):560,('access_restrictions','LOCAL_EMISSION_ZONES'):67,('access_restrictions','LOCAL_EMISSION_ZONES_GAP_RECOVERY'):19,('charging_obligations','AFIR_CHARGING_MANDATES'):87,('charging_obligations','AFIR_CHARGING_MANDATES_GAP_RECOVERY'):4,('data_sources','AFIR_CHARGING_MANDATES'):1,('data_sources','AFIR_CHARGING_MANDATES_GAP_RECOVERY'):1,('data_sources','CHARGING_GRANTS'):1,('data_sources','CHARGING_GRANTS_GAP_RECOVERY'):1,('data_sources','ECOBONUS_BOOKINGS'):1,('data_sources','ENVIRONMENTAL_REGULATIONS'):1,('data_sources','ENVIRONMENTAL_REGULATIONS_GAP_RECOVERY'):1,('data_sources','EU_CO2_STANDARDS'):1,('data_sources','EU_CO2_STANDARDS_GAP_RECOVERY'):1,('data_sources','EV_INCENTIVES'):1,('data_sources','EV_INCENTIVES_GAP_RECOVERY'):1,('data_sources','EV_TAX_BENEFITS'):1,('data_sources','EV_TAX_BENEFITS_GAP_RECOVERY'):1,('data_sources','LOCAL_EMISSION_ZONES'):1,('data_sources','LOCAL_EMISSION_ZONES_GAP_RECOVERY'):1,('fleet_co2_targets','EU_CO2_STANDARDS'):27,('fleet_co2_targets','EU_CO2_STANDARDS_GAP_RECOVERY'):28,('incentive_application_windows','CHARGING_GRANTS'):16,('incentive_application_windows','CHARGING_GRANTS_GAP_RECOVERY'):1,('incentive_funding','CHARGING_GRANTS'):49,('incentive_funding','CHARGING_GRANTS_GAP_RECOVERY'):57,('incentive_funding','EV_INCENTIVES'):110,('incentive_funding','EV_INCENTIVES_GAP_RECOVERY'):9,('incentive_grant_terms','CHARGING_GRANTS'):19,('incentive_grant_terms','CHARGING_GRANTS_GAP_RECOVERY'):1,('incentive_grant_terms','EV_INCENTIVES'):171,('incentive_grant_terms','EV_INCENTIVES_GAP_RECOVERY'):18,('incentive_programs','CHARGING_GRANTS'):4,('incentive_programs','CHARGING_GRANTS_GAP_RECOVERY'):1,('incentive_programs','EV_INCENTIVES'):1,('incentive_programs','EV_INCENTIVES_GAP_RECOVERY'):1,('incentive_utilization','ECOBONUS_BOOKINGS'):79,('incentive_utilization_reported','ECOBONUS_BOOKINGS'):34,('policy_benefits','EV_TAX_BENEFITS'):22,('policy_benefits','EV_TAX_BENEFITS_GAP_RECOVERY'):2,('policy_events','AFIR_CHARGING_MANDATES'):17,('policy_events','AFIR_CHARGING_MANDATES_GAP_RECOVERY'):1,('policy_events','CHARGING_GRANTS'):63,('policy_events','CHARGING_GRANTS_GAP_RECOVERY'):2,('policy_events','ENVIRONMENTAL_REGULATIONS'):35,('policy_events','ENVIRONMENTAL_REGULATIONS_GAP_RECOVERY'):14,('policy_events','EU_CO2_STANDARDS'):23,('policy_events','EU_CO2_STANDARDS_GAP_RECOVERY'):10,('policy_events','EV_INCENTIVES'):28,('policy_events','EV_INCENTIVES_GAP_RECOVERY'):4,('policy_events','EV_TAX_BENEFITS'):12,('policy_events','EV_TAX_BENEFITS_GAP_RECOVERY'):2,('source_snapshots','AFIR_CHARGING_MANDATES'):23,('source_snapshots','AFIR_CHARGING_MANDATES_GAP_RECOVERY'):1,('source_snapshots','CHARGING_GRANTS'):68,('source_snapshots','CHARGING_GRANTS_GAP_RECOVERY'):2,('source_snapshots','ECOBONUS_BOOKINGS'):6,('source_snapshots','ENVIRONMENTAL_REGULATIONS'):43,('source_snapshots','ENVIRONMENTAL_REGULATIONS_GAP_RECOVERY'):17,('source_snapshots','EU_CO2_STANDARDS'):24,('source_snapshots','EU_CO2_STANDARDS_GAP_RECOVERY'):12,('source_snapshots','EV_INCENTIVES'):29,('source_snapshots','EV_INCENTIVES_GAP_RECOVERY'):5,('source_snapshots','EV_TAX_BENEFITS'):25,('source_snapshots','EV_TAX_BENEFITS_GAP_RECOVERY'):4,('source_snapshots','LOCAL_EMISSION_ZONES'):7,('source_snapshots','LOCAL_EMISSION_ZONES_GAP_RECOVERY'):2,('vehicle_regulation_obligations','ENVIRONMENTAL_REGULATIONS'):65,('vehicle_regulation_obligations','ENVIRONMENTAL_REGULATIONS_GAP_RECOVERY'):33}
PFX='POLICIES_AND_INCENTIVES__'
ADD_TOTAL=2008

def req(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def blob_id(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()

def load_helper(repo,ref,path,pin):
    import subprocess
    raw=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',ref+':'+path]);req(blob_id(raw)==pin,'helper blob '+path)
    m=types.ModuleType(Path(path).stem);exec(compile(raw,path,'exec'),m.__dict__);return m

def pinned(a,repo,ref,path,pin):
    # Read from Git, never from the working copy: CRLF checkouts would change the bytes.
    raw=a.git(repo,'cat-file','blob',ref+':'+path);req(blob_id(raw)==pin,'pinned blob '+path);return raw.decode('utf-8-sig')

def drain(cur,sql,rows=None):
    """Execute one batch; append every row of every result set to rows. SQL errors propagate after the rows read so far."""
    rows=[] if rows is None else rows;cur.execute(sql)
    while True:
        if cur.description: rows+= [tuple(r) for r in cur.fetchall()]
        if not cur.nextset(): return rows

def failed_checks(rows):
    return tuple(sorted({str(r[0]) for r in rows if r and isinstance(r[-1],str) and r[-1].strip()=='FAIL'}))

def prior_c(a,path):
    raw=Path(path).read_bytes();req(sha(raw)==PRIOR_EVIDENCE,'exact certified B03C R2 evidence required')
    with zipfile.ZipFile(path) as z:
        req(z.testzip() is None,'B03C evidence CRC');s=json.loads(z.read('summary.json'));x=json.loads(z.read('final_census.json'))
    req(s['status']=='PASS' and all(v=='PASS' for k,v in s['gates'].items() if k!='error') and x['counts']==x['expected'] and len(x['counts'])==63 and sum(x['counts'].values())==PRIOR_TOTAL,'B03C certified census')
    return x['counts'],sha(raw)

def census(c):
    tables=[r[0] for r in c.execute("SELECT t.name FROM sys.tables t WHERE t.schema_id=SCHEMA_ID('wds') AND EXISTS (SELECT 1 FROM sys.columns k WHERE k.object_id=t.object_id AND k.name='source_id') ORDER BY t.name").fetchall()]
    out={}
    for t in tables:
        req(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',t),'unsafe table')
        for sid,n in c.execute('SELECT source_id,COUNT_BIG(*) FROM [wds].['+t+"] WHERE source_id LIKE 'POLICIES[_]AND[_]INCENTIVES[_][_]%' GROUP BY source_id").fetchall():
            out[(t,sid[len(PFX):])]=n
    return out

def totals(c,tables):
    return {t:c.execute('SELECT COUNT_BIG(*) FROM [wds].['+t+']').fetchone()[0] for t in sorted(tables)}

def schema_snapshot(a,c):
    q={'objects':"SELECT name,type FROM sys.objects WHERE schema_id=SCHEMA_ID('wds') AND type IN ('U','V','FN','IF','TF','P') ORDER BY name",
       'modules':"SELECT o.name,m.definition FROM sys.sql_modules m JOIN sys.objects o ON o.object_id=m.object_id WHERE o.schema_id=SCHEMA_ID('wds') ORDER BY o.name",
       'columns':"SELECT o.name,c.column_id,c.name AS col,TYPE_NAME(c.user_type_id) AS t,c.max_length,c.precision,c.scale,c.is_nullable,c.is_identity,c.is_computed,c.collation_name FROM sys.columns c JOIN sys.objects o ON o.object_id=c.object_id WHERE o.schema_id=SCHEMA_ID('wds') AND o.type IN ('U','V') ORDER BY o.name,c.column_id",
       'keys':"SELECT OBJECT_NAME(i.object_id) AS table_name,i.name,i.is_unique,i.is_primary_key,i.is_unique_constraint,i.is_disabled,i.filter_definition,c.name AS column_name,ic.key_ordinal,ic.is_included_column FROM sys.indexes i JOIN sys.index_columns ic ON i.object_id=ic.object_id AND i.index_id=ic.index_id JOIN sys.columns c ON c.object_id=ic.object_id AND c.column_id=ic.column_id WHERE OBJECT_SCHEMA_NAME(i.object_id)='wds' ORDER BY table_name,i.name,ic.index_column_id",
       'checks':"SELECT OBJECT_NAME(parent_object_id) AS table_name,name,is_disabled,is_not_trusted,definition FROM sys.check_constraints WHERE OBJECT_SCHEMA_NAME(parent_object_id)='wds' ORDER BY table_name,name",
       'foreign_keys':"SELECT OBJECT_NAME(parent_object_id) AS table_name,name,OBJECT_NAME(referenced_object_id) AS referenced_table,is_disabled,is_not_trusted FROM sys.foreign_keys WHERE OBJECT_SCHEMA_NAME(parent_object_id)='wds' ORDER BY table_name,name",
       'foreign_key_columns':"SELECT OBJECT_NAME(f.parent_object_id) AS table_name,OBJECT_NAME(f.constraint_object_id) AS constraint_name,f.constraint_column_id,COL_NAME(f.parent_object_id,f.parent_column_id) AS parent_column,OBJECT_NAME(f.referenced_object_id) AS referenced_table,COL_NAME(f.referenced_object_id,f.referenced_column_id) AS referenced_column FROM sys.foreign_key_columns f WHERE OBJECT_SCHEMA_NAME(f.parent_object_id)='wds' ORDER BY table_name,constraint_name,f.constraint_column_id",
       'untrusted':"SELECT (SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1)+(SELECT COUNT(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1) AS n"}
    return {k:json.loads(json.dumps(a.qrows(c,v),default=str)) for k,v in q.items()}

def without_new(snap):
    names={n for n,_ in NEWOBJ}
    return {k:[r for r in v if r.get('name') not in names and r.get('table_name') not in names] for k,v in snap.items()}

def fingerprint(c,table,policy=False):
    cols=[r[0] for r in c.execute("SELECT name FROM sys.columns WHERE object_id=OBJECT_ID('wds.'+?) ORDER BY column_id",table).fetchall()]
    h=hashlib.sha256()
    predicate='LIKE' if policy else 'NOT LIKE'
    for row in c.execute('SELECT '+','.join('['+x+']' for x in cols)+' FROM [wds].['+table+"] WHERE source_id "+predicate+" 'POLICIES[_]AND[_]INCENTIVES[_][_]%' ORDER BY "+','.join('['+x+']' for x in cols)):
        h.update((json.dumps(list(row),default=str,ensure_ascii=False,separators=(',',':'))+'\n').encode())
    return h.hexdigest()

def self_test():
    req(len(LOADERS)==16 and len({p for p,_ in LOADERS})==16 and len(VALIDATORS)==19,'pin census')
    req(all(re.fullmatch(r'[0-9a-f]{40}',b) for _,b in LOADERS+[(p,b) for p,b,_ in VALIDATORS]+[MIG]),'blob format')
    req(LOADERS.index(next(x for x in LOADERS if 'gap-recovery' in x[0]))==8 and all('gap-recovery' not in p for p,_ in LOADERS[:8]),'v1 before gap recovery')
    req(sum(EXPECT.values())==ADD_TOTAL and len(EXPECT)==71 and len({s for t,s in EXPECT if t=='data_sources'})==15,'expected census')
    req(EXPECT[('incentive_utilization_reported','ECOBONUS_BOOKINGS')]==34,'068 table census')
    req(failed_checks([('a','PASS'),('b','FAIL'),('c',1,1,'FAIL'),('x',)])==('b','c') and failed_checks([])==(),'FAIL parser')
    class Cur:
        def __init__(s,sets):s.sets=sets;s.i=0
        def execute(s,q):s.description=1 if s.sets[0] is not None else None;return s
        def fetchall(s):return s.sets[s.i]
        def nextset(s):
            s.i+=1
            if s.i>=len(s.sets):return False
            if s.sets[s.i]=='ERR':raise RuntimeError('THROW')
            s.description=1 if s.sets[s.i] is not None else None;return True
    req(drain(Cur([[('a','PASS')],None,[('b','FAIL')]]),'x')==[('a','PASS'),('b','FAIL')],'drain fixture')
    kept=[]
    try:drain(Cur([[('b','FAIL')],'ERR']),'x',kept)
    except RuntimeError:pass
    else:raise AssertionError('error swallowed')
    req(kept==[('b','FAIL')],'rows before THROW kept')
    snap={'objects':[{'name':'t','type':'U'},{'name':'incentive_utilization_reported','type':'U'}],'modules':[]}
    req(without_new(snap)=={'objects':[{'name':'t','type':'U'}],'modules':[]},'schema delta fixture')
    print('B03D_SELF_TEST_PASS',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('repo','cache','b02','b03c','out'):p.add_argument('--'+n,type=Path)
    p.add_argument('--ref',help='commit holding every pinned blob');p.add_argument('--self-test',action='store_true');q=p.parse_args();self_test()
    if q.self_test:return
    req(all((q.repo,q.cache,q.b02,q.b03c,q.out,q.ref)) and not q.out.exists(),'fresh out and exact inputs');q.out.mkdir(parents=True)
    lock=q.cache/'b03_lock';locked=False;pwd=None;status={}
    try:
        import pyodbc
        pyodbc.pooling=False  # fresh physical SQL session for each pinned script
        req(sys.version_info[:2]==(3,11) and pyodbc.version=='5.5.0','dependency versions')
        a=load_helper(q.repo,AREF,DB+'build_integrated_a.py',ABLOB);init=load_helper(q.repo,AREF,DB+'initialize_schema.py',INITBLOB)
        lock.mkdir();locked=True
        guard=load_helper(q.repo,q.ref,DB+'b03d_preflight.py',GUARD_BLOB);guard.self_test()
        e,_,ga=a.load_evidence(q.b02);prior,prior_sha=prior_c(a,q.b03c);st=a.read(q.cache/'b03_instance.json')
        with zipfile.ZipFile(q.b03c) as z:req(st==json.loads(z.read('instance.json')),'B03C instance identity mismatch')
        req(guard.PRIOR_SHA==PRIOR_EVIDENCE,'guard B03C pin')
        mig=pinned(a,q.repo,q.ref,DB+MIG[0],MIG[1]);loaders=[(x,pinned(a,q.repo,q.ref,P+x,b)) for x,b in LOADERS];validators=[(x,pinned(a,q.repo,q.ref,P+x,b),allow) for x,b,allow in VALIDATORS]
        a.put(q.out/'inputs.json',{'ref':q.ref,'b03c_evidence_sha256':prior_sha,'migration':MIG,'loaders':LOADERS,'validators':[[x,b,list(al)] for x,b,al in VALIDATORS],'downloads':0})
        refs=guard.audit_policy(a,q.repo,q.ref,ga,loaders,q.out);status['originals']='PASS'
        actual,port,pwd=a.instance(q.cache,e);req(actual==st,'persistent instance changed')
        def connect(auto=True):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={st["database"]};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes;',autocommit=auto,timeout=10)
        con=connect()
        try:
            c=con.cursor();v=c.execute("SELECT DB_NAME(),CONVERT(nvarchar(128),SERVERPROPERTY('ProductVersion'))").fetchone();req(tuple(v)==(st['database'],e['server_version']),'instance database/version')
            req(totals(c,prior)==prior,'B03C census changed before B03D');req(census(c)=={},'policy rows already present')
            have={(r[0],r[1].strip()) for r in c.execute("SELECT name,type FROM sys.objects WHERE schema_id=SCHEMA_ID('wds') AND name LIKE 'incentive[_]utilization[_]reported%'").fetchall()}
            req(have==set(),'068 objects already present: restore the B03C state first')
            a.schema_check(c,e);before=schema_snapshot(a,c);fp={t:fingerprint(c,t) for t in ('data_sources','source_snapshots','policy_events')}
            guard.checkpoint(a,c,st,q.cache,q.out,drain);status['checkpoint']='PASS'
        finally:con.close()
        # 068: additive DDL in one transaction, as initialize_schema applies migrations.
        con=connect(False)
        try:
            c=con.cursor()
            for batch in init.split_batches(mig):drain(c,batch)
            con.commit()
        except Exception:
            con.rollback();raise
        finally:con.close()
        con=connect()
        try:
            c=con.cursor();after=schema_snapshot(a,c)
            req({(r['name'],r['type'].strip()) for r in after['objects']}-{(r['name'],r['type'].strip()) for r in before['objects']}==NEWOBJ,'068 object delta')
            req(without_new(after)==without_new(before) and after['untrusted'][0]['n']==0,'068 changed an existing object or left an untrusted constraint')
            req({k:len(after[k])-len(before[k]) for k in ('objects','modules','columns','keys','checks','foreign_keys','foreign_key_columns')}=={'objects':2,'modules':1,'columns':18,'keys':9,'checks':4,'foreign_keys':1,'foreign_key_columns':2},'068 full metadata delta')
            a.put(q.out/'schema_delta.json',{'before':before,'after':after})
        finally:con.close()
        status['migration_068']='PASS';print('B03D_MIGRATION_PASS',flush=True)
        passes=[];policy_tables=sorted({t for t,_ in EXPECT});progress=[]
        for n in (1,2):
            t0=time.monotonic()
            for path,sql in loaders:
                # The disposable proof used one sqlcmd session per script.
                # Many loaders leave #in/#s_* tables; never reuse their sessions.
                con=connect()
                try:
                    c=con.cursor();drain(c,sql)
                    req(tuple(c.execute('SELECT @@TRANCOUNT,XACT_STATE()').fetchone())==(0,0),'loader left transaction open '+path)
                finally:con.close()
                progress.append({'pass':n,'loader':path});a.put(q.out/'loader_progress.json',progress)
                print('B03D_LOADER_PASS',n,path,flush=True)
            con=connect()
            try:
                c=con.cursor()
                passes.append({'census':{f'{t}|{s}':k for (t,s),k in sorted(census(c).items())},'policy_sha256':{t:fingerprint(c,t,True) for t in policy_tables},'seconds':round(time.monotonic()-t0,2)})
                guard.verify_sql_snapshots(c,refs)
                a.put(q.out/'load_passes.json',passes)
            finally:con.close()
        got={tuple(k.split('|')):v for k,v in passes[0]['census'].items()}
        req(got==EXPECT,'policy census');req(passes[1]['census']==passes[0]['census'] and passes[1]['policy_sha256']==passes[0]['policy_sha256'],'second pass changed counts or content');status['loaders']='PASS';print('B03D_LOAD_PASS',flush=True)
        results=[]
        for path,sql,allow in validators:
            con=connect()
            try:
                c=con.cursor();rows=[];err=None
                try:drain(c,sql,rows)
                except pyodbc.Error as exc:err=str(exc).replace(pwd,'[REDACTED]')[:1200]
                fails=failed_checks(rows)
                expected_throw=next(iter(re.findall(r"THROW\s+(\d+),\s*'([^']+)'",sql,re.I)),None)
                error_ok=(err is None) if not allow else (err is not None and expected_throw is not None and '('+expected_throw[0]+')' in err and expected_throw[1] in err)
                ok=(fails==tuple(sorted(allow))) and error_ok
                results.append({'validator':path,'failed':list(fails),'allowed':list(allow),'raised':bool(err),'error':err,'pass':ok,'rows':rows})
                a.put(q.out/'validator_progress.json',results)
                req(ok,'validator '+path+' failed '+str(fails)+' allowed '+str(allow)+' error '+str(err))
            finally:con.close()
        status['validators']='PASS';print('B03D_VALIDATORS_PASS',len(results),flush=True)
        con=connect()
        try:
            c=con.cursor();final=totals(c,set(prior)|{'incentive_utilization_reported'});add={}
            for (t,_),n in EXPECT.items():add[t]=add.get(t,0)+n
            want={t:prior.get(t,0)+add.get(t,0) for t in final}
            req(final==want and sum(final.values())==PRIOR_TOTAL+ADD_TOTAL,'global census')
            req({t:fingerprint(c,t) for t in fp}==fp,'earlier scopes changed in shared tables')
            req({t:fingerprint(c,t,True) for t in policy_tables}==passes[1]['policy_sha256'],'validators changed policy content')
            req(schema_snapshot(a,c)==after,'schema changed after loader/validator execution')
            req(guard.verify_sql_snapshots(c,refs)==268,'policy lineage census')
            a.put(q.out/'final_census.json',{'counts':final,'expected':want,'policy_census':passes[0]['census'],'passes':passes,'validators':results,'shared_fingerprints_non_policy':fp,'schema_before':before,'schema_after':after})
        finally:con.close()
        status['integration']='PASS'
    except Exception as exc:
        error=str(exc).replace(pwd,'[REDACTED]') if pwd else str(exc);status['error']=error;print('B03D_FAIL',error,flush=True)
    finally:
        if locked:lock.rmdir()
    passed=status.get('integration')=='PASS'
    (q.out/'summary.json').write_text(json.dumps({'status':'PASS' if passed else 'FAIL','gates':status,'scope':'B03A+B03B+B03C+policy block B03D; not B04-B06'},indent=2)+'\n',encoding='utf-8')
    zpath=q.out/'WDS_B03D_EVIDENCE.zip'
    with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(q.out.glob('*.json')):z.write(f,f.name)
    with zipfile.ZipFile(zpath) as z:req(z.testzip() is None,'evidence CRC')
    print('B03D_EVIDENCE',zpath,sha(zpath.read_bytes()),flush=True);print('B03D_PASS' if passed else 'B03D_FAIL',flush=True)
    if not passed:sys.exit(2)

if __name__=='__main__':main()
