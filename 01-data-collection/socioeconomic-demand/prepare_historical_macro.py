#!/usr/bin/env python3
"""Normalize explicitly reviewed SEC95 GDP and labour cells; retain physical evidence."""
import argparse, collections, csv, gzip, hashlib, io, json, zipfile
from decimal import Decimal
from pathlib import Path
PIN='87396f19c25b0e3ede50aaa06e0fb483adc7b96c4656e7e1ef95be1862ca8cda'
LAB='Misure del lavoro_ediz2011.xls'
OCC='tavole/Tavole-occupazione.xls'
ACC='tavole/Tavole-conti.xls'
VA='tavole/Tavole-valore-aggiunto.xls'
SOURCE='SOCIOECONOMIC_DEMAND__ECONOMIC_CONTROLS'
GDP={'t1':[(10,'current'),(42,'previous'),(74,'chain2000')],'t1.1':[(10,'growth_current'),(42,'growth_previous'),(74,'growth_chain2000')],'t2':[(15,'current')],**{f't{i}':[(78,('current','previous','chain2000')[(i-18)%3])] for i in range(18,27)}}
OCC_MAP={'t43':('labour_units','total'),'t44':('labour_units','employee'),'t45':('labour_units','self_employed'),'t46':('employed','total'),'t47':('employed','employee'),'t48':('employed','self_employed')}
COLS=('source_id','parent_sha256','workbook_sha256','member','sheet','row','column','year','source_scope','measure','employment_status','activity_label','valuation','unit','state','original_value','binary64_hex','number_format','title','primary_reference')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def val(c):
    v=c['value'];return v['repr'] if isinstance(v,dict) and 'repr' in v else v
def year(c):
    v=Decimal(val(c));require(v==int(v) and 1970<=v<=2010,'year header');return int(v)
def cell(c):
    v=c['value']
    if c['type']=='2':
        require(isinstance(v,dict) and float.fromhex(v['binary64_hex'])==float(v['repr']),'native double');return 'numeric',v['repr'],v['binary64_hex']
    require(c['type']=='1' and v in ('....','..'),'unexpected measure token');return 'missing',v,''
def load(p):
    require(digest(p)==PIN,'archive pin');s=collections.defaultdict(dict)
    with zipfile.ZipFile(p) as z:
        q=json.loads(z.read('historical/historical_profile.json'));b=z.read('historical/historical_cells.jsonl.gz');require(hashlib.sha256(b).hexdigest()==q['cells_sha256'],'cell pin')
        with gzip.GzipFile(fileobj=io.BytesIO(b)) as g:
            for l in g:
                c=json.loads(l)
                if c['member'] not in (LAB,OCC,ACC,VA):continue
                k=(c['member'],c['sheet']);rc=(c['row'],c['col']);require(rc not in s[k],'duplicate physical cell');s[k][rc]=c
    return s

def run(p,out):
    sheets=load(p);rows=[];gdp=collections.defaultdict(list);totals={};counts=collections.Counter();out.mkdir(parents=True,exist_ok=True)
    def emit(a,r,col,yr,scope,measure,status,label,valuation,unit,primary=False,exclude=False):
        c=a[r,col];state,v,h=cell(c)
        if exclude:require(state=='numeric' and Decimal(v)==0,'pre-1980 hours placeholder');state='outside_published_scope'
        row=(SOURCE,c['parent_sha256'],c['workbook_sha256'],c['member'],c['sheet'],str(r),str(col),str(yr),scope,measure,status,label,valuation,unit,state,v,h,c['number_format'],val(a[1,1]),'1' if primary else '0');rows.append(row);counts[(scope,state)]+=1;return row
    for i,measure in enumerate(('hours','positions','employed','labour_units'),1):
        for j,status in enumerate(('employee','self_employed','total'),1):
            a=sheets[LAB,f'Tav.{i}.{j}'];require('in migliaia' in val(a[1,1]),'labour unit');axis=[year(a[3,c]) for c in range(2,43)];require(axis==list(range(1970,2011)),'labour axis');require(len({val(a[r,1]) for r in range(5,42)})==37 and val(a[41,1]).strip()=='Totale','labour labels')
            for r in range(5,42):
                for col,yr in enumerate(axis,2):
                    row=emit(a,r,col,yr,'istat_labour_2011_06',measure,status,val(a[r,1]),'native','thousands',True,measure=='hours' and yr<1980)
                    if r==41:totals[measure,status,yr,'june']=row
    for sheet,(measure,status) in OCC_MAP.items():
        a=sheets[OCC,sheet];axis=[year(a[4,c]) for c in range(2,43)];require(axis==list(range(1970,2011)) and val(a[75,1]).strip()=='Totale' and 'in migliaia' in val(a[1,1]),'occupation axis/unit')
        for r in range(6,76):
            for col,yr in enumerate(axis,2):
                row=emit(a,r,col,yr,'istat_accounts_2011_04',measure,status,val(a[r,1]),'native','thousands',True)
                if r==75:totals[measure,status,yr,'april']=row
    for sheet,rr in GDP.items():
        a=sheets[ACC if sheet in ('t1','t1.1','t2') else VA,sheet];axis=[(c,year(a[4,c])) for c in range(2,43) if (4,c) in a];require([y for c,y in axis]==list(range(axis[0][1],2011)),'GDP axis')
        for r,valuation in rr:
            label=val(a[r,1]);require('prodotto interno lordo' in label.lower(),'GDP label')
            for col,yr in axis:
                row=emit(a,r,col,yr,'istat_accounts_2011_04','gdp','',label,valuation,'percent' if valuation.startswith('growth_') else 'million_euro' if yr>=1999 else 'million_eurolire',sheet in ('t1','t1.1'));gdp[valuation,yr].append(row)
    comparison=collections.defaultdict(collections.Counter);maxdiff=collections.defaultdict(Decimal);gdp_keys=set()
    for (v,y),group in sorted(gdp.items()):
        primary=[r for r in group if r[-1]=='1'];require(len(primary)==1,'GDP primary reference');a=primary[0];gdp_keys.add((v,y))
        for b in group:
            if b is a:continue
            require(a[13]==b[13] and a[14]==b[14]=='numeric','GDP comparison scope');d=abs(Decimal(a[15])-Decimal(b[15]));comparison[v]['equal' if d==0 else 'different']+=1;maxdiff[v]=max(maxdiff[v],d)
    labour=collections.defaultdict(collections.Counter);labmax=collections.defaultdict(Decimal)
    for measure,status in OCC_MAP.values():
        for y in range(1970,2011):
            a,b=(totals[measure,status,y,k] for k in ('april','june'));require(a[14]==b[14]=='numeric','total scope');d=abs(Decimal(a[15])-Decimal(b[15]));k=measure+'|'+status;labour[k]['equal' if d==0 else 'different']+=1;labmax[k]=max(labmax[k],d)
    require(len({(r[2],r[4],r[5],r[6]) for r in rows})==len(rows),'physical coordinates');require(counts['istat_labour_2011_06','outside_published_scope']==1110,'hours scope census')
    p=out/'historical_macro_cells.csv.gz'
    with p.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g,io.TextIOWrapper(g,encoding='utf-8',newline='') as t:
        w=csv.writer(t,lineterminator='\n');w.writerow(COLS);w.writerows(rows)
    with gzip.open(p,'rt',encoding='utf-8',newline='') as f:
        rd=csv.reader(f);require(tuple(next(rd))==COLS and [tuple(x) for x in rd]==rows,'exact serialized readback')
    q={'status':'HISTORICAL_GDP_LABOUR_SELECTED_NORMALIZATION_PASS','evidence_sha256':PIN,'rows':len(rows),'counts':{'|'.join(k):v for k,v in sorted(counts.items())},'gdp_primary_keys':len(gdp_keys),'gdp_evidence_positions':sum(map(len,gdp.values())),'gdp_comparison':{k:dict(v,max_abs_difference=str(maxdiff[k])) for k,v in comparison.items()},'labour_total_cross_publication':{k:dict(v,max_abs_difference=str(labmax[k])) for k,v in labour.items()},'csv_sha256':digest(p),'readback':'PASS','semantic_selection':'GDP t1/t1.1 preferred, variants retained; April and June labour scopes remain separate; no cross-vintage merge'}
    (out/'historical_macro_qa.json').write_bytes((json.dumps(q,sort_keys=True,indent=2)+'\n').encode());print(json.dumps(q,sort_keys=True))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--evidence',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.evidence,a.out)
