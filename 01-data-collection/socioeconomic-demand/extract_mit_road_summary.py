#!/usr/bin/env python3
"""Extract printed road-change cells from eight visually reviewed MIT summary tables."""
import argparse, collections, csv, hashlib, json, re, zipfile
from pathlib import Path
import fitz
PIN='629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b'
SPEC={'mit_2025q3':('d9951ef3e7dd55190a29a88501b5b646e13a6ce1a948aa4013b427ead1e26784',15,16,2025,9),'mit_2025q4':('96204f6cff53d61ee1c217d00873688eda4d722d686111b32bdeb1951e9e31d2',17,18,2025,12),'mit_2026q1':('260f6a48825c34e6c32cd7d68843b2cf073a3918d0f5f90e81b0d624b4488f30',16,17,2026,3),'mit_2026q2':('8a86a38e7b3ecf7f95172740a9f7bf89a6cf07e99f69ad11148cc2d007291f46',16,17,2026,6)}
COLS=('source_id','snapshot_sha256','report','page','table','network','vehicle_class','underlying_unit','year','end_month','benchmark_year','benchmark_end_month','comparison','raw_percent','value_percent','bbox_pdf_points')
PERCENT=re.compile(r'[+-]?\d+%')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(p,out):
    require(digest(p)==PIN,'archive pin');out.mkdir(parents=True,exist_ok=True);rows=[];keys=set();same=collections.defaultdict(list)
    with zipfile.ZipFile(p) as z:
        m=json.loads(z.read('manifest.json'));require(m['receipts']==json.loads(z.read('receipts.json')),'receipts')
        for fam,(pin,prev,base,last,month) in sorted(SPEC.items()):
            rs=[r for r in m['receipts'].values() if r['family']==fam and r['status']=='OK' and r['kind']=='pdf'];require(len(rs)==1,'report receipt');r=rs[0];b=z.read(r['path']);require(sha(b)==r['sha256']==pin and len(b)==r['size_bytes'],'report pin');n=last-2019
            with fitz.open(stream=b,filetype='pdf') as pdf:
                for page_no,comparison in ((prev,'previous_year'),(base,'base_2019')):
                    page=pdf[page_no-1];text=page.get_text();require(('RISPETTO ALL’ANNO PRECEDENTE' if comparison=='previous_year' else 'RISPETTO AL 2019') in text,'table title');table=re.search(r'TABELLA (E\.\d+):',text).group(1);head=text.split('Var. %',1)[1].split('*\n',1)[0];axis=re.findall(r'(20\d\d)\s*[–-]\s*(20\d\d)',head);require(axis==[(str(y),str(y-1 if comparison=='previous_year' else 2019)) for y in range(last,2019,-1)],'year labels');require(month==12 or {3:'(gen-mar)',6:'(gen-giu)',9:'(gen-set)'}[month] in head,'partial period')
                    body=text.split('*\n',1)[1].split('AUTOBUS',1)[0];tokens=PERCENT.findall(body);require(len(tokens)==5*n and body.count('AUTOSTRADE')==2 and body.count('ANAS')==3,'road rows');words=[w for w in page.get_text('words') if PERCENT.fullmatch(w[4])][:5*n];require([w[4] for w in words]==tokens,'text/word identity');order=['motorway','anas'] if last==2026 else ['anas','motorway'];labels=[(order[i],v) for v in ('light','heavy') for i in range(2)]+[('anas','bus')]
                    for i,(network,vehicle) in enumerate(labels):
                        ww=words[i*n:(i+1)*n];require(max(w[1] for w in ww)-min(w[1] for w in ww)<1 and all(a[0]>b[0] for a,b in zip(ww,ww[1:])),'row geometry/column order')
                        for j,w in enumerate(ww):
                            y=last-j;mo=month if y==last else 12;ref=y-1 if comparison=='previous_year' else 2019;k=(fam,network,vehicle,y,mo,comparison);require(k not in keys,'duplicate native evidence key');keys.add(k);v=w[4];row=('SOCIOECONOMIC_DEMAND__TRAFFIC_ACTIVITY',pin,fam,str(page_no),table,network,vehicle,'vehicle_km' if network=='motorway' else 'average_daily_traffic',str(y),str(mo),str(ref),str(mo),comparison,v,str(int(v[:-1])),','.join(f'{x:.3f}' for x in w[:4]));rows.append(row);same[network,vehicle,y,mo,ref,mo].append(row)
    require(len(rows)==260,'position census');p=out/'mit_road_summary.csv'
    with p.open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(COLS);w.writerows(rows)
    with p.open(encoding='utf-8',newline='') as f:
        rr=csv.reader(f);require(tuple(next(rr))==COLS and [tuple(x) for x in rr]==rows,'exact readback')
    q={'status':'MIT_SELECTED_ROAD_SUMMARY_PASS','positions':len(rows),'report_count':4,'table_count':8,'comparison_keys':len(same),'equal_payload_keys':sum(len({r[14] for r in g})==1 for g in same.values()),'discordant_comparison_keys':sum(len({r[14] for r in g})>1 for g in same.values()),'csv_sha256':digest(p),'sql_server':'NOT_RUN'};(out/'mit_road_summary_qa.json').write_bytes((json.dumps(q,sort_keys=True,indent=2)+'\n').encode());print(json.dumps(q,sort_keys=True))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--archive',type=Path,required=True);a.add_argument('--out',type=Path,required=True);v=a.parse_args();run(v.archive,v.out)
