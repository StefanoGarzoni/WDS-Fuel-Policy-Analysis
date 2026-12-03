#!/usr/bin/env python3
"""Frozen R3/R4 native replay: definitive workbook and modern bulletin candidates only."""
import argparse,calendar,collections,csv,hashlib,json,re,zipfile
from decimal import Decimal
from pathlib import Path
PIN='592180ed57d29d61080f99513378ebb86c2eba46b6844152db8395520bfb5059'
MONTH={x:i+1 for i,x in enumerate('gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split())}
MC=[3,4,6,8,10,12,16,18,20,22,24,26]; YC=[5,7,9,11,13,17,19,21,23,25,27]
AR=[5,6,8,10,11,12,14,16,17,18,19,21,22,23,24,26,27,28,29,31,32,34,35,37,38,40,42,44,46,48,49,50,51,53,56,57,59,61,63,66,69,71,73]
FIELDS='snapshot_sha256 sheet_index sheet_name row_no column_no family reference_start reference_end grain revision geo_level geo_code geo_name product_code product_label channel source_unit original_token cell_state value evidence_role'.split()
H=lambda b:hashlib.sha256(b).hexdigest()
def date(y,m,day=1):return f'{y:04}-{m:02}-{day:02}'
def norm(v):return ' '.join(str(v).split())
def open_pinned(p,h):
    if H(p.read_bytes())!=h:raise ValueError('archive hash: '+str(p))
    z=zipfile.ZipFile(p)
    if z.testzip() is not None:raise ValueError('archive CRC')
    return z

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source-package',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    with open_pinned(a.source_package,PIN) as z:
        m=json.loads(z.read('manifest.json'));p=json.loads(z.read('profiles.json'));d=collections.defaultdict(list);objs=m['objects'];counts=collections.Counter();rs=collections.Counter();G=collections.defaultdict(dict)
        assert len(z.namelist())==len(set(z.namelist())) and set(z.namelist())==set(m['member_sha256'])|{'manifest.json'}
        for k,v in m['member_sha256'].items():assert H(z.read(k))==v
        for h,v in objs.items():
            b=z.read(v['path']);assert H(b)==h==v['sha256'] and len(b)==v['size_bytes']
        for x in m['occurrences']:d[m['receipts'][x['url']]['sha256']].append(x)
        assert len(d)==len(objs)==len(p)==712 and len(m['receipts'])==715
        assert H(z.read('native_rows.jsonl'))==m['native_rows_sha256']
        for l in z.open('native_rows.jsonl'):
            h,i,s,j,c=json.loads(l);assert h in objs and j not in G[h,i,s] and len({v[0] for v in c})==len(c);counts[h]+=len(c);rs[h]+=1
            G[h,i,s][j]={v[0]:v[2] for v in c}
        assert sum(counts.values())==m['native_positions']==1763428 and sum(rs.values())==m['native_rows']==119936
        for x in p:assert x['status']=='OK' and counts[x['sha256']]==x['positions'] and rs[x['sha256']]==x['rows']
    coverage=collections.defaultdict(set);stats=collections.Counter();sheets=collections.Counter();excluded=[];core={};comp=[];annual_checks=[];row9=[];selected=set();modern_scopes=collections.Counter();geography=collections.defaultdict(set)
    output=a.out/'primary_native_cells.csv'
    with output.open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(FIELDS)
        def emit(h,i,s,j,k,fam,y,start,end,grain,rev,geo,code,name,product,label,channel,unit,v,role):
            token='' if v is None else str(v); state='blank' if not token.strip() else 'numeric' if isinstance(v,(int,float)) else 'non_numeric';value=token if state=='numeric' else ''
            if state=='numeric':assert Decimal(value).is_finite()
            w.writerow([h,i,s,j,k,fam,date(y,start),date(y,end,calendar.monthrange(y,end)[1]),grain,rev,geo,code,name,product,label,channel,unit,token,state,value,role]);stats[f'{fam}:{state}']+=1
        for (h,i,s),rr in sorted(G.items()):
            x=d[h][0];fam=x['family'];t=re.match(r'Tab\. (9|10|11):',x['label'])
            if fam=='consumption':
                fy=int(re.search(r'Definitivi_(\d{4})',x['anchor'])[1])
                if fy==2026:assert list(rr)==[7];excluded.append([h,i,s,'portal_test_placeholder']);continue
                years={int(v) for v in re.findall(r'ANNO\s+(\d{4})',' '.join(str(v) for v in rr[2].values()))};assert len(years)==1;y=years.pop();assert '000 tonn.' in str(rr[3]) or (fy==y==2022 and h=='ad39bf46813847821820f232fbd150944181eaebadd467695f2d9eb9f6062b32')
                role='own_year' if fy==y else 'later_comparison';selected.add(h);sheets['annual']+=1
                for k,mo in zip(MC,MONTH):assert norm(rr[4][k]).upper().rstrip('.')==mo[:3].upper()
                for j in AR:
                    row=rr.get(j,{})
                    for grain,columns,months in [('month',MC,range(1,13)),('ytd',YC,range(2,13))]:
                        for k,mo in zip(columns,months):
                            l1,l2=(1,2) if k<=13 else (14,15);label=' | '.join(v for v in (norm(row.get(l1,'')),norm(row.get(l2,''))) if v)
                            if not label:assert not isinstance(row.get(k),(int,float));continue
                            emit(h,i,s,j,k,'annual_consumption',y,mo if grain=='month' else 1,mo,grain,'definitive','country','IT','Italia',f'row{j}',label,'','THS_T',row.get(k),role)
                    if j in (5,16,38):
                        product={5:'petrol_auto_total',16:'diesel_motors',38:'lpg_autotrazione'}[j];labs=[norm(row.get(k,'')) for k in (1,2,14,15)]
                        assert (j==5 and all('BENZINA' in labs[k] for k in (0,2)) and labs[1]==labs[3]=='AUTO TOTALE') or (j==16 and labs[0]==labs[2]=='GASOLIO' and all(v.rstrip('°* ')=='MOTORI' for v in (labs[1],labs[3]))) or (j==38 and labs[1]==labs[3]=='AUTOTRAZIONE')
                        for mo,k in enumerate(MC,1):
                            v=Decimal(str(row[k]));assert v>=0;key=(y,mo,product)
                            if role=='own_year':assert key not in core;core[key]=(v,h,i,s,j,k)
                            else:comp.append((key,v,h,i,j,k))
                        delta=sum(Decimal(str(row[k])) for k in MC)-Decimal(str(row[27]));annual_checks.append(str(delta))
                for j,row in rr.items():
                    if 5<=j<=73 and j not in AR:
                        for k in MC+YC:
                            if isinstance(row.get(k),(int,float)):row9.append([h,i,j,k,row[k]])
            elif t:
                tab=t[1];title=' '.join(str(v) for j,c in rr.items() if j<=10 for v in c.values());period=re.findall(r'Periodo:\s*([a-zà]+)(?:\s*[-–]\s*([a-zà]+))?\s+(20\d\d)',title,re.I);assert len(period)==1 and 'TONNELLATE intere' in title
                p1,p2,yy=period[0];y=int(yy);start=MONTH[p1.lower()];end=MONTH[p2.lower()] if p2 else start
                if s.lower()=='mensile':assert start==end;grain='month';coverage[tab,y].add(end)
                else:assert s.lower()=='aggregato' or re.fullmatch(r'progressivo[0-9]+',s.lower());assert start==1;grain='ytd'
                rev='definitive' if 'dati definitivi' in title.lower() else 'preliminary' if 'dati provvisori' in title.lower() else 'unspecified';selected.add(h);sheets['tab'+tab]+=1;modern_scopes[tab,grain]+=1
                if tab=='9':
                    assert norm(rr[8][2])=='PRODOTTO' and max(rr)==43;headers={k:norm(rr[8][k]) for k in range(3,17)};first=10;last=43
                elif tab=='10':
                    assert norm(rr[11][3])=='Benzina' and norm(rr[11][7])=='Gasolio motori' and norm(rr[12][2])=='Nome';headers=dict(enumerate(['Benzina totale','Benzina rete ordinaria','Benzina autostrada','Benzina extra rete','Gasolio motori totale','Gasolio motori rete ordinaria','Gasolio motori autostrada','Gasolio motori extra rete','Gasolio riscaldamento','Gasolio termoelettrico','Gasolio agricolo','Olio combustibile totale','Olio combustibile BTZ'],3));first=15;last=max(rr);assert last in (145,146)
                else:
                    assert norm(rr[11][3])=='G.P.L.' and norm(rr[11][5])=='GPL Autotrazione Rete' and norm(rr[12][2])=='Nome';headers=dict(enumerate(['GPL totale','GPL autotrazione','GPL autotrazione rete','GPL combustione bombole','GPL combustione serbatoi','Lubrificanti totale','Lubrificanti rete'],3));first=15;last=max(rr);assert last in (145,146)
                for j in range(first,last+1):
                    row=rr[j];c=norm(row.get(1,''));label=norm(row.get(2,''))
                    if tab=='9':assert c;geo,code,name='country','IT','Italia';product=c;plabel=label or c
                    else:
                        assert label and (not c or re.fullmatch('[A-Z]{2}',c));geo='country' if c=='TT' else 'province' if c else 'region';code='IT' if c=='TT' else c or label;name=label;product='';plabel='';geography[geo].add((code,name))
                    for k,header in headers.items():
                        v=row.get(k);assert v is None or isinstance(v,(int,float));assert v is None or Decimal(str(v))==Decimal(str(v)).to_integral_value()
                        emit(h,i,s,j,k,'bulletin_tab'+tab,y,start,end,grain,rev,geo,code,name,product if tab=='9' else f'col{k}',plabel if tab=='9' else header,header if tab=='9' else '','T',v,'january_aggregate' if grain=='ytd' and end==1 else 'source_report')
            else:excluded.append([h,i,s,'legacy_html_pending' if fam.startswith('bulletin') else 'energy_balance_or_historical_review_pending'])
    assert len(core)==864 and len(comp)==72 and all(core[k][0]==v for k,v,*_ in comp);assert max(abs(Decimal(x)) for x in annual_checks)==0
    assert sheets=={'annual':26,'tab9':334,'tab10':311,'tab11':285}
    with (a.out/'core_monthly.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['period','product','value_thousand_tonnes','snapshot_sha256','sheet_index','sheet_name','row_no','column_no']);w.writerows([[date(y,mo),prod,*v] for (y,mo,prod),v in sorted(core.items())])
    report={'source_package_sha256':PIN,'r3_sha256':m['r3_sha256'],'r4_sha256':m['r4_sha256'],'external_exclusions':len(m['external_exclusions']),'verified_objects':len(objs),'verified_native_positions':sum(counts.values()),'selected_objects':len(selected),'sheet_counts':dict(sheets),'cell_counts':dict(stats),'core_monthly':len(core),'core_comparison_matches':len(comp),'annual_core_checks':len(annual_checks),'annual_core_max_delta':'0','quarantined_unmapped_annual_positions':row9,'modern_scope_counts':{f'{t}:{g}':v for (t,g),v in sorted(modern_scopes.items())},'modern_month_coverage':{f'{t}:{y}':sorted(v) for (t,y),v in sorted(coverage.items())},'native_geography_counts':{k:len(v) for k,v in geography.items()},'excluded_sheets_or_pages':len(excluded),'excluded_objects':len({v[0] for v in excluded}),'exports':{p.name:H(p.read_bytes()) for p in (output,a.out/'core_monthly.csv')}}
    (a.out/'excluded.json').write_text(json.dumps(excluded,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');(a.out/'qa.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in report.items() if k not in ('modern_month_coverage','quarantined_unmapped_annual_positions')},ensure_ascii=False))
if __name__=='__main__':main()
