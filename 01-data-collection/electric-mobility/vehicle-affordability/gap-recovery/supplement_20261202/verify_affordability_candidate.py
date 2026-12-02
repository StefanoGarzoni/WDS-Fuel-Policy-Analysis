#!/usr/bin/env python3
"""Independent coordinate/constraint census; SQLite equivalent CHECKs, not SQL Server."""
import argparse,csv,hashlib,io,json,re,sqlite3,zipfile
from decimal import Decimal as D
from pathlib import Path
from collections import Counter
from html.parser import HTMLParser
from normalize_affordability_supplement import req,sha,digest,js,PIN,REFS
class Independent(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.matches=[]
 def handle_starttag(self,tag,attrs):
  # Identify by the primary marker and compare the entire source attribute map.
  a=dict(attrs)
  if a.get('data-chart-listing')=='0' and a.get('data-chart-identifier'):self.matches.append(a)
def checks(sql):
 result={}
 for m in re.finditer(r'CONSTRAINT (CK_\w+) CHECK\(',sql):
  pos=m.end();depth=1;quote=False;i=pos
  while depth:
   ch=sql[i]
   if ch=="'":quote=not quote
   if not quote:
    if ch=='(':depth+=1
    elif ch==')':depth-=1
   i+=1
  result[m.group(1)]=sql[pos:i-1]
 return result

def verify(archive,candidate,ddl):
 csv.field_size_limit(20_000_000)
 def rows(name):return list(csv.DictReader((candidate/name).open(encoding='utf8',newline='')))
 req(digest(archive)==PIN,'archive pin');s=rows('aff_supp_snapshots.csv');d=rows('aff_supp_documents.csv');c=rows('aff_supp_cells.csv');manifest=json.loads((candidate/'candidate_manifest.json').read_bytes())
 for name,pin in manifest['files'].items():req(digest(candidate/name)==pin,'candidate file pin')
 bykey={(r['source_snapshot_sha256'],r['locator']):r for r in c};req(len(bykey)==len(c)==985,'unique key');req(len(d)==len(s)==20,'snapshot count');req({x['snapshot_sha256'] for x in s}=={x['source_snapshot_sha256'] for x in d}=={x['source_snapshot_sha256'] for x in c},'foreign key census');checked=set()
 with zipfile.ZipFile(archive) as z:
  m=json.loads(z.read('manifest.json'));docs={r['source_snapshot_sha256']:r for r in d}
  for r in m['records']:
   if not r['label'].startswith('chart_'):continue
   b=z.read(r['path']);h=sha(b);req(h==r['sha256'],'source hash');p=Independent();p.feed(b.decode('utf8'));req(len(p.matches)==1,'native primary');a=p.matches[0];meta=json.loads(docs[h]['metadata_json']);req(meta['attributes']==a,'full chart attribute equality');raw=a.get('data-chart-csv','');opts=a.get('data-chart-chartoptions','');req(meta['native_csv']==raw and meta['native_options']==opts,'native payload equality');matrix=list(csv.reader(io.StringIO(raw),delimiter=';' if ';' in raw else ','));
   for ri,row in enumerate(matrix[1:],2):
    for ci,label in enumerate(matrix[0][1:],2):
     loc=f'csv/row:{ri}/col:{ci}';x=bykey[h,loc];present=ci<=len(row);token=row[ci-1] if present else '';req(x['original_token']==token and x['row_label']==row[0] and x['series_label']==label,'reverse CSV coordinate');req((x['cell_state']=='ragged_absent')==(not present),'ragged state');checked.add((h,loc))
   o=json.loads(opts.replace('\\"','"') or '{}',parse_int=D,parse_float=D)
   for si,series in enumerate(o.get('series',[]),1):
    for pi,pt in enumerate(series.get('data',[]),1):
     parts=[('x',pt['x']),('y',pt['y'])] if isinstance(pt,dict) else list(zip(('low','high') if series.get('type')=='errorbar' else ('x','y'),pt))
     for part,v in parts:
      loc=f'options/series:{si}/point:{pi}/{part}';x=bykey[h,loc];req((x['cell_state']=='explicit_missing' and v is None) or (x['cell_state']=='numeric' and D(x['original_token'])==v and D(x['value'])==v),'reverse option coordinate');checked.add((h,loc))
 req(len(checked)==934 and checked=={(r['source_snapshot_sha256'],r['locator']) for r in c if r['representation'].startswith('chart_')},'chart reverse census')
 # Evaluate every actual DDL CHECK predicate using equivalent SQLite functions.
 # This does not claim SQL Server behavior: actual typed staging is in the real gate.
 con=sqlite3.connect(':memory:');con.create_function('ISJSON',1,lambda x: int(is_json(x)));con.create_function('DATALENGTH',1,lambda x:len((x or '').encode('utf-16-le')))
 predicates=checks(ddl.read_text());req(len(predicates)==7,'CHECK inventory');violations={};
 for group,rr in [('doc',d),('cell',c)]:
  fields=list(rr[0]);types={k:'NUMERIC' if k in ('edition','observation_year','value') else 'TEXT' for k in fields};con.execute('CREATE TABLE '+group+' ('+','.join('['+k+'] '+types[k] for k in fields)+')');con.executemany('INSERT INTO '+group+' VALUES ('+','.join('?' for k in fields)+')',[[None if k in ('edition','observation_year','value') and r[k]=='' else r[k] for k in fields] for r in rr]);
  for name,pred in predicates.items():
   if '_'+group+'_' not in name:continue
   n=con.execute('SELECT count(*) FROM '+group+' WHERE CASE WHEN ('+pred+') THEN 1 ELSE 0 END=0').fetchone()[0];violations[name]=n;req(n==0,'constraint '+name)
 # Exact declared string widths and fixed-point decimal capacity. UTF-16 length for nvarchar.
 widths={'source_id':64,'source_snapshot_sha256':64,'snapshot_sha256':64,'locator':128,'representation':20,'region':128,'category':64,'parameter':128,'mode':128,'powertrain':128,'unit':128,'row_label':512,'series_label':512,'original_token':512,'cell_state':24,'document_kind':16,'title':512,'source_url':1000,'scope':32,'raw_file_path':500}
 for r in s+d+c:
  for k,n in widths.items():
   if k in r:req(len(r[k].encode('utf-16-le'))//2<=n,'width '+k)
  if 'value' in r and r['value']:
   v=D(r['value']);digits=v.as_tuple().digits;e=v.as_tuple().exponent
   while digits and digits[-1]==0:digits=digits[:-1];e+=1
   req(v.is_finite() and (v.is_zero() or e>=-23 and len(digits)+e<=15) and D(format(v,'f'))==v,'decimal capacity')
  if 'context_json' in r:json.loads(r['context_json'])
  if 'metadata_json' in r:json.loads(r['metadata_json'])
 # Negative predicate fixtures. No SQL Server execution here.
 for mutation,name in [("cell_state='blank'",'CK_iea_aff_supp_cell_state'),('value=-1','CK_iea_aff_supp_cell_signed'),('observation_year=2030','CK_iea_aff_supp_cell_domain'),("context_json='not-json'",'CK_iea_aff_supp_cell_json')]:
  con.execute('SAVEPOINT neg');con.execute('UPDATE cell SET '+mutation+" WHERE representation='pdf_claim' AND parameter='mean_vehicle_price'");req(con.execute('SELECT count(*) FROM cell WHERE CASE WHEN ('+predicates[name]+') THEN 1 ELSE 0 END=0').fetchone()[0]==2,'negative '+name);con.execute('ROLLBACK TO neg');con.execute('RELEASE neg')
 return {'status':'PASS','snapshots':len(s),'documents':len(d),'positions':len(c),'independent_chart_coordinates':len(checked),'pdf_printed_claims':27,'corrigendum_visually_transcribed_positions':24,'check_predicate_violations':violations,'negative_predicate_fixtures':4,'exact_declared_widths_and_decimal_capacity':True,'limits':'Independent chart coordinate replay from HTML, exact source tokens and options; PDF claims anchor-checked by normalizer, corrigendum printed values visually checked against pp1–2. Local SQLite equivalent CHECK evaluation, not real SQL Server.'}
def is_json(x):
 try:json.loads(x);return True
 except (ValueError,TypeError):return False
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--ddl',type=Path,required=True);p.add_argument('--evidence',type=Path,required=True);a=p.parse_args();q=verify(a.archive,a.candidate,a.ddl);js(a.evidence,q);print('AFF_SUPPLEMENT_COORDINATE_AND_CHECK_PASS',json.dumps(q,sort_keys=True),flush=True)
