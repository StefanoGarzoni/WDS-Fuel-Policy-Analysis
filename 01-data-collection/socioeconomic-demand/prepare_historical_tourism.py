#!/usr/bin/env python3
"""Selected reviewed historical ISTAT tourism tables; preserve raw physical values."""
import argparse, collections, csv, gzip, hashlib, io, json, zipfile
from decimal import Decimal
from pathlib import Path
PIN='87396f19c25b0e3ede50aaa06e0fb483adc7b96c4656e7e1ef95be1862ca8cda'
PARENTS={'131f202f858253d623e6c7d1cbab8609c297e72c0e30b53fa7e1e550a8daf2be':2009,'a05460cae4af213b0a09125ce82a1deb76b48d877307749e41c4e00104a09ee2':2010}
HIST='8e6e5609febe1a21344e550f06e9066b0d2783ac853f765d960dd08114cf83e9'
MONTHS='Gennaio Febbraio Marzo Aprile Maggio Giugno Luglio Agosto Settembre Ottobre Novembre Dicembre Anno'.split()
COLS=('parent_sha','workbook_sha','member','sheet','row','column','year','month','accommodation','residence','measure','native_value','binary64','native_unit','analytic_value','analytic_unit','scope','format')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def val(c):
    v=c['value'];return v['repr'] if isinstance(v,dict) and 'repr' in v else v
def run(evidence,out):
    require(digest(evidence)==PIN,'evidence pin');out.mkdir(parents=True,exist_ok=True);s=collections.defaultdict(dict);rows=[];counts=collections.Counter();annual={};monthly={};checks=collections.Counter();diffs=[]
    with zipfile.ZipFile(evidence) as z:
        q=json.loads(z.read('historical/historical_profile.json'));b=z.read('historical/historical_cells.jsonl.gz');require(hashlib.sha256(b).hexdigest()==q['cells_sha256'],'cells pin');require({(w['parent_sha256'],w['family']) for w in q['workbooks'] if w['member']=='Tav2.2.xls'}=={(p,'istat_'+str(y)) for p,y in PARENTS.items()},'year source')
        with gzip.GzipFile(fileobj=io.BytesIO(b)) as g:
            for l in g:
                c=json.loads(l)
                if (c['parent_sha256'] in PARENTS and c['member'] in ('Tav2.1.xls','Tav2.2.xls')) or (c['workbook_sha256']==HIST and c['sheet']=='1'):
                    k=(c['parent_sha256'],c['member'],c['sheet']);rc=(c['row'],c['col']);require(rc not in s[k],'duplicate source coordinate');s[k][rc]=c
    def emit(c,y,mo,acc,res,measure,unit,scope,scale=1):
        v=val(c);require(c['type'] in ('2','n') and not isinstance(v,bool),'numeric type');d=Decimal(str(v));require(d.is_finite() and d>=0,'numeric domain');raw=c['value'];h=raw.get('binary64_hex','') if isinstance(raw,dict) else '';require(not h or float.fromhex(h)==float(v),'binary64')
        if measure in ('arrivals','nights'):require(d*scale==int(d*scale),'integral count')
        if measure=='foreign_share':require(d<=100,'percentage domain')
        rows.append((c['parent_sha256'],c['workbook_sha256'],c['member'],c['sheet'],str(c['row']),str(c['col']),str(y),str(mo),acc,res,measure,str(v),h,unit,str(d*scale),'count' if measure in ('arrivals','nights') else unit,scope,c['number_format']));counts[scope]+=1;return d
    for p,y in sorted(PARENTS.items(),key=lambda x:x[1]):
        a=s[p,'Tav2.1.xls','tav.  2.1'];b=s[p,'Tav2.2.xls','tav. 2.2 '];header=5 if y==2009 else 4;require([val(b[header-1,c]) for c in (2,5,8)]==['ITALIANI','STRANIERI','TOTALE'],'residence header')
        for c in range(2,11):require(' '.join(val(b[header,c]).split()).lower().replace('perm. media','stay')==('arrivi','presenze','stay')[(c-2)%3],'measure header')
        for r in list(range(7,14))+list(range(15,20))+[21]:
            acc=val(a[r,1]).strip()
            for c in range(2,11):
                res=('domestic','foreign','total')[(c-2)//3];measure=('arrivals','nights','average_stay')[(c-2)%3];d=emit(a[r,c],y,0,acc,res,measure,'days' if measure=='average_stay' else 'count','annual_type');annual[y,r,res,measure]=d
        for i,acc in enumerate(('ESERCIZI ALBERGHIERI','ESERCIZI COMPLEMENTARI','TOTALE ESERCIZI RICETTIVI')):
            start=header+2+14*i;require(val(b[start-1,1])==acc,'block label')
            for m,name in enumerate(MONTHS):
                r=start+m;require(val(b[r,1]).strip()==name,'month label');mo=m+1 if m<12 else 0
                for c in range(2,11):
                    res=('domestic','foreign','total')[(c-2)//3];measure=('arrivals','nights','average_stay')[(c-2)%3];d=emit(b[r,c],y,mo,acc,res,measure,'days' if measure=='average_stay' else 'count','monthly_type');monthly[y,i,mo,res,measure]=d
            for res in ('domestic','foreign','total'):
                for measure in ('arrivals','nights','average_stay'):
                    a1=annual[y,(13,19,21)[i],res,measure];b1=monthly[y,i,0,res,measure];checks['annual_table_equal' if a1==b1 else 'annual_table_different']+=1
                    if a1!=b1:diffs.append([y,i,res,measure,str(a1),str(b1)])
                    if measure!='average_stay':
                        total=sum(monthly[y,i,m,res,measure] for m in range(1,13));checks['monthly_sum_equal' if total==b1 else 'monthly_sum_different']+=1
                        if total!=b1:diffs.append([y,i,res,measure,str(total),str(b1)])
    a=s[HIST,'storie-dati-turismo.xlsx','1'];require([val(a[5,c]) for c in range(1,5)]==['Anno','Alberghi','Totale esercizi','% stranieri (sc.destra)'],'historic header');require('Milioni di notti' in val(a[4,1]) and '1924' in val(a[4,1]),'historic title');require('al netto degli alloggi privati gestiti in forma non imprenditoriale' in val(a[110,1]),'2025 scope');require([str(val(a[r,c])) for r,c in ((6,2),(107,2),(107,3))]==['32503','288182','481102'],'historic scale anchors')
    for r in range(6,108):
        y=int(val(a[r,1]));require(y==1924+r-6,'historical year axis')
        for c,acc in ((2,'hotels'),(3,'all_accommodation'),(4,'published_coverage')):
            if (r,c) not in a:counts['historical_blank']+=1;continue
            require(not 1939<=y<=1955 and (c!=3 or y>=1958),'historical scope');scope='historic_2025_excludes_nonbusiness' if y==2025 and c==3 else 'historical_editorial';emit(a[r,c],y,0,acc,'foreign' if c==4 else 'total','foreign_share' if c==4 else 'nights','percent' if c==4 else 'thousand_nights',scope,1 if c==4 else 1000)
    require(len({r[:6] for r in rows})==len(rows),'unique physical coordinates');p=out/'historical_tourism.csv.gz'
    with p.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g,io.TextIOWrapper(g,encoding='utf-8',newline='') as t:
        w=csv.writer(t,lineterminator='\n');w.writerow(COLS);w.writerows(rows)
    with gzip.open(p,'rt',encoding='utf-8',newline='') as f:
        r=csv.reader(f);require(tuple(next(r))==COLS and [tuple(x) for x in r]==rows,'exact serialized readback')
    report={'status':'SELECTED_HISTORICAL_TOURISM_PASS','rows':len(rows),'counts':dict(counts),'checks':dict(checks),'differences':diffs,'csv_sha256':digest(p),'sql_server':'NOT_RUN'};(out/'historical_tourism_qa.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps(report,sort_keys=True))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--evidence',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.evidence,a.out)
