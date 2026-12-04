#!/usr/bin/env python3
"""Selected annual external historical comparison positions; no PDF redistribution."""
import argparse,collections,csv,hashlib,json,re,zipfile
from pathlib import Path
import fitz
PIN='abeed3cb1a15000ce21b0729320a39fe269fa4650e4b813afc7b665f0d3abe55'
EXPECTED={'historical_mase':'b95adcd3ff0102b9322851e2f71657e20044e81182b704d58a660b3a185ffb56','historical_istat':'64c281ff370e21a347e302a8946d78c139905942440c9cb7688015e9950771ea','historical_unem':'4851d341200d2c91671f1dba16cbc73bb894fbffdda608542eadb3ee7d6189b8'}
URLS={'historical_mase':'https://www.mase.gov.it/sites/default/files/archivio/biblioteca/Annuario_statistiche_ambientali_2009.pdf','historical_istat':'https://www.istat.it/wp-content/uploads/2019/03/cap_1.pdf','historical_unem':'https://www.unem.it/wp-content/uploads/2016/01/STATISTICHE.pdf'}
META={'historical_mase':('Istat','Ministero dello sviluppo economico','6.7','THS_T','noncommercial_attribution_printed'),'historical_istat':('Istat','Ministero dello sviluppo economico, Bilancio energetico nazionale','1.13','MTOE','istat_data_cc_by_4_attribution'),'historical_unem':('Unione Petrolifera','Unione Petrolifera; Ministero dello Sviluppo Economico; Istat','67','THS_T','private_review_rights_pending')}
def sha(b):return hashlib.sha256(b).hexdigest()
def words(p):return [(fitz.Rect(w[:4]),w[4]) for w in p.get_text('words')]
def cy(b):return (b.y0+b.y1)/2
def cx(b):return (b.x0+b.x1)/2
def box(b):return ' '.join(f'{v:.3f}' for v in b)
def main():
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--r4',type=Path);g.add_argument('--source-dir',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    results=[];dispositions=[]
    if a.r4:
        assert sha(a.r4.read_bytes())==PIN
        with zipfile.ZipFile(a.r4) as z:
            assert z.testzip() is None;m=json.loads(z.read('manifest.json'));rs={r['family']:(u,r) for u,r in m['new_receipts'].items() if r['family'] in EXPECTED};assert set(rs)==set(EXPECTED)
            data={fam:z.read(r['path']) for fam,(u,r) in rs.items() if u==URLS[fam] and r['sha256']==EXPECTED[fam]}
    else:data={fam:(a.source_dir/(h+'.pdf')).read_bytes() for fam,h in EXPECTED.items()}
    assert set(data)==set(EXPECTED)
    for fam,b in sorted(data.items()):
        u=URLS[fam];r={'sha256':EXPECTED[fam]};assert sha(b)==r['sha256'];publisher,provider,table,unit,rights=META[fam];start=len(results);blank=[]
        with fitz.open(stream=b,filetype='pdf') as d:
            def emit(p,y,label,scope,rect,token):
                value=token.replace('.','') if unit=='THS_T' else token.replace(',','.')
                assert re.fullmatch(r'\d+(?:\.\d+)?',value)
                results.append(dict(family=fam,publisher=publisher,statistical_provider=provider,url=u,snapshot_sha256=r['sha256'],table=table,page=p.number+1,year=y,geo='IT',product_label=label,measure_scope=scope,unit=unit,original_token=token,value=value,bbox=box(rect),revision='preliminary' if fam=='historical_mase' and y==2008 else 'unspecified',rights_status=rights))
            if fam=='historical_istat':
                p=d[59];assert 'Tavola 1.13' in p.get_text() and 'milioni di tonnellate equivalenti' in p.get_text();ws=words(p);header=p.search_for('Prodotti petroliferi');assert len(header)==1;h=header[0]
                yy=[(b,int(t)) for b,t in ws if b.x0<100 and b.y0>h.y1 and re.fullmatch(r'19\d\d|200\d',t)];assert [y for _,y in yy]==list(range(1971,2010))
                for yb,y in yy:
                    hits=[(b,t) for b,t in ws if abs(cy(b)-cy(yb))<2 and h.x0<b.x1<h.x1+8 and re.fullmatch(r'\d+,\d+',t)];assert len(hits)==1,(y,hits);emit(p,y,'Prodotti petroliferi','gross_inland_energy_consumption',*hits[0])
            else:
                pages=[148] if fam=='historical_mase' else list(range(135,140))
                labels=[('Benzina','Benzina','petrol_total'),('Per autotrazione','Gasolio - Per autotrazione','diesel_autotrazione'),('Gas di petrolio liquefatti','Gas di petrolio liquefatti','lpg_total')] if fam=='historical_mase' else [('Benzina Autotrazione','Benzina Autotrazione (1)','petrol_autotrazione'),('Gasolio Autotrazione','Gasolio Autotrazione (2)','diesel_autotrazione'),('G.P.L.','G.P.L.','lpg_total')]
                for n in pages:
                    p=d[n];t=p.get_text();assert 'migliaia di tonnellate' in t;ws=words(p);h=[b for b,t in ws if t=='PRODOTTI' and b.x0<100];assert len(h)==1;head=h[0]
                    yy=[(b,int(re.match(r'\d{4}',t)[0])) for b,t in ws if abs(cy(b)-cy(head))<3 and b.x0>120 and re.fullmatch(r'\d{4}(?:\(a\))?',t)];assert len(yy)==(12 if fam=='historical_mase' else 10)
                    for search,label,scope in labels:
                        hh=[b for b in p.search_for(search) if b.x0<130 and b.y0>head.y1 and b.y0<500];assert len(hh)==1,(fam,n,search,hh);row=hh[0]
                        ww=[(b,t) for b,t in ws if abs(cy(b)-cy(row))<3 and b.x0>130 and re.fullmatch(r'\d{1,3}(?:\.\d{3})*',t)]
                        assigned=collections.defaultdict(list)
                        for b,t in ww:
                            yb,y=min(yy,key=lambda x:abs(cx(x[0])-cx(b)));assert abs(cx(yb)-cx(b))<18;assigned[y].append((b,t))
                        for yb,y in yy:
                            hits=assigned[y]
                            if not hits:assert fam=='historical_unem' and y in range(2015,2019);blank.append((y,scope));continue
                            assert len(hits)==1;emit(p,y,label,scope,*hits[0])
            dispositions.append(dict(family=fam,publisher=publisher,provider=provider,source_sha256=r['sha256'],url=u,rights_status=rights,selected_positions=len(results)-start,empty_headings=blank))
    assert collections.Counter(r['family'] for r in results)=={'historical_mase':36,'historical_istat':39,'historical_unem':138}
    assert len({(r['family'],r['year'],r['measure_scope']) for r in results})==213
    with (a.out/'historical_comparison.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(results[0]),lineterminator='\n');w.writeheader();w.writerows(results)
    qa={'r4_sha256':PIN,'selected_positions':len(results),'sources':dispositions,'export_sha256':sha((a.out/'historical_comparison.csv').read_bytes())};(a.out/'qa.json').write_text(json.dumps(qa,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps(qa,sort_keys=True))
if __name__=='__main__':main()
