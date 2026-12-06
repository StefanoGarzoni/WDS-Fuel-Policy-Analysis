#!/usr/bin/env python3
"""Selected SEC95 expenditure/activity and 2009–10 tourism supplement from frozen cell evidence."""
import argparse, collections, csv, gzip, hashlib, io, json, sqlite3, zipfile
from decimal import Decimal
from pathlib import Path
PIN='87396f19c25b0e3ede50aaa06e0fb483adc7b96c4656e7e1ef95be1862ca8cda'
SOURCE='SOCIOECONOMIC_DEMAND__'
MONTHS='gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split()
REGIONS=set('Piemonte|Valle d\'Aosta/Vallée d\'Aoste|Lombardia|Trentino-Alto Adige|Trentino-A. Adige/Südtirol|Trentino-Alto Adige Südtirol|Veneto|Friuli-Venezia Giulia|Friuli-V.Giulia|Liguria|Emilia-Romagna|Toscana|Umbria|Marche|Lazio|Abruzzo|Molise|Campania|Puglia|Basilicata|Calabria|Sicilia|Sardegna'.split('|'))
COLS=('source_id','parent_sha256','workbook_sha256','member','sheet','row','column','year','month','geo_label','geo_level','measure','native_label','classification','valuation','unit','state','original_value','binary64_hex','number_format','title','residence','accommodation')
def require(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def val(c):
    x=c['value'];return x['repr'] if isinstance(x,dict) and 'repr' in x else x

def run(evidence,out):
    require(sha(evidence.read_bytes())==PIN,'evidence pin');out.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(evidence) as z:
        q=json.loads(z.read('historical/historical_profile.json'));b=z.read('historical/historical_cells.jsonl.gz');require(sha(b)==q['cells_sha256'],'cells pin');families={(w['parent_sha256'],w['member'],w['workbook_sha256']):w['family'] for w in q['workbooks']};s=collections.defaultdict(dict)
        for l in gzip.decompress(b).splitlines():
            c=json.loads(l);k=(c['parent_sha256'],c['member'],c['workbook_sha256']);family=families[k];name=c['member'];sheet=c['sheet']
            if not (family=='accounts_1970_2010' and sheet in {'t'+str(n) for n in (12,13,14,24,25,26,33,34,35,37,38,39)} or family in ('istat_2009','istat_2010') and name in ('Tav2.11.xls','Tav2.31.xls','Tav2.2.xls')):continue
            a=s[(family,*k,sheet)];rc=c['row'],c['col'];require(rc not in a,'duplicate physical cell');a[rc]=c
    rows=[];keys=set();counts=collections.Counter();comparisons=collections.Counter();disagreements=[];nation={};geo_by_year={}
    def emit(c,year,month,geo,level,measure,label,classification,valuation,unit,title,res='',acc='',tour=False):
        raw=val(c);v=c['value'];kind='numeric' if c['type']=='2' else 'published_nonnumeric'
        if kind=='numeric':
            require(isinstance(v,dict) and float.fromhex(v['binary64_hex'])==float(raw),'binary64');n=Decimal(raw);require(n.is_finite(),'finite numeric')
            if tour:require(n>=0 and (n==int(n) if unit=='count' else n<=100),'tourism domain')
        else:require(raw in ('....','..','.'),'unreviewed token');n=None
        r=(SOURCE+('TOURISM_SEASONALITY' if tour else 'ECONOMIC_CONTROLS'),c['parent_sha256'],c['workbook_sha256'],c['member'],c['sheet'],str(c['row']),str(c['col']),str(year),str(month),geo,level,measure,label,classification,valuation,unit,kind,str(raw),v.get('binary64_hex','') if isinstance(v,dict) else '',c['number_format'],title,res,acc)
        k=r[:7];require(k not in keys,'duplicate export');keys.add(k);rows.append(r);counts[measure+'|'+kind]+=1;return n
    def compare(tag,where,a,b):
        if a is None or b is None:comparisons[tag+'|nonnumeric']+=1
        elif a==b:comparisons[tag+'|equal']+=1
        else:comparisons[tag+'|different']+=1;disagreements.append([tag,where,str(a),str(b)])
    for (family,parent,member,wb,sheet),a in sorted(s.items()):
        get=lambda r,c:val(a[r,c]);title=get(1,1) if member!='Tav2.2.xls' else ''
        if family=='accounts_1970_2010':
            n=int(sheet[1:]);base=12 if n<=14 else 24 if n<=26 else 33 if n<=35 else 37
            valuation=('current','previous_year','chain2000')[n-base];require(('prezzi correnti',"anno precedente",'concatenati')[n-base] in ' '.join(title.split()),'valuation basis '+sheet);first=(1992 if base==37 else 1970)+(valuation=='previous_year');axis=[(c,int(Decimal(get(4,c)))) for c in range(2,43) if (4,c) in a];require([y for c,y in axis]==list(range(first,2011)),'year axis '+sheet)
            if base in (12,24):
                measure='production_producer_prices' if base==12 else 'value_added_basic_prices';require(('prezzi al produttore' if base==12 else 'prezzi base') in title,'valuation title');selection=(9,10,23,38,39,44,48,51,54,55,75);classification='SEC95_activity_native'
                for r,token in zip(selection,('Industria in senso stretto','Estrazione di minerali energetici','raffinerie di petrolio','Fabbricazione di mezzi di trasporto','Fabbricazione di autoveicoli','energia elettrica','carburante','Alberghi e ristoranti','Trasporti, magazzinaggio','Trasporti terrestri','TOTALE')):require(token in get(r,1),'activity label '+sheet)
            elif base==33:
                measure='household_expenditure';classification='SEC95_COICOP3_native';require('Coicop a 3 cifre' in title,'COICOP title');selection=(21,33,34,35,36,47,54,55,56,65,68)
                for r,token in zip(selection,('combustibili','Trasporti','Acquisto di mezzi','Spese d\'esercizio','Servizi di trasporto','Vacanze','Alberghi e ristoranti','Pubblici esercizi','Servizi alberghieri','Totale sul territorio','Spesa delle famiglie')):require(token in get(r,1),'COICOP label '+sheet)
            else:
                measure='household_expenditure';classification='SEC95_ISTAT_consumption_native';require('classificazione Istat' in title,'ISTAT classification title');selection=(26,38,39,40,41)
                for r,token in zip(selection,('combustibili','Acquisto mezzi','esclusi i combustibili','Combustibili e lubrificanti','Servizi di trasporto')):require(token in get(r,1),'consumption label '+sheet)
            for r in selection:
                for col,y in axis:emit(a[r,col],y,0,'Italia','country',measure,get(r,1),classification,valuation,'million_euro' if y>=1999 else 'million_eurolire',title)
        elif member=='Tav2.31.xls':
            y=int(family[-4:]);mo=MONTHS.index(sheet.strip().lower())+1;shift=int(y==2009 and mo==3);require(get(5+shift,2).strip().lower()==MONTHS[mo-1],'month label')
            require([get(2+shift,c).strip() for c in (2,6,10)]==['ESERCIZI ALBERGHIERI','ESERCIZI COMPLEMENTARI','TOTALE ESERCIZI RICETTIVI'],'accommodation axis');require([get(3+shift,c).strip() for c in range(2,14,2)]==['ITALIANI','STRANIERI']*3,'residence axis');require([get(4+shift,c).strip() for c in range(2,14)]==['Arrivi','Presenze']*6,'measure axis')
            end=next(r for (r,c),x in a.items() if c==1 and x['value']=='ITALIA');rs=[r for r in range(6+shift,end+1) if (r,1) in a];labels=[get(r,1).strip() for r in rs];require(len(labels)==(127 if y==2009 else 130) and len(set(labels))==len(labels),'geography census')
            if y in geo_by_year:require(set(labels)==geo_by_year[y],'monthly geography drift')
            else:geo_by_year[y]=set(labels)
            for r,label in zip(rs,labels):
                level='country' if label=='ITALIA' else 'region' if label in REGIONS else 'autonomous_province' if label in ('Bolzano/Bozen','Trento') else 'province';v=[]
                for c in range(2,14):v.append(emit(a[r,c],y,mo,label,level,('arrivals','nights')[(c-2)%2],get(r,1),'ISTAT_2009_2010_native','reported','count',title,('domestic','foreign')[((c-2)%4)//2],('hotels','other','all')[(c-2)//4],True))
                for i in range(4):compare('accommodation_sum',[y,mo,label,i],v[i]+v[i+4] if v[i] is not None and v[i+4] is not None else None,v[i+8])
                if level=='country':nation[y,mo]=v
        elif member=='Tav2.11.xls':
            y=int(family[-4:]);require([get(4,c).strip().lower() for c in range(2,14)]==MONTHS and get(3,14)=='Anno','occupancy axis');require(get(5,1)=='UTILIZZAZIONE LORDA' and get(29,1)=='UTILIZZAZIONE NETTA','occupancy blocks')
            for start,measure in ((6,'gross_occupancy'),(31,'net_occupancy')):
                for r in range(start,start+23):
                    label=get(r,1).strip();require(label=='ITALIA' or label in REGIONS or label in ('Bolzano/Bozen','Trento'),'occupancy geo');level='country' if label=='ITALIA' else 'autonomous_province' if label in ('Bolzano/Bozen','Trento') else 'region'
                    for c in range(2,15):emit(a[r,c],y,c-1 if c<14 else 0,label,level,measure,get(r,1),'ISTAT_2009_2010_native','reported','percent',title,acc='reported_occupancy_scope',tour=True)
    # Compare independent printed national monthly table, without merging editions.
    for (family,parent,member,wb,sheet),a in s.items():
        if member!='Tav2.2.xls':continue
        y=int(family[-4:]);header=5 if y==2009 else 4
        for i in range(3):
            start=header+2+14*i
            for mo in range(1,13):
                for k,c in enumerate((2,3,5,6)):
                    r=start+mo-1;require(val(a[r,1]).strip().lower()==MONTHS[mo-1],'national month');compare('national_monthly_cross_table',[y,mo,i,k],nation[y,mo][4*i+k],Decimal(val(a[r,c])))
    require(len(nation)==24 and len(geo_by_year)==2,'complete tourism scope');require(len(rows)==42510 and comparisons=={'accommodation_sum|equal':12328,'accommodation_sum|nonnumeric':8,'national_monthly_cross_table|equal':288},'frozen supplement census');rows.sort();target=out/'historical_supplement.csv.gz'
    with target.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g,io.TextIOWrapper(g,encoding='utf-8',newline='') as t:
        w=csv.writer(t,lineterminator='\n');w.writerow(COLS);w.writerows(rows)
    with gzip.open(target,'rt',encoding='utf-8',newline='') as f:
        r=csv.reader(f);require(tuple(next(r))==COLS and [tuple(x) for x in r]==rows,'CSV exact readback')
    db=sqlite3.connect(':memory:');db.execute('CREATE TABLE d('+','.join(c+' TEXT NOT NULL' for c in COLS)+',PRIMARY KEY('+','.join(COLS[:7])+'))');db.executemany('INSERT INTO d VALUES('+','.join('?' for _ in COLS)+')',rows);db.commit();query='SELECT * FROM d ORDER BY '+','.join(COLS[:7]);require(db.execute(query).fetchall()==rows and db.execute(query).fetchall()==rows,'SQLITE exact readback');db.close()
    qa={'status':'HISTORICAL_SUPPLEMENT_SELECTED_LOCAL_PASS','evidence_sha256':PIN,'csv_sha256':sha(target.read_bytes()),'csv_content_sha256':sha(gzip.decompress(target.read_bytes())),'rows':len(rows),'counts':dict(counts),'comparisons':dict(comparisons),'disagreements':disagreements,'geographies':{y:len(v) for y,v in geo_by_year.items()},'sql_server':'NOT_RUN'};(out/'historical_supplement_qa.json').write_text(json.dumps(qa,sort_keys=True,indent=2,ensure_ascii=False)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in qa.items() if k!='disagreements'},sort_keys=True),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--evidence',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.evidence,a.out)
