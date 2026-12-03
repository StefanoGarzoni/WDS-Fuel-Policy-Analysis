#!/usr/bin/env python3
"""One disposable joint SQL gate, then private candidate publication. Frozen source vintages."""
import argparse,collections,csv,sys,datetime as dt,gzip,hashlib,io,json,os,re,secrets,subprocess,tempfile,time,zipfile,shutil
from decimal import Decimal as D, localcontext
from pathlib import Path
from normalize_final_three import BASE,PIN,SIDS,EPINS,SC,FC,DC,EC,UC,UM,NC,SF,OLD_EAFO,req,sha,jb,normalize
from verify_final_three import verify
HERE=Path(__file__).resolve().parent
REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis';CAT='01-data-collection/electric-mobility';SCHEMA='01-data-collection/database/schema';SUP=CAT+'/gap-recovery/final_20261202'
DDL=['001_provenance.sql','032_ev_registrations.sql','033_ev_fleet_impact.sql','034_ev_registrations_view.sql','035_unrae_registration_observations.sql','036_unrae_registration_views.sql','039_charging_infrastructure.sql','040_charging_infrastructure_views.sql','046_eafo_companion_precision.sql','047_unrae_european_market_observations.sql']
NEWDDL='067_unrae_november_native_tokens.sql'
T={'snap':'wds.source_snapshots','ember':'wds.ev_registrations','impact':'wds.ev_fleet_impact','eafo_docs':'wds.charging_source_documents','eafo':'wds.charging_infrastructure','eafo_comp':'wds.eafo_companion_observations','unrae_docs':'wds.unrae_report_snapshots','unrae':'wds.unrae_registration_observations','europe':'wds.unrae_european_market_observations','native':'wds.unrae_november_native_tokens'}
KEYS={'snap':('source_id','snapshot_sha256'),'ember':('source_id','source_snapshot_sha256','area','area_type','frequency','source_date','drivetrain'),'impact':('source_id','source_snapshot_sha256','area','area_type','latest_date'),'eafo_docs':('source_id','document_id'),'eafo':('source_id','document_id','row_no','column_no'),'eafo_comp':('source_id','document_id','row_no','column_no'),'unrae_docs':('source_id','snapshot_sha256'),'unrae':('source_id','cell_id'),'europe':('source_id','cell_id'),'native':('source_id','source_snapshot_sha256','page','line_no','token_no')}
COUNTS={'snap':681,'ember':47014,'impact':61,'eafo_docs':483,'eafo':12162,'eafo_comp':5398,'unrae_docs':229,'unrae':64169,'europe':255,'native':0}
NCNT={'snap':17,'ember':46489,'impact':61,'eafo_docs':4,'eafo':177,'eafo_comp':0,'unrae_docs':12,'unrae':1296,'europe':0,'native':10879}
def command(*args,env=None):
 p=subprocess.run([str(x) for x in args],capture_output=True,env=env)
 req(p.returncode==0,f'command {args[0]} {args[1]} failed: '+p.stderr.decode('utf8','replace')[-2000:]);return p.stdout.decode('utf8','replace').strip()
def gbytes(repo,path):
 # Raw blob bytes, no Windows text filters or archive conversion.
 ref=BASE+':'+path;b=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',ref]);oid=command('git','-C',repo,'rev-parse',ref)
 req(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==oid,'Git blob '+path);return b
def pinned(repo,path,h):
 b=gbytes(repo,path);req(sha(b)==h,'certified export pin '+path);return b
def table_rows(b):
 f=io.StringIO(b.decode('utf-8-sig'),newline='');r=csv.DictReader(f);rr=list(r);req(r.fieldnames and all(None not in x and all(v is not None for v in x.values()) for x in rr),'CSV width');return rr
def local_rows(p):return table_rows(p.read_bytes())
def utc(s):
 if not s:return None
 q=dt.datetime.fromisoformat(s.replace('Z','+00:00'))
 if q.tzinfo:q=q.astimezone(dt.timezone.utc).replace(tzinfo=None)
 return q.replace(microsecond=0).isoformat()
def baseline(repo):
 b={k:[] for k in T};pins={};e=CAT+'/ev-registrations';a=CAT+'/charging-infrastructure';u=CAT+'/italy-registrations';r=a+'/gap-recovery/recovery_20261130';q=u+'/gap-recovery/recovery_20261130'
 def load(path,h,unz=False):
  raw=pinned(repo,path,h);pins[path]=h;return table_rows(gzip.decompress(raw) if unz else raw)
 b['ember']=load(e+'/processed/ev_registrations_all.csv.gz','3d124fcecf250eddc64d9784e031a43ad2c6db7ecd8122070d3d8ef9ddc5d303',True);b['impact']=load(e+'/processed/ev_fleet_impact_all.csv.gz','c3c2899bf7f660f7029df69d916e73c45e31ba1214c22ea39a9ed1a9a3b657ad',True)
 for name,h in EPINS.items():pinned(repo,e+'/raw/'+name,h);pins[e+'/raw/'+name]=h;b['snap'].append(dict(zip(SF,[SIDS['ember'],h,e+'/raw/'+name,None,None])))
 # Old EAFO 483 documents; original 039+046 fields retained.
 for folder,contract in [(a+'/processed',a+'/processed/sql_candidate_manifest.json'),(r+'/extension',r+'/extension_contract.json'),(r+'/residual',r+'/residual_contract.json')]:
  m=json.loads(gbytes(repo,contract));
  for n,h in m['exports'].items():
   if n.endswith('documents.csv'):b['eafo_docs']+=load(folder+'/'+n,h)
   elif n.endswith('observations.csv'):
    for x in load(folder+'/'+n,h):b['eafo_comp' if x['metric'].startswith('companion_') else 'eafo'].append(x)
 seen={}
 for x in b['eafo_docs']:
  h=x['snapshot_sha256'];seen.setdefault(h,dict(zip(SF,[SIDS['eafo'],h,x['archive_name']+'!'+x['object_path'],utc(x['retrieved_utc']),None])))
 b['snap']+=list(seen.values());req(len(seen)==449,'EAFO baseline snapshots')
 exact={(x['file_geography']+'/'+x['family'],x['snapshot_sha256']) for x in b['eafo_docs']};req(all((k,h) in exact for k,h in OLD_EAFO.items()),'EAFO old reference pins')
 # UNRAE R1 + all certified additive R3–R16, not the unfrozen R17A.
 m=json.loads(gbytes(repo,u+'/processed/normalization_summary.json'))
 for n,e0 in m['exports'].items():b['unrae_docs' if n.endswith('snapshots.csv') else 'unrae']+=load(u+'/processed/'+n,e0['sha256'])
 for i in range(3,17):
  m=json.loads(gbytes(repo,q+f'/r{i}_contract.json'))
  for n,h in m['exports'].items():
   if n.endswith('snapshots.csv'):b['unrae_docs']+=load(q+f'/r{i}/'+n,h)
   elif n.endswith('cells.csv'):b['europe' if i==8 else 'unrae']+=load(q+f'/r{i}/'+n,h)
 seen={}
 for x in b['unrae_docs']:
  h=x['snapshot_sha256'];req(h not in seen,'old report snapshot duplicate');seen[h]=dict(zip(SF,[SIDS['unrae'],h,x['archive_name']+'!'+x['member_path'],utc(x['retrieved_at']),x['published_date'] or None]))
 b['snap']+=list(seen.values());req({k:len(v) for k,v in b.items()}==COUNTS,'baseline census '+str({k:len(v) for k,v in b.items()}));print('FROZEN_BASELINE_PASS',json.dumps(COUNTS,sort_keys=True),len(pins),'pinned files',flush=True)
 return b,pins

def new_data(out):
 files={'snap':'snapshots.csv','ember':'ember_sales.csv','impact':'ember_impact.csv','eafo_docs':'eafo_documents.csv','eafo':'eafo_cells.csv','unrae_docs':'unrae_snapshots.csv','unrae':'unrae_cells.csv','native':'unrae_native_tokens.csv'}
 n={k:local_rows(out/files[k]) if k in files else [] for k in T};req({k:len(v) for k,v in n.items()}==NCNT,'new census');return n

def sql_type(t,length,p,s):
 if t in ('nvarchar','nchar'):return f'{t}('+('max' if length==-1 else str(length//2))+')'
 if t in ('varchar','char'):return f'{t}('+('max' if length==-1 else str(length))+')'
 if t in ('decimal','numeric'):return f'{t}({p},{s})'
 if t=='datetime2':return f'datetime2({s})'
 req(t in ('int','bigint','smallint','tinyint','bit','date'),'unreviewed SQL type '+t);return t

def convert(v,t,length,p,s,nullable):
 if v is None or v=='' and nullable:
  req(nullable,'required value missing');return None
 if t in ('varchar','char','nvarchar','nchar'):
  req(v is not None,'required string');v=str(v);actual=len(v.encode('utf-16-le')) if t.startswith('n') else len(v.encode('ascii'));req(length==-1 or actual<=length,'string width '+str((v[:80],t,length,actual)));return v
 req(v is not None and v!='','required scalar '+t)
 if t=='bit':req(str(v) in ('1','0','True','False','true','false'),'bit');return str(v) in ('1','True','true')
 if t in ('int','bigint','smallint','tinyint'):
  d=D(str(v));req(d==d.to_integral_value(),'int precision');i=int(d);lo,hi={'int':(-2**31,2**31-1),'bigint':(-2**63,2**63-1),'smallint':(-32768,32767),'tinyint':(0,255)}[t];req(lo<=i<=hi,'integer capacity');return i
 if t in ('decimal','numeric'):
  d=D(str(v));
  with localcontext() as c:c.prec=60;req(d.is_finite() and d==d.quantize(D(1).scaleb(-s)) and abs(d)<D(10)**(p-s),'exact decimal '+str(v))
  return d
 if t=='date':return dt.date.fromisoformat(str(v))
 if t=='datetime2':return dt.datetime.fromisoformat(utc(str(v)))
 raise ValueError(t)
def wire(v):
 if isinstance(v,D):return format(v,'f')
 if isinstance(v,(dt.datetime,dt.date)):return v.isoformat()
 raise TypeError(type(v).__name__)
def columns(c,table):
 rows=list(c.execute('SELECT c.name,t.name,c.max_length,c.precision,c.scale,c.is_nullable FROM sys.columns c JOIN sys.types t ON c.user_type_id=t.user_type_id WHERE c.object_id=OBJECT_ID(?) ORDER BY c.column_id',table));req(rows,'SQL table missing '+table);return [tuple(x) for x in rows]
def typed(rows,meta):
 fields=[x[0] for x in meta];out=[]
 for r in rows:
  req(set(r)==set(fields),'SQL/CSV column mismatch '+str(set(r)^set(fields)))
  out.append({k:convert(r[k],t,l,p,s,n) for k,t,l,p,s,n in meta})
 return out
def index(rows,keys,fields):
 result={tuple(r[k] for k in keys):tuple(r[k] for k in fields) for r in rows};req(len(result)==len(rows),'duplicate source key');return result
def sql_index(c,table,fields,keys):
 rr=[tuple(r) for r in c.execute('SELECT '+','.join('['+x+']' for x in fields)+' FROM '+table)];ix={tuple(r[fields.index(k)] for k in keys):r for r in rr};req(len(ix)==len(rr),'duplicate SQL key '+table);return ix
def insert(c,table,meta,rows,keys=None):
 fields=[x[0] for x in meta];cols=','.join('['+k+']' for k in fields);sch=','.join(f"[{k}] {sql_type(t,l,p,s)} '$.{k}'" for k,t,l,p,s,n in meta);join=' AND '.join('t.['+k+']=s.['+k+']' for k in keys) if keys else None;query='INSERT INTO '+table+' ('+cols+') SELECT '+','.join('s.['+k+']' for k in fields)+' FROM OPENJSON(CAST(? AS nvarchar(max))) WITH ('+sch+') s'+(' WHERE NOT EXISTS (SELECT 1 FROM '+table+' t WHERE '+join+')' if keys else '')
 for i in range(0,len(rows),500):
  try:c.execute(query,json.dumps([{k:int(v) if isinstance(v,bool) else v for k,v in r.items()} for r in rows[i:i+500]],ensure_ascii=False,default=wire))
  except Exception:print('SQL_BATCH_FAILED',table,i,'first',tuple(rows[i][k] for k in keys) if keys else '',flush=True);raise

def stage(c,conn,table,meta,keys,rows):
 if not rows:return {'rows':0,'exact_readback':True,'violations':{}}
 fields=[x[0] for x in meta];c.execute('DROP TABLE IF EXISTS #wds_c3_stage');c.execute('SELECT TOP(0) '+','.join('['+k+']' for k in fields)+' INTO #wds_c3_stage FROM '+table);insert(c,'#wds_c3_stage',meta,rows)
 req(sql_index(c,'#wds_c3_stage',fields,keys)==index(rows,keys,fields),'typed staging exact readback '+table)
 defs=[tuple(x) for x in c.execute('SELECT name,definition FROM sys.check_constraints WHERE parent_object_id=OBJECT_ID(?)',table)];viol={name:c.execute('SELECT COUNT_BIG(*) FROM #wds_c3_stage WHERE NOT ('+d+')').fetchone()[0] for name,d in defs};req(not any(viol.values()),'actual SQL CHECK violations '+table+' '+str(viol));c.execute('DROP TABLE #wds_c3_stage');conn.commit();print('SQL_PREFLIGHT_PASS',table,len(rows),json.dumps(viol,sort_keys=True),flush=True);return {'rows':len(rows),'exact_readback':True,'violations':viol}
def load(c,conn,table,meta,keys,old,new):
 fields=[x[0] for x in meta];expected=index(old+new,keys,fields);counts=[]
 for i in range(2):
  before=c.execute('SELECT COUNT_BIG(*) FROM '+table).fetchone()[0];insert(c,table,meta,new,keys);actual=sql_index(c,table,fields,keys);req(actual==expected,'exact readback '+table);delta=len(actual)-before;req(delta==(len(new) if i==0 else 0),'idempotence '+table);counts.append(delta);conn.commit()
 print('SQL_LOAD_PASS',table,counts,flush=True);return {'first_load':counts[0],'second_load':counts[1],'exact_all_fields_twice':True}
def ddl_batches(b):
 # Decode canonical UTF-8 bytes with or without a BOM; never rewrite source bytes.
 return [part for part in re.split(r'^\s*GO\s*$',b.decode('utf-8-sig'),flags=re.M|re.I) if part.strip()]
def apply(c,conn,ddl):
 for name,b in ddl:
  try:
   for part in ddl_batches(b):c.execute(part)
   conn.commit()
  except Exception:
   print('SQL_DDL_FAILED',name,flush=True);raise
  print('SQL_DDL_PASS',name,flush=True)
def views(c):
 out={};defs={}
 for name in ('v_ember_monthly_ev_share','v_eafo_quarterly_public_points','v_unrae_monthly_ev_counts'):
  rr=[tuple(x) for x in c.execute('SELECT * FROM wds.'+name)];out[name]=rr;defs[name]=c.execute('SELECT OBJECT_DEFINITION(OBJECT_ID(?))','wds.'+name).fetchone()[0]
 return out,defs

def gate(repo,out,old,pins,new):
 import pyodbc
 req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18 missing');req(command('docker','info','--format','{{.OSType}}')=='linux','Linux Docker required');ddl=[(n,gbytes(repo,SCHEMA+'/'+n)) for n in DDL]+[(NEWDDL,(HERE/NEWDDL).read_bytes())];req(all(ddl_batches(b) for _,b in ddl),'empty DDL migration');print('SQL_DDL_DECODE_PREFLIGHT_PASS',len(ddl),flush=True);name='wds-c3-final-'+secrets.token_hex(5);pwd='Wds!A9'+secrets.token_urlsafe(24);env=os.environ.copy();env['MSSQL_SA_PASSWORD']=pwd;image='mcr.microsoft.com/mssql/server:2022-latest';admin=conn=None;started=False
 try:
  command('docker','run','--rm','-d','--name',name,'-p','127.0.0.1::1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD',image,env=env);started=True;port=command('docker','port',name,'1433/tcp').splitlines()[0].rsplit(':',1)[1]
  def connect(db,auto):return pyodbc.connect(f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER=127.0.0.1,{port};DATABASE={db};UID=sa;PWD={pwd};Encrypt=yes;TrustServerCertificate=yes',timeout=4,autocommit=auto)
  for i in range(90):
   try:admin=connect('master',True);break
   except pyodbc.Error:
    if i%10==0:print('SQL readiness',i,flush=True)
    time.sleep(2)
  req(admin is not None,'SQL readiness timeout');major,version,edition=admin.cursor().execute("SELECT CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(100),SERVERPROPERTY('Edition'))").fetchone();req(major==16 and 'Developer' in edition,'SQL Server version');admin.cursor().execute('CREATE DATABASE WDS_C3_FINAL_TEST');admin.close();admin=None;conn=connect('WDS_C3_FINAL_TEST',False);c=conn.cursor();c.execute('SET ANSI_PADDING ON; SET XACT_ABORT OFF;');apply(c,conn,ddl);apply(c,conn,ddl)
  for k,slug,url in [('ember','ev-registrations','https://ember-energy.org/data/monthly-ev-sales-data/'),('eafo','charging-infrastructure','https://alternative-fuels-observatory.ec.europa.eu/transport-mode/road'),('unrae','italy-registrations','https://www.unrae.it/dati-statistici/immatricolazioni')]:c.execute('INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url) VALUES(?,?,?,?)',SIDS[k],'electric-mobility',slug,url)
  conn.commit();meta={k:columns(c,t) for k,t in T.items()};o={k:typed(old[k],meta[k]) for k in T};n={k:typed(new[k],meta[k]) for k in T};pre={};proof={}
  # Both entire scopes checked against the live actual CHECK expressions before loading.
  for k,t in T.items():pre[k]=stage(c,conn,t,meta[k],KEYS[k],o[k]+n[k])
  for k,t in T.items():
   if o[k]:proof['baseline_'+k]=load(c,conn,t,meta[k],KEYS[k],[],o[k])
  bv,bd=views(c);req({k:len(v) for k,v in bv.items()}=={'v_ember_monthly_ev_share':6355,'v_eafo_quarterly_public_points':952,'v_unrae_monthly_ev_counts':464},'baseline view census')
  for k,t in T.items():
   if n[k]:proof['new_'+k]=load(c,conn,t,meta[k],KEYS[k],o[k],n[k])
  av,ad=views(c);req(bd==ad,'old view definitions changed');old_hashes={r['snapshot_sha256'] for r in o['snap']};evhash=n['ember'][0]['source_snapshot_sha256'];uhash=next(r['source_snapshot_sha256'] for r in n['unrae'] if r['table_key']=='powertrain');fhash=n['impact'][0]['source_snapshot_sha256']
  for k in bv:
   # source_snapshot_sha256 position is 1 for Ember/UNRAE and 2 for EAFO.
   idx=2 if k=='v_eafo_quarterly_public_points' else 1
   req(set(x for x in av[k] if x[idx] in old_hashes)==set(bv[k]),'old-vintage exact view regression '+k)
  evpairs={(r['area'],r['area_type'],r['source_date']):r for r in n['ember'] if r['drivetrain']=='All drivetrains' and r['frequency']=='Monthly'};expected={(r['source_id'],r['source_snapshot_sha256'],r['area'],r['iso3'],r['area_type'],r['period_start'],r['registrations'],evpairs[(r['area'],r['area_type'],r['source_date'])]['registrations'],r['share_pct']) for r in n['ember'] if r['drivetrain']=='Electric vehicle (BEV+PHEV)' and r['frequency']=='Monthly'};req(set(x for x in av['v_ember_monthly_ev_share'] if x[1]==evhash)==expected and len(av['v_ember_monthly_ev_share'])==len(bv['v_ember_monthly_ev_share'])+len(expected),'new Ember view exact');req(len(av['v_unrae_monthly_ev_counts'])==468 and len(av['v_eafo_quarterly_public_points'])==952,'other views')
  links=[tuple(x) for x in c.execute('SELECT f.area,f.latest_date,MAX(e.source_date) FROM wds.ev_fleet_impact f JOIN wds.ev_registrations e ON f.source_id=e.source_id AND f.area=e.area AND f.area_type=e.area_type WHERE f.source_snapshot_sha256=? AND e.source_snapshot_sha256=? GROUP BY f.area,f.latest_date',fhash,evhash)];req(len(links)==61 and all(a==b for _,a,b in links),'fleet links')
  focus=[tuple(x) for x in c.execute("SELECT e.drivetrain,e.registrations,u.registrations FROM wds.ev_registrations e JOIN wds.v_unrae_monthly_ev_counts u ON u.drivetrain=e.drivetrain AND u.period_start=e.period_start WHERE e.source_snapshot_sha256=? AND u.source_snapshot_sha256=? AND e.area='Italy' AND e.source_date='20261101'",evhash,uhash)];req(len(focus)==4 and all(D(a)==b for _,a,b in focus),'November cross source')
  # Historical same-release-month join, explicit new Ember vintage; no YTD revision coercion.
  pairs2026=[tuple(x) for x in c.execute("SELECT e.source_date,e.drivetrain,e.registrations,u.registrations FROM wds.ev_registrations e JOIN wds.v_unrae_monthly_ev_counts u ON u.drivetrain=e.drivetrain AND u.period_start=e.period_start WHERE e.source_snapshot_sha256=? AND e.area='Italy' AND e.source_date BETWEEN '20260101' AND '20261101'",evhash)];req(len(pairs2026)==44 and all(D(a)==b for _,_,a,b in pairs2026),'2026 Jan-Nov exact monthly cross-source')
  # Preserve explicit retrospective MASE join and compare every result to pinned input.
  masepath='01-data-collection/fuel-market/mase-monthly-prices/processed/fuel_prices_monthly_all.csv';masepin='2ee56b6032567a65d3535fef7a7ad0bfc2409c11d9d74d9939b364b2728714dd';masebytes=gbytes(repo,masepath).replace(b'\r\n',b'\n');req(sha(masebytes)==masepin,'MASE canonical LF pin');mase=table_rows(masebytes);req(len(mase)==740,'MASE frozen census');mrows=[(r['country_code'],dt.date.fromisoformat(r['date']),r['fuel_type'],D(r['retail_price_eur_l'])) for r in mase];req(len(set(x[:3] for x in mrows))==740,'MASE unique keys');c.execute('CREATE TABLE #mase(geo varchar(2),period_start date,fuel_type varchar(16),price decimal(19,5),PRIMARY KEY(geo,period_start,fuel_type))');c.executemany('INSERT INTO #mase VALUES (?,?,?,?)',mrows)
  emviews={(r[1],r[5]):r for r in av['v_ember_monthly_ev_share'] if r[3]=='ITA'};mase_expected={(h,g,d,fu,p,emviews[h,d][6],emviews[h,d][7],emviews[h,d][8]) for g,d,fu,p in mrows if g=='IT' for h in (EPINS['monthly_ev_sales.csv'],evhash) if (h,d) in emviews};actual_mase=[tuple(x) for x in c.execute("SELECT e.source_snapshot_sha256,m.geo,m.period_start,m.fuel_type,m.price,e.ev_registrations,e.total_registrations,e.ev_share_pct FROM #mase m JOIN wds.v_ember_monthly_ev_share e ON e.iso3='ITA' AND m.geo='IT' AND e.period_start=m.period_start WHERE e.source_snapshot_sha256 IN (?,?)",EPINS['monthly_ev_sales.csv'],evhash)];req(set(actual_mase)==mase_expected and len(actual_mase)==len(mase_expected),'MASE exact retrospective join');mase_counts=collections.Counter(x[0] for x in actual_mase);req(mase_counts[EPINS['monthly_ev_sales.csv']]==188,'baseline MASE join');pins[masepath]=masepin
  # New French AC class cells vs old exact native vintage; don't overwrite.
  oldfr=OLD_EAFO['france/ac_public_recharging_points_afir'];newfr=next(x['source_snapshot_sha256'] for x in n['eafo'] if x['geography']=='france' and x['metric']=='recharging_points_power_class');pairs=[tuple(x) for x in c.execute('SELECT a.period_label,a.series_label,a.value,b.value FROM wds.charging_infrastructure a JOIN wds.charging_infrastructure b ON a.geography=b.geography AND a.period_label=b.period_label AND a.series_label=b.series_label WHERE a.source_snapshot_sha256=? AND b.source_snapshot_sha256=?',oldfr,newfr)];req(len(pairs)==21,'France AC pairs');fr_diff=[list(x) for x in pairs if x[2]!=x[3]]
  req(c.execute('SELECT COUNT(*) FROM sys.foreign_keys WHERE is_disabled=1 OR is_not_trusted=1').fetchone()[0]==0,'trusted FK');req(c.execute('SELECT COUNT(*) FROM sys.check_constraints WHERE is_disabled=1 OR is_not_trusted=1').fetchone()[0]==0,'trusted CHECK');conn.commit()
  negatives=[('wds.ev_registrations','registrations=-1','source_snapshot_sha256=? AND source_row=2',(evhash,),'CK_wds_ev_registrations_counts'),('wds.ev_fleet_impact','fleet_vehicles=-1','source_snapshot_sha256=? AND source_row=2',(fhash,),'CK_wds_ev_fleet_impact_values'),('wds.charging_infrastructure','value=-1','source_snapshot_sha256=? AND row_no=2 AND column_no=2',(newfr,),'CK_charging_infrastructure_sign'),('wds.unrae_registration_observations','row_no=0','cell_id=?',(n['unrae'][0]['cell_id'],),'CK_wds_unrae_cell'),('wds.unrae_november_native_tokens','line_no=0','source_snapshot_sha256=? AND page=? AND line_no=? AND token_no=?',tuple(n['native'][0][k] for k in ('source_snapshot_sha256','page','line_no','token_no')),'CK_unrae_november_native_coordinates'),('wds.unrae_november_native_tokens',"source_snapshot_sha256='"+'a'*64+"'",'source_snapshot_sha256=? AND page=? AND line_no=? AND token_no=?',tuple(n['native'][0][k] for k in ('source_snapshot_sha256','page','line_no','token_no')),'FK_unrae_november_native_report')]
  # France 2020 first cell is blank; select an actual numeric row for sign check so CHECK sign (not state) rejects.
  fr=next(x for x in n['eafo'] if x['source_snapshot_sha256']==newfr and x['value'] is not None);negatives[2]=('wds.charging_infrastructure','value=-1','source_snapshot_sha256=? AND row_no=? AND column_no=?',(newfr,fr['row_no'],fr['column_no']),'CK_charging_infrastructure_sign')
  for t,change,predicate,params,constraint in negatives:
   rejected=False
   try:c.execute('UPDATE '+t+' SET '+change+' WHERE '+predicate,*params)
   except pyodbc.Error as ex:rejected=constraint in str(ex)
   finally:conn.rollback()
   req(rejected,'negative rollback '+constraint)
  for k,t in T.items():fields=[x[0] for x in meta[k]];req(sql_index(c,t,fields,KEYS[k])==index(o[k]+n[k],KEYS[k],fields),'postrollback '+t)
  pv,pd=views(c);req(pd==ad and all(set(pv[k])==set(av[k]) for k in av),'postrollback view');result={'stage':'real_sql_evidence_pending_independent_review','baseline':BASE,'archive_sha256':PIN,'server_version':version,'server_edition':edition,'image_id':command('docker','image','inspect',image,'--format','{{.Id}}'),'persistent_database':False,'baseline_export_pins':pins,'candidate_manifest_sha256':sha((out/'candidate_manifest.json').read_bytes()),'ddl_sha256':{n:sha(b) for n,b in ddl},'constraint_preflight':pre,'tables':proof,'counts':{k:len(o[k])+len(n[k]) for k in T},'old_view_counts':{k:len(v) for k,v in bv.items()},'new_view_counts':{k:len(v) for k,v in av.items()},'old_vintage_views_exact':True,'old_view_definitions_unchanged':True,'fleet_latest_date_matches':len(links),'november_cross_source':focus,'jan_nov_2026_cross_source_pairs':len(pairs2026),'mase_retrospective_pairs_by_vintage':dict(mase_counts),'france_ac_exact_native_pairs':len(pairs),'france_ac_differences':fr_diff,'negative_rollbacks':len(negatives),'trusted_constraints':True,'post_rollback_all_fields_exact':True};(out/'sql_evidence.json').write_bytes((json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2,default=wire)+'\n').encode());print('C3_FINAL_SQL_PASS',json.dumps({'counts':result['counts'],'old_views':result['old_view_counts'],'new_views':result['new_view_counts'],'negative_rollbacks':len(negatives),'france_ac_differences':len(fr_diff),'november_matches':len(focus)},sort_keys=True),flush=True);return result
 finally:
  if conn:conn.close()
  if admin:admin.close()
  if started:subprocess.run(['docker','rm','-f',name],capture_output=True)

def zip_fixed(path,files):
 with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for name,p in sorted(files.items()):
   info=zipfile.ZipInfo(name,(2026,12,2,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,p.read_bytes())
 with zipfile.ZipFile(path) as z:req(z.testzip() is None,'ZIP CRC')
def publish(repo,archive,out):
 req(command('gh','repo','view',REPO,'--json','visibility','--jq','.visibility')=='PRIVATE','publication requires private repository');command('git','-C',repo,'fetch','origin','main');main=command('git','-C',repo,'rev-parse','origin/main');command('git','-C',repo,'merge-base','--is-ancestor',BASE,main)
 normalized=out.parent/'WDS_C3_FINAL_NORMALIZED_20261202.zip';zip_fixed(normalized,{p.name:p for p in out.iterdir() if p.is_file()})
 assets=[{'name':p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in (archive,normalized)];tag='electric-mobility-final-three-20261202';manifest={'status':'candidate_pending_independent_review','repository':REPO,'tag':tag,'baseline':BASE,'assets':assets,'candidate_manifest_sha256':sha((out/'candidate_manifest.json').read_bytes()),'sql_evidence_sha256':sha((out/'sql_evidence.json').read_bytes())};(out/'release_manifest.json').write_bytes(jb(manifest))
 stamp=dt.datetime.now().strftime('%Y%m%d-%H%M%S');branch='work/category3-final-three-'+stamp
 with tempfile.TemporaryDirectory(prefix='wds_c3_pub_') as tmp:
  w=Path(tmp)/'work';command('git','-C',repo,'-c','core.autocrlf=false','worktree','add','--detach',w,main)
  try:
   command('git','-C',w,'switch','-c',branch);dest=w/SUP;dest.mkdir(parents=True,exist_ok=False)
   paths=[]
   for p in [HERE/'normalize_final_three.py',HERE/'verify_final_three.py',HERE/'run_final_three_sql.py',HERE/'reviewer_audit.json',HERE/'check_local_types.py',HERE/'local_type_audit.json',out/'candidate_manifest.json',out/'qa.json',out/'sql_evidence.json',out/'owner_coordinate_audit.json',out/'release_manifest.json']:
    target=dest/p.name;shutil.copyfile(p,target);paths.append(target.relative_to(w).as_posix())
   target=w/SCHEMA/NEWDDL;req(not target.exists(),'migration collision');shutil.copyfile(HERE/NEWDDL,target);paths.append(target.relative_to(w).as_posix())
   command('git','-C',w,'-c','core.autocrlf=false','add','--',*paths)
   for p in paths:req(subprocess.check_output(['git','-C',str(w),'cat-file','blob',':'+p])==(w/p).read_bytes(),'staged byte mismatch '+p)
   command('git','-C',w,'commit','-m','data(category3): preserve final three source vintages and joint SQL evidence');commit=command('git','-C',w,'rev-parse','HEAD');command('git','-C',w,'push','origin',f'HEAD:refs/heads/{branch}')
   existing=subprocess.run(['gh','release','view',tag,'--repo',REPO],capture_output=True)
   if existing.returncode!=0:command('gh','release','create',tag,str(archive),str(normalized),'--repo',REPO,'--target',commit,'--title','Category 3 final three source supplement','--notes','Private research originals and normalized candidate. Independent S09 review pending.')
   release=json.loads(command('gh','api',f'repos/{REPO}/releases/tags/{tag}'));req(release['tag_name']==tag,'release tag');server={x['name']:x for x in release['assets']}
   for a in assets:req(a['name'] in server and server[a['name']]['size']==a['bytes'] and server[a['name']]['digest']=='sha256:'+a['sha256'],'release server digest')
   dl=Path(tmp)/'fresh';dl.mkdir()
   for a in assets:command('gh','release','download',tag,'--repo',REPO,'--pattern',a['name'],'--dir',dl);req(sha((dl/a['name']).read_bytes())==a['sha256'],'fresh download hash')
   retrieval={'status':'PASS','tag':tag,'target_commit':release['target_commitish'],'assets':assets,'server_asset_ids':{a['name']:server[a['name']]['id'] for a in assets},'fresh_download_hashes_verified':True};(out/'fresh_release_retrieval.json').write_bytes(jb(retrieval));p=dest/'fresh_release_retrieval.json';shutil.copyfile(out/p.name,p);rel=p.relative_to(w).as_posix();command('git','-C',w,'-c','core.autocrlf=false','add','--',rel);req(subprocess.check_output(['git','-C',str(w),'cat-file','blob',':'+rel])==p.read_bytes(),'retrieval stage pin');command('git','-C',w,'commit','-m','test(category3): verify both private final-three assets');final=command('git','-C',w,'rev-parse','HEAD');command('git','-C',w,'push','origin',f'HEAD:refs/heads/{branch}')
  finally:command('git','-C',repo,'worktree','remove','--force',w)
 evidence=out.parent/'WDS_C3_FINAL_SQL_EVIDENCE.zip';zip_fixed(evidence,{p.name:p for p in out.iterdir() if p.suffix=='.json'});print('CANDIDATE_BRANCH='+branch);print('CANDIDATE_COMMIT='+final);print('RELEASE=https://github.com/'+REPO+'/releases/tag/'+tag);print('EVIDENCE_SHA256='+sha(evidence.read_bytes()));print('EVIDENCE_ZIP='+str(evidence));print('ALL_STEPS_PASS',flush=True)

def self_test():
 req(convert('9.9999999999999995E-7','decimal',17,38,23,False)==D('0.00000099999999999999995'),'decimal fixture');req(wire(D('9.9999999999999995E-7'))=='0.00000099999999999999995','wire fixture');req(convert('','nvarchar',10,0,0,False)=='' and convert('','nvarchar',10,0,0,True) is None,'NULL/empty fixture');req(convert('False','bit',1,0,0,True) is False,'bool fixture');req(convert('2026-12-01','datetime2',6,0,0,True)==dt.datetime(2026,12,1),'datetime fixture')
 for args in [('0.001','decimal',9,19,2,False),('123','nvarchar',4,0,0,False),('2147483648','int',4,10,0,False)]:
  try:convert(*args)
  except ValueError:pass
  else:raise ValueError('negative typed fixture accepted')
 # Exercise the actual apply path, not just scalar conversion helpers.
 fixture="SELECT N'citt\u00e0';\r\nGO\r\nSELECT 2;\n go \n"
 expected=["SELECT N'citt\u00e0';","SELECT 2;"]
 class Recorder:
  def __init__(self):self.executed=[];self.commits=0
  def execute(self,part):self.executed.append(part.strip())
  def commit(self):self.commits+=1
 for encoding in ('utf-8','utf-8-sig'):
  rec=Recorder();apply(rec,rec,[('fixture_'+encoding,fixture.encode(encoding))]);req(rec.executed==expected and rec.commits==1,'DDL apply codec/batch fixture')
 rec=Recorder();actual=(HERE/NEWDDL).read_bytes() if (HERE/NEWDDL).is_file() else None
 if actual is not None:
  apply(rec,rec,[(NEWDDL,actual)]);req(len(rec.executed)==1 and rec.commits==1 and 'CREATE TABLE wds.unrae_november_native_tokens' in rec.executed[0],'067 actual DDL apply fixture')
 print('C3_SQL_DDL_SELF_TEST_PASS',flush=True)
 print('C3_SQL_LOADER_SELF_TEST_PASS',flush=True)
def main():
 a=argparse.ArgumentParser();a.add_argument('--repo',type=Path);a.add_argument('--archive',type=Path);a.add_argument('--out',type=Path);a.add_argument('--self-test',action='store_true');a.add_argument('--no-publish',action='store_true');q=a.parse_args();self_test()
 if q.self_test:return
 req(q.repo and q.archive and q.out and not q.out.exists(),'fresh out and repo required');q.out.mkdir(parents=True);o=q.out/'normalized';command('git','-C',q.repo,'fetch','origin','main');command('git','-C',q.repo,'merge-base','--is-ancestor',BASE,'origin/main');normalize(q.archive,o);req((o/'candidate_manifest.json').read_bytes()==(HERE/'candidate_manifest.json').read_bytes(),'frozen candidate manifest');audit=verify(q.archive,o);(o/'owner_coordinate_audit.json').write_bytes(jb(audit));req((o/'owner_coordinate_audit.json').read_bytes()==(HERE/'reviewer_audit.json').read_bytes(),'coordinate audit mismatch');command(sys.executable,HERE/'check_local_types.py',o,q.out/'owner_local_type_audit.json');req((q.out/'owner_local_type_audit.json').read_bytes()==(HERE/'local_type_audit.json').read_bytes(),'local typed audit mismatch');old,pins=baseline(q.repo);new=new_data(o);gate(q.repo,o,old,pins,new)
 if not q.no_publish:publish(q.repo,q.archive,o)
if __name__=='__main__':main()
