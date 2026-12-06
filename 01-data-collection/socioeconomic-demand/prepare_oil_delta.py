#!/usr/bin/env python3
"""Normalize only the 2026-12-05 oil refresh delta, preserving both raw cell tokens."""
import argparse, csv, gzip, hashlib, io, json, re, sqlite3, zipfile
from collections import Counter
from decimal import Decimal
from pathlib import Path
PIN='87396f19c25b0e3ede50aaa06e0fb483adc7b96c4656e7e1ef95be1862ca8cda'
SOURCE='FUEL_MARKET__OIL_IMPORTS_STOCKS'
SPEC={'nrg_stk_oilm':('8dac7006fe8b52946dafe1dc94822949d01b7d2ac5d6b131b42b47ac5e419e19','004ee067af7519f7b34a46b79c6f83d7ec2c4d3fb0e8fb09bbb2be261ecfbacc',38365,37915,450),'nrg_ti_oilm':('c517110aa35957707b66b714f24ffc138976099938bc2c425a8d731e030adf41','4ad8a67ebd8a65689d0f9087c6f72adfcddaef7ab9b29840998e88c42ce9d594',113157,112914,243)}
COLS=('source_id','old_sha','new_sha','dataset_code','original_series_key','period_start','geo_code','product_code','unit_code','stock_flow_code','partner_code','change_kind','old_state','old_numeric_text','old_flag','old_tsv_row','old_raw_cell','new_numeric_text','new_flag','new_tsv_row','new_raw_cell','new_decimal')
TOKEN=re.compile(r'(:|[+-]?\d+(?:\.\d+)?)(?:\s+([^\s]+))?\Z')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def token(s):
    m=TOKEN.fullmatch(s.strip());require(m and (m[2] or '') in ('','p'),'native token');return m[1],m[2] or ''
def convert(code,x):
    old,new,*_=SPEC[code];k=x['native_series'];parts=k.split(',');require(len(parts)==5 and parts[0]=='M' and parts[3]=='THS_T','series key')
    _,a,b,unit,geo=parts;flow,product,partner=(a,b,'') if code=='nrg_stk_oilm' else ('',a,b)
    require(all(len(s)<=n for s,n in ((k,140),(geo,16),(product,24),(flow,40),(partner,24))) and all(parts),'key width')
    t=x['period'];require(re.fullmatch(r'2026-(0[789]|10)',t),'period scope');ov,of=token(x['old_cell']);nv,nf=token(x['new_cell']);require(nv!=':' and of==nf,'state/flag')
    kind=x['change_kind'];require((kind=='missing_to_numeric' and ov==':') or (kind=='numeric_value_change' and ov!=':' and Decimal(ov)!=Decimal(nv)),'transition')
    v=Decimal(nv);dec=format(v,'.6f');require(Decimal(dec)==v and abs(v)<Decimal(10)**24,'DECIMAL(30,6) projection');require(ov==':' or (Decimal(format(Decimal(ov),'.6f'))==Decimal(ov) and abs(Decimal(ov))<Decimal(10)**24),'old decimal projection')
    require(int(x['old_tsv_row'])>=2 and int(x['new_tsv_row'])>=2 and len(ov)<=40 and len(nv)<=40 and max(len(x['old_cell']),len(x['new_cell']))<=80,'lineage width')
    return (SOURCE,old,new,code,k,t+'-01',geo,product,unit,flow,partner,kind,'missing' if ov==':' else 'numeric',ov,of,x['old_tsv_row'],x['old_cell'],nv,nf,x['new_tsv_row'],x['new_cell'],dec)
def check_roundtrip(rows):
    # Local SQLite proof of exact normalized row storage only, not a SQL Server gate.
    db=sqlite3.connect(':memory:');names=','.join(COLS);params=','.join('?' for _ in COLS);db.execute('CREATE TABLE d('+','.join(c+' TEXT NOT NULL' for c in COLS)+',PRIMARY KEY(dataset_code,original_series_key,period_start,new_sha))')
    db.executemany('INSERT INTO d VALUES('+params+')',rows);order=' ORDER BY dataset_code,original_series_key COLLATE BINARY,period_start,new_sha';expected=sorted(rows,key=lambda x:(x[3],x[4],x[5],x[2]));require(db.execute('SELECT '+names+' FROM d'+order).fetchall()==expected,'exact local readback');db.commit()
    db.executemany('INSERT OR IGNORE INTO d VALUES('+params+')',rows);require(db.execute('SELECT '+names+' FROM d'+order).fetchall()==expected,'repeat unchanged');db.rollback()
    try:db.execute('INSERT INTO d VALUES('+params+')',rows[0]);raise AssertionError('duplicate accepted')
    except sqlite3.IntegrityError:db.rollback()
    require(db.execute('SELECT count(*) FROM d').fetchone()[0]==len(rows),'count after conflict');db.close()
def run(evidence,out):
    require(digest(evidence)==PIN,'evidence pin');out.mkdir(parents=True,exist_ok=True);rows=[];counts={}
    with zipfile.ZipFile(evidence) as z:
        q=json.loads(z.read('oil/oil_revision_qa.json'))
        for code,(old,new,n,added,revised) in sorted(SPEC.items()):
            b=z.read('oil/'+code+'_changes.csv.gz');r=q['results'][code];require(hashlib.sha256(b).hexdigest()==r['changes_sha256'] and r['old_sha256']==old and r['new_sha256']==new,'delta provenance');c=Counter()
            with gzip.GzipFile(fileobj=io.BytesIO(b)) as g,io.TextIOWrapper(g,encoding='utf-8',newline='') as f:
                for x in csv.DictReader(f):rows.append(convert(code,x));c[x['change_kind']]+=1
            require(c=={'missing_to_numeric':added,'numeric_value_change':revised} and sum(c.values())==n,'transition census');counts[code]=dict(c)
    require(len(rows)==151522 and len({(r[2],r[3],r[4],r[5]) for r in rows})==len(rows),'unique delta keys');rows.sort(key=lambda x:(x[3],x[4],x[5],x[2]));check_roundtrip(rows)
    p=out/'oil_delta.csv.gz'
    with p.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g,io.TextIOWrapper(g,encoding='utf-8',newline='') as t:
        w=csv.writer(t,lineterminator='\n');w.writerow(COLS);w.writerows(rows)
    report={'status':'OIL_DELTA_NORMALIZED_LOCAL_ROUNDTRIP_PASS','evidence_sha256':PIN,'rows':len(rows),'counts':counts,'csv_sha256':digest(p),'local_sqlite_exact_readback':'PASS','local_repeat_no_change':'PASS','local_duplicate_rejected':'PASS','sql_server':'NOT_RUN'}; (out/'oil_delta_qa.json').write_bytes((json.dumps(report,indent=2,sort_keys=True)+'\n').encode());print(json.dumps(report,sort_keys=True))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--evidence',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.evidence,a.out)
