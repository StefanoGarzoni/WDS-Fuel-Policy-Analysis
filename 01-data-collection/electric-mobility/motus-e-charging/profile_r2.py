#!/usr/bin/env python3
"""Verify both archives; supplement R1 with exact historical workbook cells and inspected figures."""
import argparse,collections,csv,datetime as dt,hashlib,io,json,re,zipfile
from pathlib import Path
from decimal import Decimal as D
from profile_motus_workbooks import sheets,sha,require,BASE
R2='f68b7a85943ee67a1dd23ba0ff035d1521b75323b3c909ded0d8fe486ea10bea'
MONTH=dict(zip('gen feb mar apr mag giu lug ago set ott nov dic'.split(),range(1,13)))
REGIONS='Abruzzo|Basilicata|Calabria|Campania|Emilia-Romagna|Friuli-Venezia Giulia|Lazio|Liguria|Lombardia|Marche|Molise|Piemonte|Puglia|Sardegna|Sicilia|Toscana|Trentino-Alto Adige|Umbria|Valle d’Aosta|Veneto'.split('|')
def period(raw):
 if re.fullmatch(r'\d+(?:\.0+)?',raw):
  n=D(raw);require(n==n.to_integral_value() and 40000<=n<=50000,'date serial');return (dt.date(1899,12,30)+dt.timedelta(days=int(n))).strftime('%Y-%m')
 if re.fullmatch(r'20\d\d-\d\d',raw):return raw
 m=re.fullmatch(r'([a-z]{3})-(\d\d)',raw.lower());require(m and m[1] in MONTH,'date label '+raw);return f'20{m[2]}-{MONTH[m[1]]:02d}'
def write(path,rows):
 with path.open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def main():
 p=argparse.ArgumentParser();p.add_argument('--archives',nargs=2,type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
 refs=[];objects={};recover=[]
 for i,(path,h) in enumerate(zip(a.archives,(BASE,R2))):
  with path.open('rb') as f:require(hashlib.file_digest(f,'sha256').hexdigest()==h,'archive SHA')
  with zipfile.ZipFile(path) as z:
   require(z.testzip() is None,'archive CRC');m=json.loads(z.read('manifest.json'))
   if i:require(m['base_sha256']==BASE and m['summary']['acquired']==58 and not m['summary']['missing'],'recovery status')
   for r in m['references']:
    b=z.read(r['path']);require(sha(b)==r['sha256'] and len(b)==r['bytes'],'manifest reference');refs.append(dict(archive=path.name,archive_sha256=h,**r));objects[r['sha256']]=b
    if i and r['url'].endswith('.xlsx'):recover.append(r)
 require(len(refs)==359 and len(recover)==2,'reference census')
 raw=[];facts=[]
 for r in sorted(recover,key=lambda r:r['sha256']):
  for name,member,cells in sheets(objects[r['sha256']]):
   for c in cells.values():raw.append(dict(snapshot_sha256=r['sha256'],sheet=name,member=member,**c))
   for col in 'BCDEFGH':
    header=cells.get(col+'1',{}).get('decoded')
    if header is None:continue
    for i,metric in [(2,'installed_public_stations'),(3,'installed_public_points'),(4,'reported_cagr_fraction'),(5,'reported_growth_from_sep2019_fraction')]:
     addr=col+str(i);c=cells.get(addr)
     if not c:continue
     token=c['decoded'];require(D(token).is_finite(),'numeric token')
     facts.append(dict(snapshot_sha256=r['sha256'],sheet=name,address=addr,original_period=header,period_label=period(header),geography='Italia',metric=metric,original_label=cells['A'+str(i)]['decoded'],original_value=token,formula=c['formula'] or ''))
 require(len(raw)==50 and len(facts)==28,'recovery workbook census')
 with (a.out/'recovery_workbook_cells.jsonl').open('w',encoding='utf8',newline='\n') as f:
  for x in raw:f.write(json.dumps(x,ensure_ascii=False,sort_keys=True)+'\n')
 write(a.out/'recovery_workbook_observations.csv',facts)
 by=collections.defaultdict(list)
 for r in refs:by[r['sha256']].append(r)
 inventory=[]
 for h,rs in sorted(by.items()):
  suffix=Path(rs[0]['url']).suffix.lower();inventory.append(dict(sha256=h,kind=rs[0]['kind'],extension=suffix,bytes=rs[0]['bytes'],occurrences=len(rs),urls=sorted({r['url'] for r in rs})))
 (a.out/'object_inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 summary=dict(references=len(refs),unique_objects=len(objects),unique_xlsx=sum(x['extension']=='.xlsx' for x in inventory),unique_images=sum(x['extension'] in ('.png','.jpg') for x in inventory),unique_pdf=sum(x['extension']=='.pdf' for x in inventory),recovery_workbook_cells=len(raw),recovery_workbook_positions=len(facts),periods=sorted({x['period_label'] for x in facts}),formula_cells=sum(x['formula'] is not None for x in raw),hashes={n:sha((a.out/n).read_bytes()) for n in ['recovery_workbook_cells.jsonl','recovery_workbook_observations.csv','object_inventory.json']})
 (a.out/'r2_profile.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8');print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
