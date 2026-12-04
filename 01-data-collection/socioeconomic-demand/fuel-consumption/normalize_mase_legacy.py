#!/usr/bin/env python3
"""Replay historical SISEN HTML tables from the pinned canonical R4 archive."""
import argparse,calendar,collections,csv,hashlib,json,re,zipfile
from pathlib import Path
PIN='592180ed57d29d61080f99513378ebb86c2eba46b6844152db8395520bfb5059'
SOURCE='SOCIOECONOMIC_DEMAND__FUEL_CONSUMPTION'
MONTH={x:i+1 for i,x in enumerate('gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split())}
FIELDS='snapshot_sha256 sheet_index sheet_name row_no column_no family reference_start reference_end grain revision geo_level geo_code geo_name product_code product_label channel source_unit original_token cell_state value evidence_role'.split()
SCOPE='family reference_start reference_end grain geo_level geo_code geo_name product_code product_label channel source_unit'.split()
DIRECT='RETE|CONSUMATORI FINALI|AGRICOLTURA|FF.SS.|PICCOLA MARINA|AVIAZIONE|AZIENDE ELETTR.|INDUSTRIA|FORZE ARMATE'.split('|')
TOTAL='TOTALE VENDITA DIRETTA|RIVENDITORI|MERCE SAC|TOTALE|BUNKER MARINA|TOTALE + BUNKER'.split('|')
MAP2013={'70-71':['Benzina totale','Benzina rete ordinaria','Benzina rete autostradale','Benzina extra rete'],'80-81':['Gasolio motori totale','Gasolio motori rete ordinaria','Gasolio motori autostradale','Gasolio motori extra rete','Gasolio riscaldamento','Gasolio agricolo','Gasolio uso termoelettrico'],'90-91':['Olio combustibile totale','Olio combustibile BTZ','GPL totale','GPL autotrazione','GPL autotrazione rete','Lubrificanti totale','Lubrificanti rete']}
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def clean(t):return ' '.join(str(t).split())
def identity(items):return hashlib.sha256(json.dumps(items,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def period(text,year):
    names='|'.join(MONTH)
    q=re.search(rf'\b({names})(?:\s*[-–]\s*({names}))?\s+(20\d\d)\b',text,re.I)
    if q:
        y=int(q[3]);a=MONTH[q[1].lower()];b=MONTH[(q[2] or q[1]).lower()]
    else:
        q=re.search(r'\bANNO\s+(20\d\d)\b',text,re.I);assert q,text
        y=int(q[1]);a,b=1,12
    assert y==year and a<=b,(text,year)
    grain='month' if a==b else 'annual' if (a,b)==(1,12) else 'quarter' if b-a==2 and a in (1,4,7,10) else 'ytd' if a==1 else 'interval'
    return f'{y:04}-{a:02}-01',f'{y:04}-{b:02}-{calendar.monthrange(y,b)[1]:02}',grain

def main():
    p=argparse.ArgumentParser();p.add_argument('--source-package',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();assert digest(a.source_package)==PIN
    a.out.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(a.source_package) as z:
        assert z.testzip() is None
        m=json.loads(z.read('manifest.json'));objects=m['objects'];d={}
        for x in m['occurrences']:
            h=m['receipts'][x['url']]['sha256']
            if objects[h]['format']=='html':assert h not in d;d[h]=x
        assert len(d)==192
        g={}
        for l in z.open('native_rows.jsonl'):
            h,i,s,j,c=json.loads(l)
            if h in d:
                assert i==1 and s=='table';assert j not in g.setdefault(h,{})
                g[h][j]=c
        assert set(g)==set(d)
        for h in d: assert hashlib.sha256(z.read(objects[h]['path'])).hexdigest()==h
    stats=collections.Counter();coverage=collections.Counter();facts=set();obs=collections.defaultdict(set);physical=set();qa=[];miss=[]
    fpath=a.out/'legacy_native_cells.csv';factpath=a.out/'legacy_candidates.csv';evpath=a.out/'legacy_evidence.csv'
    with fpath.open('w',encoding='utf-8',newline='') as f,factpath.open('w',encoding='utf-8',newline='') as ff,evpath.open('w',encoding='utf-8',newline='') as ef:
        w=csv.writer(f,lineterminator='\n');fw=csv.writer(ff,lineterminator='\n');ew=csv.writer(ef,lineterminator='\n');w.writerow(FIELDS);fw.writerow(['source_id','observation_key','fact_value_id']+SCOPE+['cell_state','value']);ew.writerow('source_id fact_value_id snapshot_sha256 sheet_index sheet_name row_no column_no revision evidence_role original_token unit_basis'.split())
        for h,rr in sorted(g.items()):
            x=d[h];tab=re.search(r'Tav\. (\d+(?:-\d+)?):',x['label'])[1];year=x['year'];start_count=len(physical)
            vals={j:{v[0]:clean(v[2]) for v in c} for j,c in rr.items()};raw={j:{v[0]:v for v in c} for j,c in rr.items()}
            head=' '.join(v for j in range(1,16) for v in vals.get(j,{}).values() if v)
            assert 'tonnellate' in head.lower(),h
            modern=year==2013
            per=period(head if modern else ' '.join(vals[2].values()),year)
            rev='definitive' if 'dati definitivi' in head.lower() else 'unspecified';coverage[(year,per[2],tab)]+=1
            def emit(j,k,family,geo,code,name,product,label,channel,role):
                cell=raw[j].get(k);assert cell is not None and cell[3:]==['1','1'],(h,j,k,cell)
                token=cell[2];t=clean(token)
                if not t:state,value='blank',''
                elif t in ('-','–','—'):state,value='non_numeric',''
                elif re.fullmatch(r'-?(?:\d+|\d{1,3}(?:\.\d{3})+)',t):state,value='numeric',str(int(t.replace('.','')))
                else:raise ValueError((h,j,k,t))
                key=(h,j,k);assert key not in physical;physical.add(key)
                scope=[family,*per,geo,code,name,product,label,channel,'T'];oid=identity([SOURCE,*scope]);fid=identity([oid,state,value]);obs[oid].add((state,value))
                if fid not in facts:fw.writerow([SOURCE,oid,fid,*scope,state,value]);facts.add(fid);stats['candidate:'+state]+=1
                w.writerow([h,1,'table',j,k,family,*per,rev,geo,code,name,product,label,channel,'T',token,state,value,role]);ew.writerow([SOURCE,fid,h,1,'table',j,k,rev,role,token,'native_header']);stats['position:'+state]+=1;stats[family+':'+state]+=1
            if not modern and '-' not in tab:
                headers=[j for j,c in vals.items() if c.get(1)=='PRODOTTO'];assert len(headers)==2
                for j0,end,cols in [(headers[0],headers[1],DIRECT),(headers[1],max(rr)+1,TOTAL)]:
                    assert [vals[j0].get(k) for k in range(2,len(cols)+2)]==cols
                    labels=set()
                    for j in range(j0+1,end):
                        row=vals[j];label=row.get(1,'')
                        if not label:assert not any(row.values());continue
                        assert label not in labels;labels.add(label)
                        assert not any(v for k,v in row.items() if k>len(cols)+1)
                        for k,c in enumerate(cols,2):emit(j,k,'legacy_national','country','IT','Italia',label,label,c,'printed_total' if label.upper().startswith('TOTALE') else 'source_report')
                    assert len(labels) in (24,25,26)
            elif modern and tab=='60':
                assert vals[8][1]=='Cod.' and vals[8][2]=='PRODOTTO';cols=[vals[8][k] for k in range(3,17)];assert len(cols)==14
                for j in range(10,37):
                    row=vals[j];code=row[1];label=row[2] if j!=36 else 'TOTALE';assert code
                    shift=1 if j==36 else 0
                    if shift:assert raw[j][1][3:]==['1','2'] and code=='TOTALE'
                    for k,c in enumerate(cols,3):emit(j,k-shift,'legacy_2013_national','country','IT','Italia',code,label,c,'printed_total' if shift else 'source_report')
            elif modern:
                cols=MAP2013[tab];first=13 if tab=='70-71' else 15;assert 'Codice' in vals[first-3].values() or 'Codice' in vals[first-3 if first==15 else 10].values()
                for j in range(first,max(rr)+1):
                    row=vals[j];code=row.get(1,'');name=row.get(2,'')
                    if not name:assert not any(row.values());continue
                    assert not code or re.fullmatch(r'[A-Z]{2}',code),(h,j,code)
                    geo='country' if code=='TT' else 'province' if code else 'region'
                    for k,c in enumerate(cols,3):emit(j,k,'legacy_2013_territory',geo,'IT' if geo=='country' else code or name,name,c,c,'','source_report')
            else:
                headers=[j for j,c in vals.items() if c.get(1)=='REGIONE' and c.get(2)=='PROVINCIA'];assert len(headers)==1
                j0=headers[0];row=vals[j0];n=6 if tab in ('68-69','70-71') else 8 if tab in ('78-79','80-81') else 10
                assert all(row.get(k) for k in range(3,n+1));cols=[row[k] for k in range(3,n+1)]
                # Preserve native header labels; qualify grouped generic labels using explicit printed parent headers.
                if n==4+2:groups=['BENZINA TOTALE']*4
                elif n==8:groups=['GASOLIO MOTORI']*4+['GASOLIO ALTRI USI']*2 if vals.get(j0-1,{}).get(3)=='GASOLIO MOTORI' else ['GASOLIO']*6
                else:groups=['OLIO COMBUSTIBILE']*2+['G.P.L.']*3+['LUBRIFICANTI']*3
                body=[j for j in range(j0+1,max(rr)+1) if any(vals[j].values())];assert body
                region='';total=body[-1];assert vals[total].get(2,'').upper().startswith('TOTALE')
                for j in body:
                    r=vals[j];name=r.get(2,'');assert name,(h,j,r)
                    if r.get(1):region=r[1]
                    if j==total:geo,code='country','IT'
                    elif name.upper().startswith('TOTALE'):geo,code=('other_total' if region=='ENTI PUBBLICI' else 'region'),region
                    elif name=='ENTI PUBBLICI':geo,code='other','ENTI PUBBLICI'
                    else:geo,code='province',region+'|'+name
                    assert code,(h,j)
                    for k,(g0,c) in enumerate(zip(groups,cols),3):emit(j,k,'legacy_territory',geo,code,name,g0,g0,c,'printed_total' if 'total' in geo or geo in ('country','region') else 'source_report')
            qa.append({'sha256':h,'source_index_year':year,'table':tab,'period_start':per[0],'period_end':per[1],'grain':per[2],'positions':len(physical)-start_count})
    assert len(qa)==192 and sum(q['positions'] for q in qa)==len(physical)
    result={'source_package_sha256':PIN,'html_objects':len(qa),'physical_positions':len(physical),'candidate_rows':len(facts),'repeated_positions':len(physical)-len(facts),'observation_keys':len(obs),'numeric_conflicts':sum(sum(s=='numeric' for s,v in vv)>1 for vv in obs.values()),'mixed_state_keys':sum(len({s for s,v in vv})>1 for vv in obs.values()),'counts':dict(sorted(stats.items())),'period_inventory':qa,'exports':{p.name:digest(p) for p in (fpath,factpath,evpath)}}
    (a.out/'legacy_qa.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in result.items() if k!='period_inventory'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
