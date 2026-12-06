#!/usr/bin/env python3
"""Selected CNIT/MIT printed positions from pinned owner page evidence; not S09."""
import argparse, csv, gzip, hashlib, io, json, re, sqlite3, zipfile
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
PIN='d2bc9af3adda1d8f35fc5af246df40a1c5c0d7c20789b676dae5d7a42b2d6f1f'
NUM=re.compile(r'(?<![\d.,])\d+(?:\.\s*\d{3})*(?:,\d+)?%?(?![\d.,])')
SITES=['Traforo del Monte Bianco','Traforo del Gran San Bernardo','Traforo del Frejus','Barriera di Ventimiglia','Stazione di Como - Grandate','Stazione Ugovizza Tarvisio','Barriera di Trieste Lisert','Barriera del Brennero']

def req(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def number(s):return str(Decimal(re.sub(r'\s+','',s).replace('.','').replace(',','.').removesuffix('%')))
def year_range(*parts):return [i for p in parts for i in (range(p[0],p[1]+1) if isinstance(p,tuple) else [p])]

def run(evidence,out):
    req(sha(evidence.read_bytes())==PIN,'evidence SHA');out.mkdir(parents=True,exist_ok=True)
    rows=[];seen=set();tables=Counter();dispositions=[]
    with zipfile.ZipFile(evidence) as z:
        names=z.namelist();req(len(names)==len(set(names)) and z.testzip() is None,'ZIP inventory/CRC')
        manifest=json.loads(z.read('manifest.json'))['members'];req(set(manifest)==set(names)-{'manifest.json'},'manifest inventory')
        for n,v in manifest.items():req(len(z.read(n))==v['bytes'] and sha(z.read(n))==v['sha256'],'member pin '+n)
        idx=json.loads(z.read('road_index.json'));pages={}
        for source,q in idx.items():
            for p in q['pages']:
                stem=f"{source}/page_{p['page']:04d}";d=json.loads(z.read(stem+'.json'))
                req(d['source_sha256']==q['sha256'] and d['page_1based']==p['page'] and len(d['words'])==p['words'] and sha(z.read(stem+'.png'))==p['png_sha256'],'page identity')
                pages[source,p['page']]=d['text']
        req(len(pages)==20,'page census')
        def add(source,page,table,measure,unit,scope,label,year,dimension,raw,locator,method,role='native_candidate'):
            stem=f'{source}/page_{page:04d}';key=(source,page,table,locator)
            req(key not in seen,'duplicate physical locator '+str(key));seen.add(key)
            rows.append(dict(source_id='SOCIOECONOMIC_DEMAND__TRAFFIC_ACTIVITY',report=source,source_sha256=idx[source]['sha256'],source_url=idx[source]['url'],page=page,table=table,measure=measure,unit_printed=unit,scope=scope,category=label,year=year,dimension=dimension,raw_token=raw,value_decimal=number(raw),locator=locator,method=method,analytical_role=role,page_json_sha256=manifest[stem+'.json']['sha256'],page_png_sha256=manifest[stem+'.png']['sha256']))
            tables[source+'|'+table]+=1
        def section(source,page,table):
            t=pages[source,page];m=re.search(r'^Tab\.\s*'+re.escape(table)+r'\s*[-–]',t,re.M);req(m is not None,'table '+source+' '+table)
            end=re.search(r'^Fonte:',t[m.end():],re.M);req(end is not None,'table end');return t[m.start():m.end()+end.start()],m.start()
        def grid(source,page,table,measure,unit,years,labels,part='',split=None):
            s,offset=section(source,page,table)
            if split is not None:
                markers=list(re.finditer(r'^[ab]\)\s*',s,re.M));req(len(markers)==2,'index variants');start=markers[split].start();end=markers[1].start() if split==0 else len(s);s=s[start:end];offset+=start
            hits=list(re.finditer(r'^[ \t]*(?:'+ '|'.join(re.escape(x) for x in labels)+r')[ \t]*$',s,re.M))
            req([m.group().strip() for m in hits]==labels,'row labels '+source+table+part)
            header=s[:hits[0].start()];last=list(re.finditer(r'^\s*(\d{4})[ \t]*$',header,re.M));req([int(m[1]) for m in last]==years,'year axis '+source+table+part)
            for r,m in enumerate(hits):
                tail=s[m.end():hits[r+1].start() if r+1<len(hits) else len(s)];stop=re.search(r'^(?:Nota:|Per i veicoli)',tail,re.M)
                if stop:tail=tail[:stop.start()]
                vals=list(NUM.finditer(tail));req(len(vals)==len(years),'row width '+source+table+part+' '+m.group().strip()+' '+str(len(vals)))
                label=m.group().strip();category='light' if label in ('Veicoli leggeri','Leggeri') else 'heavy' if label in ('Veicoli pesanti','Pesanti') else 'total' if label in ('Totale','Tutti i veicoli') else label
                for c,(year,n) in enumerate(zip(years,vals),1):
                    st=offset+m.end()+n.start();en=offset+m.end()+n.end();req(pages[source,page][st:en]==n.group(),'text offset readback')
                    add(source,page,table+part,measure if category not in ('Pkm','Tkm') else category,unit if category not in ('Pkm','Tkm') else 'Milioni '+category,'concession_motorways',category,year,'',n.group(),f'text:{st}:{en}','pdf_text', 'reported_estimate' if category in ('Pkm','Tkm') else 'native_candidate')
        for source,p0,ys,ym,yf,yp in [
          ('cnit_2005',170,year_range(1990,1995,(1998,2005)),year_range(1990,1995,(1998,2005)),year_range(1990,(1992,2005)),year_range(1990,1995,(1997,2005))),
          ('cnit_2008',175,year_range(1990,1995,(2000,2008)),year_range(1990,1995,(1999,2008)),year_range(1990,(1995,2008)),year_range(1990,1995,(2000,2008)))]:
            labels=['Veicoli leggeri','Veicoli pesanti','Totale'];ind=labels[:2]+(['Tutti i veicoli'] if p0==170 else ['Totale'])
            grid(source,p0,'V.2.1','vehicle_km','Milioni di veicoli-km',ys,labels)
            grid(source,p0+1,'V.2.2','theoretical_daily_vehicles','Milioni di veicoli teorici',ys,labels)
            grid(source,p0+1,'V.2.3','moving_index','Numeri indice a base mobile',ym,ind)
            grid(source,p0+(2 if p0==170 else 1),'V.2.4','fixed_index_1990','1990=100',yf,ind)
            grid(source,p0+(3 if p0==170 else 2),'V.2.5','estimated_transport_work','Milioni',yp,['Pkm','Tkm'])
        for source,p0,chapter in [('cnit_2022_23',190,'V'),('cnit_2023_24',74,'III')]:
            base=chapter+'.1.2.';ys=year_range(2000,2005,2010,2015,(2019,2023));yi=year_range(2000,2005,2010,2015,(2018,2023));labels=['Leggeri','Pesanti','Totale']
            grid(source,p0,base+'1','vehicle_km','Milioni di veicoli-km',ys,labels)
            grid(source,p0,base+'2','theoretical_daily_vehicles','Milioni di veicoli teorici',ys,labels)
            grid(source,p0+2,base+'3','moving_index','Numeri indice a base mobile',yi,labels,'a',0)
            grid(source,p0+2,base+'3','fixed_index_2000','2000=100',yi,labels,'b',1)
            grid(source,p0+2,base+'4','estimated_transport_work','Milioni',[1990]+ys,['Pkm','Tkm'])
            table=chapter+'.1.3.1';s,offset=section(source,p0+3,table)
            req([int(v) for v in re.findall(r'Transiti (\d{4})',s)]==list(range(2017,2024)),'border years')
            hits=list(re.finditer(r'^[ \t]*(Leggeri|Pesanti|Totale)[ \t]*$',s,re.M));req([m[1] for m in hits]==labels*8,'border classes')
            for r,m in enumerate(hits):
                tail=s[m.end():hits[r+1].start() if r+1<len(hits) else len(s)];vals=list(NUM.finditer(tail));req(len(vals)==14,'border width')
                if r%3==0:
                    before=s[hits[r-1].end() if r else 0:m.start()];flat=' '.join(before.split());site=SITES[r//3];req((' '.join(site.split()) in flat) or (site=='Stazione di Como - Grandate' and re.search(r'Stazione di Como\s*-\s*Grandate',flat)),'border site '+site)
                for c,n in enumerate(vals):
                    st=offset+m.end()+n.start();en=offset+m.end()+n.end();req(pages[source,p0+3][st:en]==n.group(),'border text offset')
                    add(source,p0+3,table,'border_crossings','Numero',SITES[r//3],['light','heavy','total'][r%3],2017+c//2,['Entrata','Uscita'][c%2],n.group(),f'text:{st}:{en}','pdf_text')
        # Visually transcribed printed cells, pinned page images; no OCR or bar-length estimates.
        def visual(page,table,scope,labels,columns,lines):
            for r,(label,line) in enumerate(zip(labels,lines),1):
                tokens=line.split();req(len(tokens)==len(columns),'visual width')
                for c,((measure,unit,role),v) in enumerate(zip(columns,tokens),1):
                    add('mit_2025q2',page,table,measure,unit,scope,label,2021,'',v,(f'printed_label:{scope}:{label}:{measure}' if table.startswith('Fig') else f'printed_grid:{r}:{c}'),'visual_printed_label',role)
            req(len(labels)==len(lines),'visual row census')
        est=lambda m,u:(m,u,'reported_estimate')
        vtypes=['Autoveicoli trasporto passeggeri (M1)*','Autocaravan (M1)','Autobus (M2+M3)','Veicoli commerciali leggeri (N1)','Veicoli commerciali pesanti (N2+N3)','Motocicli e quadricicli (L3+L4+L5+L7)','Non definita','Totale']
        visual(151,'3.1','vehicle_type',vtypes,[('registered_stock','migliaia','context_only_no_stock_duplication'),('registered_share','%','context_only_no_stock_duplication'),est('circulating_stock','migliaia'),est('circulating_share','%'),est('circulating_ratio','%'),('total_mileage','veicoli-chilometro in migliaia','unit_conflict_hold'),est('mileage_share','%'),est('mean_annual_km','km')],['39.585 75,1% 33.312 79,5% 84,2% 340.806 81,2% 10.231','304 0,6% 261 0,6% 85,9% 906 0,2% 3.470','101 0,2% 82 0,2% 81,1% 2.355 0,6% 28.751','3.944 7,5% 3.145 7,5% 79,8% 44.853 10,7% 14.260','911 1,7% 645 1,5% 70,7% 20.484 4,9% 31.783','7.470 14,2% 4.416 10,5% 59,1% 10.252 2,4% 2.322','372 0,7% 39 0,1% 10,6% 159 0,0% 4.045','52.685 100% 41.900 100% 79,5% 419.815 100% 10.020'])
        cols=[est('circulating_stock','migliaia'),est('circulating_share','%'),est('circulating_ratio','%')]
        ages=['Meno di 2 anni','2-4 anni','5-9 anni','10-19 anni','20 anni o più']
        visual(152,'3.2-Euro','emissions_class',[f'Euro {i}' for i in range(7)]+['Elettrico','Non definita','Totale'],cols,['1.487 3,5 22,9','849 2,0 38,9','2.533 6,0 57,9','5.711 13,6 78,9','10.576 25,2 92,6','7.594 18,1 98,0','12.999 31,0 99,8','150 0,4 96,8','1 0,0 3,0','41.900 100,0 79,5'])
        visual(152,'3.2-age','all_vehicle_age',ages+['Totale'],cols,['3.791 9,0 100,0','7.142 17,0 100,0','8.706 20,8 97,9','17.470 41,7 86,2','4.791 11,4 38,1','41.900 100,0 79,5'])
        fuels=['Benzina','Elettrica','Gasolio','Gpl','Ibrido benzina','Ibrido gasolio','Metano','Totale']
        visual(154,'3.3','M1_passenger_excl_caravan_by_fuel',fuels,[est('circulating_stock','migliaia'),est('total_mileage','milioni di km'),est('mean_annual_km','km')],['13.720 96.104 7.005','117 1.593 13.581','15.089 190.736 12.640','2.442 27.202 11.139','926 12.278 13.264','104 1.561 14.949','913 11.332 12.406','33.312 340.806 10.231'])
        for scope,data in [('M1_passenger_excl_caravan_age',['11,3 8,7 13.237','23,2 17,6 13.482','24,3 21,9 11.388','36,9 42,3 8.929','4,3 9,5 4.578']),('N1_age',['14,4 9,6 21.322','25,5 16,6 21.854','22,4 18,3 17.425','31,2 38,9 11.445','6,5 16,5 5.633'])]:
            visual(153,'Fig3.1-'+scope,scope,ages,[est('mileage_share','%'),est('circulating_share','%'),est('mean_annual_km','km')],data)
        for fuel,data in zip(['Benzina','Elettrica','Gasolio','Gpl','Ibrida-benzina'],['9.777 9.409 7.835 6.621 3.848','14.090 11.932 8.699 4.733 3.752','16.687 16.424 13.211 10.701 7.033','13.411 13.704 11.545 9.763 6.586','13.817 12.557 11.461 10.444 7.414']):
            visual(155,'Fig3.2-'+fuel,'M1_passenger_excl_caravan_age_fuel:'+fuel,ages,[est('mean_annual_km','km')],data.split())
        # Exact text cross-check of all 64 visually transcribed cells on page 151.
        text=pages['mit_2025q2',151]
        for label in vtypes:
            start=text.index(label+'\n')+len(label)+1
            expected=[r['raw_token'] for r in rows if r['report']=='mit_2025q2' and r['page']==151 and r['category']==label]
            req([n.group() for n in list(NUM.finditer(text,start))[:8]]==expected,'MIT 3.1 text corroboration '+label)
    # Native cross-edition equality only; never sum repeated reports.
    cnit=[r for r in rows if r['report'].startswith('cnit')];groups=defaultdict(list)
    for r in cnit:groups[tuple(r[k] for k in ('measure','unit_printed','scope','category','year','dimension'))].append(r)
    comparisons=Counter();conflicts=[]
    for key,rs in groups.items():
        req(len({r['report'] for r in rs})==len(rs),'duplicate within edition')
        if len(rs)>1:
            same=len({Decimal(r['value_decimal']) for r in rs})==1;comparisons['equal' if same else 'different']+=1
            if not same:conflicts.append({'key':key,'values':[(r['report'],r['raw_token']) for r in rs]})
    totals=Counter();rounding=[];b=defaultdict(dict)
    for r in cnit:
        if r['measure'] in ('vehicle_km','theoretical_daily_vehicles','border_crossings'):
            b[tuple(r[k] for k in ('report','measure','scope','year','dimension'))][r['category']]=Decimal(r['value_decimal'])
    for key,v in b.items():
        req(set(v)=={'light','heavy','total'},'class census');diff=v['total']-v['light']-v['heavy'];totals['equal' if not diff else 'different']+=1
        if diff:rounding.append({'key':key,'total_minus_parts':str(diff)})
    req(len(rows)==1457 and len(cnit)==1266,'selected census '+str(len(rows)))
    dispositions=[{'page':f'{s}/{p}','decision':'selected numeric printed cells; narrative, charts without exact labels and stock tables not duplicated' if any(r['report']==s and r['page']==p for r in rows) else 'chart only; no approximate values inferred'} for s,p in sorted(pages)]
    data=io.StringIO(newline='');w=csv.DictWriter(data,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows);raw=data.getvalue().encode();target=out/'road_supplement.csv.gz'
    with target.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:g.write(raw)
    with sqlite3.connect(':memory:') as c:
        c.execute('CREATE TABLE cells(i INTEGER PRIMARY KEY,payload TEXT NOT NULL)');payload=[(i,json.dumps(r,sort_keys=True,ensure_ascii=False)) for i,r in enumerate(rows)];c.executemany('INSERT INTO cells VALUES (?,?)',payload)
        for _ in range(2):req(c.execute('SELECT * FROM cells ORDER BY i').fetchall()==payload,'SQLite exact readback')
    q=dict(status='ROAD_SUPPLEMENT_SELECTED_LOCAL_PASS',evidence_sha256=PIN,rows=len(rows),cnit_positions=len(cnit),cnit_distinct_native_keys=len(groups),mit_positions=len(rows)-len(cnit),mit_visual_text_corroborated=64,tables=dict(tables),cross_edition_keys=dict(comparisons),cross_edition_conflicts=conflicts,component_totals=dict(totals),reported_total_differences=rounding,roles=dict(Counter(r['analytical_role'] for r in rows)),csv_sha256=sha(target.read_bytes()),csv_content_sha256=sha(raw),sqlite_readback_twice=True,sql_server='NOT_RUN',dispositions=dispositions)
    (out/'road_supplement_qa.json').write_bytes((json.dumps(q,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode());print(json.dumps({k:v for k,v in q.items() if k not in ('tables','dispositions','cross_edition_conflicts','reported_total_differences')},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--evidence',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.evidence,a.out)
