"""Frozen additive electricity facts, source conservation and one isolated SQL gate."""
import argparse, csv, gzip, hashlib, io, json, os, re, subprocess, sys, zipfile
from collections import Counter
from decimal import Decimal
from pathlib import Path

PACKAGE='13f15cce7628eb8a912730055a0d7bd684fd3a9765501834d06d5b1a78ec063d'
HIST='344c9be85a70b5cc6dec1990c6894137a7a23fdf7ed54ea19f090338d8578d4b'
BASE='ae6f67aaaeac9351f325baa363b2ea030641ee928a2aad0b9f726629630c0ec3'
REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis'
TAG='electric-mobility-electricity-post-s09-20261202'
SPECS={
'nrg_pc_205':('205','electricity_nonhousehold_prices','freq,siec,nrg_cons,unit,tax,currency,geo',3729,77,95895,'cf234afbcd75af473ddca034fa6397e55a43a7e9510c633901195f7b69ce2ee7'),
'nrg_pc_204_c':('204_C','electricity_price_components','freq,nrg_cons,nrg_prc,currency,geo',12704,9,65486,'2aad16511efad1b82fb56e6e055683e5c575bc8178816dbde20a9643fc563ade'),
'nrg_pc_205_c':('205_C','electricity_price_components','freq,nrg_prc,nrg_cons,currency,geo',17046,9,78997,'df096b6c6c1b16291599298633bd11761a0270e9b2d5c26fa7a9e87690dad24b'),
'household':('204_H','electricity_historical_annex','freq,product,consom,unit,tax,currency,geo',1461,40,25326,'fffad0236f7dd3d4332b9e1739f5e4c74020cf7c769c54df27a7dc22d4f213a1'),
'non_household':('205_H','electricity_historical_annex','freq,product,consom,unit,tax,currency,geo',1884,40,31908,'1e6dee4fb9a8b8733e88dacdac56183bff0acf8311da2808ed44e2bea6cd4f39')}
CSV_PINS={'household':'6b45cfd786461378c903f0a836923a6fe274ffb58c50637e0eac53c3f23912f3','non_household':'4a2be74b69ffd31a27f29630771f38b606aa881246d66bf55453651563622331','nrg_pc_204_c':'8db7ef82c74075441b49ce7fa8347d8e2128594c03c0a8ca8047fca523ba0f96','nrg_pc_205':'2255f583090561d592726d2f11cbbe79ec19be010410f7e7a499928e08e28b68','nrg_pc_205_c':'5f0b24ca3beee43485a8bbbabfa9504da2bd40e94d623a2b281babdba97e3baf'}
RENAME={'freq':'frequency','nrg_cons':'consumption','nrg_prc':'component'}
COLS={ 'electricity_nonhousehold_prices':'frequency siec consumption unit tax currency geo', 'electricity_price_components':'frequency consumption component currency geo', 'electricity_historical_annex':'frequency product consom unit tax currency geo'}
TAIL='period original_cell flag value source_row source_column'.split()
MAPS={'household':dict(zip(['4161050','4161100','4161150','4161200','4161250'],['KWH600','KWH1200','KWH3500','KWH7500','KWH20000'])), 'non_household':dict(zip(['4162050','4162100','4162150','4162200','4162250','4162300','4162350','4162400','4162450'],['MWH30','MWH50','MWH160','MWH1250','MWH2000','MWH10000','MWH24000','MWH50000','MWH70000']))}

def req(ok,msg):
 if not ok: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):return sha(p.read_bytes())
def dump(p,v):p.write_bytes((json.dumps(v,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode())
def cols(table):return ['source_id','source_snapshot_sha256',*COLS[table].split(),*TAIL]
def read_package(path,pin):
 req(digest(path)==pin,'package hash');out={}
 with zipfile.ZipFile(path) as z:
  req(z.testzip() is None,'CRC');m=json.loads(z.read('manifest.json'))
  for r in m['requests']:
   if 'path' in r:
    b=z.read(r['path']);req(len(b)==r['bytes'] and sha(b)==r['sha256'],'object hash');out[r['label']]=(r,b)
 return m,out

def parse(code,rec,b):
 suffix,table,header,ns,np,nn,pin=SPECS[code];req(sha(b)==pin==rec['sha256'],'source hash');sid='ELECTRIC_MOBILITY__ELEC_'+suffix
 raw=gzip.decompress(b);lines=raw.decode('utf-8-sig').splitlines();h=lines[0].split('\t');req(h[0]==header+'\\TIME_PERIOD','header')
 dims=[RENAME.get(k,k) for k in header.split(',')];order=[dims.index(k) for k in COLS[table].split()];periods=[x.strip() for x in h[1:]];req(len(periods)==len(set(periods))==np and periods==sorted(periods),'periods')
 rows=[];keys=set();counts=Counter();flags=Counter()
 for i,l in enumerate(lines[1:],2):
  k,*cells=l.split('\t');d=k.split(',');req(k not in keys and len(d)==len(dims) and len(cells)==np,'series');keys.add(k);d=[d[j] for j in order]
  req(all(re.fullmatch(r'[A-Za-z0-9_@.-]+',x) and len(x)<=32 for x in d),'dimension syntax')
  for j,(t,c) in enumerate(zip(periods,cells),2):
   req(re.fullmatch(r'\d{4}' if table=='electricity_price_components' else r'\d{4}-S[12]',t) is not None,'period')
   token,*f=c.split();flag=' '.join(f);req(flag in {'','p','e','d','n','u','@C'} and re.fullmatch(r':|-?\d+(?:\.\d{1,4})?',token) is not None and len(c)<=64,'cell')
   v=None if token==':' else Decimal(token);flags[flag]+=1;counts['missing' if v is None else 'numeric']+=1
   if v is not None: req(abs(v)<10**15,'decimal');counts['zero']+=v==0;counts['negative']+=v<0
   rows.append((sid,pin,*d,t,c,flag,v,i,j))
 req(len(keys)==ns and len(rows)==ns*np and counts['numeric']==nn,'census '+code)
 return rows,dict(code=code,table=table,source_id=sid,sha256=pin,source_url=rec['url'],retrieved_utc=rec['retrieved_utc'],member=rec['path'],series=ns,cells=len(rows),periods=periods,counts=dict(counts),flags=dict(flags))

def export(rows,table):
 f=io.StringIO(newline='');w=csv.writer(f,lineterminator='\n');w.writerow(cols(table));w.writerows(rows);return f.getvalue().encode()
def overlap(old,modern,mapping):
 counts=Counter();details=Counter();diff=[]
 for r in old:
  if r[-3] is None:continue
  code=r[4];band=mapping.get(code)
  if not band:status='unmapped_variant'
  else:
   key=(r[2],'E7000',band,*r[5:9],r[9]);v=modern.get(key)
   status='absent_numeric' if v is None else 'equal' if v==r[-3] else 'different'
   if status=='different':diff.append([list(key),str(r[-3]),str(v)])
  counts[status]+=1;details[(code,r[7],r[8],status)]+=1
 return dict(counts=dict(counts),by_code_currency_geo=[[*k,v] for k,v in sorted(details.items())],different=diff,mapping=mapping,mapping_status='diagnostic historical standard-consumer correspondence; no automatic coalescing')
def index(rows):return {tuple(r[2:10]):r[-3] for r in rows if r[-3] is not None}

def build(package,hist,out,baseline=None):
 m,a=read_package(package,PACKAGE);h,b=read_package(hist,HIST);req(h['parent_package_sha256']==PACKAGE,'parent');req(set(a)=={'nrg_pc_205','nrg_pc_204_c','nrg_pc_205_c','methodology'} and set(b)=={'household','non_household'},'objects')
 req(next(r for r in m['requests'] if r['label']=='nrg_pc_204')['sha256']==BASE,'household refresh');out.mkdir(parents=True,exist_ok=False)
 qa={};allrows={}
 for code in SPECS:
  rec,raw=(a|b)[code];rows,q=parse(code,rec,raw);data=export(rows,q['table']);q['csv_sha256']=sha(data);req(q['csv_sha256']==CSV_PINS[code],'frozen CSV pin '+code);q['archive_name']=(hist if code in b else package).name
  with (out/(code+'.csv.gz')).open('wb') as f:
   with gzip.GzipFile(fileobj=f,mode='wb',mtime=0,filename='') as gz:gz.write(data)
  qa[code]=q;allrows[code]=rows
 comparison={'non_household':overlap(allrows['non_household'],index(allrows['nrg_pc_205']),MAPS['non_household'])}
 req(comparison['non_household']['counts']=={'equal':13608,'absent_numeric':14646,'unmapped_variant':3654},'nonhouse historical overlap')
 if baseline is not None:
  req(digest(baseline)==BASE,'baseline raw');lines=gzip.decompress(baseline.read_bytes()).decode('utf-8-sig').splitlines();periods=[t.strip() for t in lines[0].split('\t')[1:]];modern={}
  for l in lines[1:]:
   k,*cs=l.split('\t');d=k.split(',')
   for t,c in zip(periods,cs):
    v=c.split()[0]
    if v!=':':modern[tuple(d+[t])]=Decimal(v)
  comparison['household']=overlap(allrows['household'],modern,MAPS['household'])
 dump(out/'qa.json',qa);dump(out/'historical_overlap.json',comparison)
 print('ELECTRICITY_ADDITIVE_REPLAY_PASS',json.dumps({k:[v['cells'],v['counts']['numeric'],v['csv_sha256']] for k,v in qa.items()},sort_keys=True),flush=True)
 print('ELECTRICITY_HISTORICAL_OVERLAP',json.dumps({k:v['counts'] for k,v in comparison.items()},sort_keys=True),flush=True)
 return qa,allrows

def command(*args):
 p=subprocess.run(args,capture_output=True,text=True,encoding='utf8',errors='replace');req(p.returncode==0,f'{args[0]} {args[1]} failed: {p.stderr.strip()}');return p.stdout.strip()
def sql_extra(cur,conn,out,root):
 import pyodbc
 qa=json.loads((out/'replay1/qa.json').read_text(encoding='utf8'));proof={};expected_views={'nonhouse':set(),'components':set()}
 for fname in ('056_electricity_complementary.sql','057_electricity_complementary_views.sql'):
  ddl=(root/'01-data-collection/database/schema'/fname).read_text(encoding='utf8')
  for batch in re.split(r'^GO\s*$',ddl,flags=re.M):
   if batch.strip():cur.execute(batch)
 conn.commit()
 for code,q in qa.items():
  table=q['table'];sid=q['source_id'];pin=q['sha256'];fields=cols(table);full='wds.'+table;sqlfields=','.join('['+f+']' for f in fields)
  cur.execute('INSERT INTO wds.data_sources(source_id,category,dataset_slug,official_url) VALUES (?,?,?,?)',sid,'electric-mobility','electricity-prices-'+code,q['source_url'])
  cur.execute('INSERT INTO wds.source_snapshots(source_id,snapshot_sha256,raw_file_path,retrieved_at,published_at) VALUES (?,?,?,?,NULL)',sid,pin,q['archive_name']+'!'+q['member'],q['retrieved_utc'][:19].replace('T',' '));conn.commit()
  with gzip.open(out/'replay1'/(code+'.csv.gz'),'rt',encoding='utf8',newline='') as f:
   reader=csv.reader(f);req(next(reader)==fields,'CSV header');rows=[tuple(r[:-3]+[None if r[-3]=='' else Decimal(r[-3]),int(r[-2]),int(r[-1])]) for r in reader]
  req(len(rows)==q['cells'],'CSV census');req(sha(gzip.decompress((out/'replay1'/(code+'.csv.gz')).read_bytes()))==q['csv_sha256'],'CSV pin')
  def audit():
   cur.execute('SELECT '+sqlfields+' FROM '+full+' WHERE source_id=? AND source_snapshot_sha256=? ORDER BY source_row,source_column',sid,pin);n=0
   while True:
    block=cur.fetchmany(5000)
    if not block:break
    got=[tuple(r) for r in block];req(got==rows[n:n+len(got)],'exact readback '+code);n+=len(got)
   req(n==len(rows),'count '+code);return n
  def load():
   n=cur.execute('SELECT COUNT_BIG(*) FROM '+full+' WHERE source_id=? AND source_snapshot_sha256=?',sid,pin).fetchone()[0]
   if n:audit();return 0
   cur.fast_executemany=True;sizes=[]
   for f in fields:
    if f=='value':sizes.append((pyodbc.SQL_DECIMAL,19,4))
    elif f in ('source_row','source_column'):sizes.append((pyodbc.SQL_INTEGER,0,0))
    else:sizes.append((pyodbc.SQL_VARCHAR,64,0))
   cur.setinputsizes(sizes);ins='INSERT INTO '+full+' ('+sqlfields+') VALUES ('+','.join('?' for _ in fields)+')'
   for i in range(0,len(rows),5000):cur.executemany(ins,rows[i:i+5000])
   cur.fast_executemany=False;cur.setinputsizes([]);audit();return len(rows)
  first=load();conn.commit();second=load();conn.commit();req((first,second)==(q['cells'],0),'idempotence');n=cur.execute('SELECT COUNT_BIG(*) FROM '+full+' e JOIN wds.source_snapshots s ON e.source_id=s.source_id AND e.source_snapshot_sha256=s.snapshot_sha256 WHERE e.source_id=?',sid).fetchone()[0];req(n==first,'lineage')
  probe=next(r for r in rows if r[-3] is not None);cur.execute('UPDATE '+full+' SET value=value+0.0001 WHERE source_id=? AND source_snapshot_sha256=? AND source_row=? AND source_column=?',sid,pin,probe[-2],probe[-1])
  try:audit()
  except ValueError as e:req('exact readback' in str(e),'unexpected mutation');conn.rollback()
  else:conn.rollback();raise ValueError('mutation accepted')
  audit();conn.commit();proof[code]=dict(first_load=first,second_load=second,exact_all_fields_twice=True,lineage=n,mutation_rollback=True)
  if code=='nrg_pc_205':
   bands={'MWH_LT20','MWH20-499','MWH500-1999','MWH2000-19999','MWH20000-69999','MWH70000-149999','MWH_GE150000','TOT_KWH'}
   expected_views['nonhouse']={(r[0],r[1],r[8],r[9],r[4],r[6],r[-4],r[-3]) for r in rows if r[4] in bands and r[7]=='EUR' and r[9]>='2007-S2' and r[-3] is not None}
  elif code.endswith('_c'):
   cls='household' if code=='nrg_pc_204_c' else 'non_household'
   expected_views['components'].update((r[0],r[1],cls,r[6],r[7],r[3],r[4],r[-4],r[-3]) for r in rows if r[5]=='EUR' and r[-3] is not None)
  print('ELECTRICITY_ADDITIVE_SQL_LOAD_PASS',code,first,second,flush=True)
 views={}
 for k,name in [('nonhouse','v_nonhousehold_electricity_eur_kwh'),('components','v_electricity_components_eur')]:
  actual=[tuple(r) for r in cur.execute('SELECT * FROM wds.'+name)];req(len(actual)==len(set(actual)) and set(actual)==expected_views[k],'view '+name);views[name]=len(actual)
 req(cur.execute('SELECT COUNT_BIG(*) FROM wds.v_household_electricity_eur_kwh').fetchone()[0]==7805,'household regression')
 for table in COLS:
  sid=next(q['source_id'] for q in qa.values() if q['table']==table)
  try:cur.execute('UPDATE wds.'+table+" SET source_snapshot_sha256=REPLICATE('0',64) WHERE source_id=? AND source_row=2 AND source_column=2",sid)
  except pyodbc.Error as e:req('547' in str(e),'unexpected FK error');conn.rollback()
  else:conn.rollback();raise ValueError('FK mutation accepted')
 totals={t:cur.execute('SELECT COUNT_BIG(*) FROM wds.'+t).fetchone()[0] for t in COLS};req(totals=={'electricity_nonhousehold_prices':287133,'electricity_price_components':267750,'electricity_historical_annex':133800},'table totals');req(cur.execute('SELECT COUNT_BIG(*) FROM wds.source_snapshots').fetchone()[0]==6,'snapshot total');req(cur.execute('SELECT COUNT_BIG(*) FROM wds.data_sources').fetchone()[0]==6,'source total');conn.commit();result=dict(table_totals=totals,source_snapshots=6,sources=proof,views=views,foreign_key_negative_checks=3,household_view=7805,total_additive=sum(x['first_load'] for x in proof.values()),persistent_database=False)
 dump(out/'additive_sql.json',result);print('ELECTRICITY_ADDITIVE_SQL_PASS',json.dumps(result,sort_keys=True),flush=True)

def archive(path,files):
 with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
  for f,n in sorted(files,key=lambda x:x[1]):
   info=zipfile.ZipInfo(n,date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o600<<16;z.writestr(info,f.read_bytes())
 with zipfile.ZipFile(path) as z:req(z.testzip() is None,'output CRC')
def publish(paths,target):
 # Existing release is reused only when every existing asset is byte-identical by API digest.
 p=subprocess.run(['gh','release','view',TAG,'--repo',REPO],capture_output=True)
 if p.returncode:command('gh','release','create',TAG,'--repo',REPO,'--target',target,'--title','Electricity post-S09 source and normalized archives','--notes','Private research source snapshots and reproducible normalized exports; SQL evidence separate.')
 endpoint='repos/'+REPO+'/releases/tags/'+TAG
 def assets():return {x['name']:x for x in json.loads(command('gh','api',endpoint))['assets']}
 known=assets()
 for p in paths:
  if p.name not in known:command('gh','release','upload',TAG,str(p),'--repo',REPO)
  else:req(known[p.name]['digest']=='sha256:'+digest(p),'existing asset digest')
 known=assets();result=[]
 for p in paths:
  a=known[p.name];req(a['size']==p.stat().st_size and a['digest']=='sha256:'+digest(p),'remote digest');result.append(dict(name=p.name,asset_id=a['id'],bytes=a['size'],sha256=digest(p),url=a['browser_download_url']))
 return result

def main():
 p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);p.add_argument('--historical',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--dataset',type=Path);p.add_argument('--target');p.add_argument('--offline-only',action='store_true');a=p.parse_args();a.out=a.out.resolve();req(not a.out.exists(),'fresh out');a.out.mkdir(parents=True)
 baseline=a.dataset/'raw/nrg_pc_204_2026-11-26.tsv.gz' if a.dataset else None
 for n in ('replay1','replay2'):build(a.package,a.historical,a.out/n,baseline)
 files=sorted(f.name for f in (a.out/'replay1').iterdir());req(all((a.out/'replay1'/f).read_bytes()==(a.out/'replay2'/f).read_bytes() for f in files),'double replay');print('ELECTRICITY_TWO_REPLAYS_PASS',flush=True)
 if a.offline_only:return
 req(a.dataset is not None and a.target,'dataset and target');root=a.dataset.parents[2];req(command('git','-C',str(root),'rev-parse','HEAD')==a.target,'commit pin')
 import pyodbc
 req('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC 18');req(command('docker','info','--format','{{.OSType}}')=='linux','Docker Linux')
 # Reuse the certified baseline runner in the SAME temporary DB; insert extension after its regression.
 src=(a.dataset/'run_electricity_sql_local.py').read_text(encoding='utf8');raw=src.encode();req(hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()=='4e5d7283515eea063664c3d66d415a147b7942c9','baseline runner pin');anchor='audit();conn.commit();evidence='
 req(src.count(anchor)==1,'baseline runner anchor');src=src.replace(anchor,'audit();conn.commit();sql_extra(cur,conn,OUT,ROOT);evidence=')
 anchor="(p/'sql_integration_evidence.json').write_text";req(src.count(anchor)==1,'evidence anchor');src=src.replace(anchor,"(OUT/'baseline_sql.json').write_text")
 prefix='import sys\nfrom pathlib import Path\nsys.path.insert(0,'+repr(str(a.dataset))+')\nsys.path.insert(0,'+repr(str(Path(__file__).resolve().parent))+')\nfrom electricity_final import sql_extra\nOUT=Path('+repr(str(a.out))+')\n'
 gen=a.out/'generated_sql_runner.py';gen.write_bytes((prefix+src).encode());subprocess.run([sys.executable,str(gen)],check=True)
 norm=a.out/'WDS_ELECTRICITY_ADDITIVE_NORMALIZED_20261202.zip';archive(norm,[(a.out/'replay1'/f,f) for f in files]);release=publish([a.package,a.historical,norm],a.target);dump(a.out/'release_evidence.json',release)
 ev=a.out.parent/(a.out.name+'_EVIDENCE.zip');archive(ev,[(a.out/f,f) for f in ('baseline_sql.json','additive_sql.json','release_evidence.json','generated_sql_runner.py')]+[(a.out/'replay1'/f,f) for f in ('qa.json','historical_overlap.json')]);print('ELECTRICITY_ALL_STEPS_PASS',ev,digest(ev),flush=True)
if __name__=='__main__':main()
