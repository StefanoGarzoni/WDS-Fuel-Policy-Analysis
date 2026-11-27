#!/usr/bin/env python3
"""Add separately sourced historical note/ISTAT lineage to the scoped fleet facts."""
import argparse,csv,json,zipfile,hashlib,collections,io
from pathlib import Path
from profile_recovered import BASE,REC,archive,require,file_sha,sha
from prepare_aci_full import key
from build_aci_sql_exports import FACT_FIELDS,SID,ISTAT
EARLY='9ce86cf6be7c4c26283dc59b98763aaddb9766524cbf2993b9f143483751d5b5'
NOTE04='1472fc3f340230871ef2bcc023e897b2d076c9d79128e08e081d574296db0a36'
NOTE06='0ce10848b31dfdb1242a9820c61f652529fb734ac90916222e4e9145911da7d7'
ISTATPDF='035985f419d9383f2298d023a6763ce22b625ffe82e5b74f156c3f7bff0b0041'
FUEL=["BENZINA","BENZINA O GAS LIQUIDO","BENZINA O METANO","ELETTRICITA'","GASOLIO","ALTRO","TOTALE AUTOVETTURE"]
# Table 3, 2004 DOC (antiword text, line-wrapped thousands concatenated) and 2006 PDF p.7.
NOTE_VALUES={1995:[25768890,1165540,267737,151,3099106,None,30301424],1996:[25502961,1121730,198292,264,3069116,18569,29910932],1997:[25563591,1119227,208814,333,3246371,16578,30154914],1998:[26023961,1177913,229728,422,3608110,15870,31056004],1999:[26386617,1253774,256739,548,4132262,8351,32038291],2000:[26194597,1291826,289101,608,4797509,10174,32583815],2001:[26073783,1293248,319629,790,5541902,9677,33239029],2002:[25758674,1198243,335382,928,6403624,9302,33696851],2003:[25521673,1041496,304644,1117,7433143,8373,34302073],2004:[24100251,975239,315629,1203,8572272,8553,33964594],2005:[23525284,977348,344734,1242,9811036,7841,34667485],2006:[22913649,992132,375351,1244,11007108,7798,35297282]}
def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--early',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--exports',type=Path,required=True);a=p.parse_args();out=a.exports
 with (a.source/'aci_snapshots.csv').open(encoding='utf8',newline='') as f:meta=list(csv.DictReader(f))
 with (a.source/'aci_sheets.csv').open(encoding='utf8',newline='') as f:sheets={r['sheet_id']:r for r in csv.DictReader(f)}
 with (out/'aci_vehicle_fleet.csv').open(encoding='utf8',newline='') as f:rows=list(csv.DictReader(f))
 for r in rows:r['source_locator']=sheets[r['source_sheet_id']]['sheet_name'] if r['source_sheet_id'] else 'PDF p.90, printed p.276, table 14.4'
 residuals=[]
 with archive(a.base,BASE)[0] as z:
  m=json.loads(z.read('manifest.json'))
  for sh,start,end,locator in [(NOTE04,1995,2004,'Nota Metodologica e considerazioni.doc!Tab. 3'),(NOTE06,1997,2006,'PDF p.7!Tab. 3')]:
   r=next(r for r in m['attachments'] if r['sha256']==sh)
   meta.append(dict(source_id=SID,snapshot_sha256=sh,archive_sha256=BASE,archive_name=a.base.name,raw_file_path=r['path'],url=r.get('final_url',r['url']),retrieved_utc=r.get('retrieved_utc')))
   for y in range(start,end+1):
    values=NOTE_VALUES[y];delta=values[-1]-sum(v for v in values[:-1] if v is not None)
    if delta:residuals.append({'snapshot':sh,'year':y,'delta':delta})
    for j,(label,v) in enumerate(zip(FUEL,values),1):
     d=dict(zip(FACT_FIELDS,[SID,sh,key(sh,'table3',y,j),'',j,y-start+1,y,y,'national','','ITALIA','AUTOVETTURE',label,'methodological_note_as_reported','vehicle_stock','vehicles','blank' if v is None else 'numeric','' if v is None else str(v),'' if v is None else str(v),'source_total_residual' if j==7 and delta else '']));d['source_locator']=locator;rows.append(d)
 require(file_sha(a.early)==EARLY,'early comparison archive hash')
 with zipfile.ZipFile(a.early) as z:
  require(z.testzip() is None,'early archive CRC');m=json.loads(z.read('manifest.json'));r=next(r for r in m['attachments'] if r.get('sha256')==ISTATPDF);require(sha(z.read(r['path']))==ISTATPDF,'ISTAT PDF hash');meta.append(dict(source_id=ISTAT,snapshot_sha256=ISTATPDF,archive_sha256=EARLY,archive_name=a.early.name,raw_file_path=r['path'],url=r['url'],retrieved_utc=r.get('retrieved_utc')))
 require(len(rows)==30485 and len(meta)==63,'scope census');require(len({(r['source_id'],r['fact_id']) for r in rows})==len(rows),'fact key');require(len({(r['source_id'],r['snapshot_sha256']) for r in meta})==len(meta),'snapshot key')
 for path,data in [(out/'aci_vehicle_fleet_final.csv',rows),(out/'aci_snapshots_final.csv',meta)]:
  with path.open('w',encoding='utf8',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 qa={'facts':len(rows),'snapshots':len(meta),'source_counts':dict(collections.Counter(r['source_id'] for r in rows)),'state_counts':dict(collections.Counter(r['cell_state'] for r in rows)),'note_cells':140,'note_residuals':residuals,'limits':'note table values transcribed from 2004 DOC text and 2006 PDF; original DOC formatting and 2005 image-only table retained outside normalized facts','hashes':{n:file_sha(out/n) for n in ['aci_vehicle_fleet_final.csv','aci_snapshots_final.csv']}}
 (out/'final_fact_summary.json').write_text(json.dumps(qa,indent=2)+'\n',encoding='utf8');print(json.dumps(qa))
if __name__=='__main__':main()
