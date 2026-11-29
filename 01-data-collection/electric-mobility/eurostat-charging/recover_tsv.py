#!/usr/bin/env python3
"""Optional alternate official serialization; never replace frozen JSON-stat facts."""
import csv,datetime as dt,decimal,gzip,io,json,urllib.request
from pathlib import Path
from normalize_eurostat import CODES,sha,write_json
D=decimal.Decimal
root=Path(__file__).resolve().parent
with (root/'processed/eurostat_charging_all.csv').open(encoding='utf8',newline='') as f: rows=list(csv.DictReader(f))
results=[];dest=root/'raw'/'recovery';dest.mkdir(exist_ok=True)
for n in CODES:
 url=f'https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/{n}?format=TSV&compressed=true';result={'dataset':n,'url':url,'retrieved_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'scope':'alternate format only; not used by frozen SQL'}
 try:
  req=urllib.request.Request(url,headers={'User-Agent':'WDS academic reproducibility/1.0','Accept-Encoding':'identity'})
  with urllib.request.urlopen(req,timeout=20) as response:
   b=response.read(10_000_001);result['final_url']=response.geturl();result['http_status']=response.status
  if len(b)>10_000_000:raise ValueError('unexpected size')
  name=n+('.tsv.gz' if b.startswith(b'\x1f\x8b') else '.tsv');(dest/name).write_bytes(b);result.update(path='raw/recovery/'+name,sha256=sha(b),bytes=len(b));text=(gzip.decompress(b) if name.endswith('.gz') else b).decode('utf-8-sig');reader=csv.reader(io.StringIO(text),delimiter='\t');header=next(reader);axes=header[0].split('\\')[0].split(',');years=[s.strip() for s in header[1:]];member='tra_infr' if n==CODES[0] else 'power'
  if set(axes)!={'freq',member,'geo','unit'} or len(axes)!=4 or len(set(years))!=len(years):raise ValueError('unexpected TSV axes')
  actual={}
  for line in reader:
   if len(line)!=len(header):raise ValueError('ragged TSV')
   codes=dict(zip(axes,line[0].split(',')));base=(codes['freq'],codes[member],codes['geo'],codes['unit'])
   for year,cell in zip(years,line[1:]):
    tokens=cell.split();val=tokens[0] if tokens else ':';flag=' '.join(tokens[1:]);key=(*base,year)
    if key in actual:raise ValueError('duplicate TSV key')
    if val!=':' or flag:actual[key]=(None if val==':' else D(val),flag)
  expected={(r['frequency'],r['member_code'],r['geo'],r['unit'],r['observation_year']):(D(r['value']) if r['value'] else None,r['source_flag']) for r in rows if r['dataset_code']==n and (r['value'] or r['source_flag'])};diff=[str(k) for k in sorted(set(expected)|set(actual)) if expected.get(k)!=actual.get(k)];result.update(status='MATCH' if not diff else 'DIFFERENT_OR_NEW_VINTAGE',difference_count=len(diff),first_20_differences=diff[:20],numeric_or_flagged_keys=len(actual))
 except Exception as e:result.update(status='UNAVAILABLE_OR_UNPARSED',error=str(e))
 results.append(result);print('TSV_RECOVERY',n,result['status'],flush=True)
write_json(root/'processed'/'tsv_recovery.json',results)
