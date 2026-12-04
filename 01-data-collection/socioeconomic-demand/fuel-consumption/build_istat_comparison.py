#!/usr/bin/env python3
"""Selected Istat comparison archive, retaining original bytes and independent source IDs."""
import argparse, csv, hashlib, io, json, re, zipfile
from decimal import Decimal
from pathlib import Path
import fitz
PIN='abeed3cb1a15000ce21b0729320a39fe269fa4650e4b813afc7b665f0d3abe55'
SOURCES={
'historical_mase':('SOCIOECONOMIC_DEMAND__FUEL_CONSUMPTION_ISTAT_ENV','fuel-consumption/istat-environmental','b95adcd3ff0102b9322851e2f71657e20044e81182b704d58a660b3a185ffb56','https://www.mase.gov.it/sites/default/files/archivio/biblioteca/Annuario_statistiche_ambientali_2009.pdf','Istat, Statistiche ambientali 2009, tavola 6.7; MISE; noncommercial reproduction with attribution (PDF page 6)'),
'historical_istat':('SOCIOECONOMIC_DEMAND__FUEL_CONSUMPTION_ISTAT_HISTORY','fuel-consumption/istat-history','64c281ff370e21a347e302a8946d78c139905942440c9cb7688015e9950771ea','https://www.istat.it/wp-content/uploads/2019/03/cap_1.pdf','Istat, L’Italia in 150 anni, tavola 1.13; MISE/BEN; CC BY 4.0 unless otherwise stated, https://www.istat.it/note-legali/')}
SCOPE='family reference_start reference_end grain geo_level geo_code geo_name product_code product_label channel source_unit'.split()
FACT=['source_id','observation_key','fact_value_id']+SCOPE+['cell_state','value','value_scale']
EVI='source_id fact_value_id snapshot_sha256 locator_kind sheet_index sheet_name row_no column_no page bbox revision evidence_role original_token unit_basis quality_flag'.split()
SNAP='source_id snapshot_sha256 raw_file_path retrieved_at published_at'.split()
SRC='source_id category dataset_slug official_url'.split()
def sha(b):return hashlib.sha256(b).hexdigest()
def ident(x):return sha(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode('utf-8'))
def csv_bytes(fields,rows):
 f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);return f.getvalue().encode('utf-8')
def cy(b):return (b.y0+b.y1)/2
def cx(b):return (b.x0+b.x1)/2
def extract(data):
 facts=[];evidence=[]
 for fam,(source,slug,h,url,rights) in sorted(SOURCES.items()):
  b=data[fam];assert sha(b)==h
  with fitz.open(stream=b,filetype='pdf') as d:
   def emit(page,y,product,label,unit,rect,token):
    value=token.replace('.','') if unit=='THS_T' else token.replace(',','.')
    assert re.fullmatch(r'\d+(?:\.\d+)?',value)
    v=format(Decimal(value).normalize(),'f') if Decimal(value) else '0'
    scope=[fam,f'{y}-01-01',f'{y}-12-31','annual','country','IT','Italia',product,label,'',unit];o=ident([source,*scope]);fid=ident([o,'numeric',v])
    facts.append(dict(source_id=source,observation_key=o,fact_value_id=fid,**dict(zip(SCOPE,scope)),cell_state='numeric',value=v,value_scale=max(0,-Decimal(v).as_tuple().exponent)))
    evidence.append(dict(source_id=source,fact_value_id=fid,snapshot_sha256=h,locator_kind='pdf',sheet_index='',sheet_name='',row_no='',column_no='',page=page.number+1,bbox=' '.join(f'{v:.3f}' for v in rect),revision='preliminary' if fam=='historical_mase' and y==2008 else 'unspecified',evidence_role='external_historical_comparison',original_token=token,unit_basis='native_header',quality_flag=''))
   if fam=='historical_istat':
    p=d[59];assert 'Tavola 1.13' in p.get_text() and 'milioni di tonnellate equivalenti' in p.get_text();ws=[(fitz.Rect(w[:4]),w[4]) for w in p.get_text('words')];head=p.search_for('Prodotti petroliferi');assert len(head)==1;head=head[0]
    yy=[(b,int(t)) for b,t in ws if b.x0<100 and b.y0>head.y1 and re.fullmatch(r'19\d\d|200\d',t)];assert [y for _,y in yy]==list(range(1971,2010))
    for yb,y in yy:
     hits=[(b,t) for b,t in ws if abs(cy(b)-cy(yb))<2 and head.x0<b.x1<head.x1+8 and re.fullmatch(r'\d+,\d+',t)];assert len(hits)==1;emit(p,y,'gross_inland_energy_consumption','Prodotti petroliferi','MTOE',*hits[0])
   else:
    assert 'non\ncommerciali' in d[5].get_text() or 'commerciali e con citazione' in d[5].get_text()
    p=d[148];assert 'migliaia di tonnellate' in p.get_text();ws=[(fitz.Rect(w[:4]),w[4]) for w in p.get_text('words')];hh=[b for b,t in ws if t=='PRODOTTI' and b.x0<100];assert len(hh)==1;head=hh[0]
    yy=[(b,int(re.match(r'\d{4}',t)[0])) for b,t in ws if abs(cy(b)-cy(head))<3 and b.x0>120 and re.fullmatch(r'\d{4}(?:\(a\))?',t)];assert [y for _,y in yy]==list(range(1997,2009))
    for search,label,product in [('Benzina','Benzina','petrol_total'),('Per autotrazione','Gasolio - Per autotrazione','diesel_autotrazione'),('Gas di petrolio liquefatti','Gas di petrolio liquefatti','lpg_total')]:
     hh=[b for b in p.search_for(search) if b.x0<130 and b.y0>head.y1 and b.y0<500];assert len(hh)==1;row=hh[0]
     ww=[(b,t) for b,t in ws if abs(cy(b)-cy(row))<3 and b.x0>130 and re.fullmatch(r'\d{1,3}(?:\.\d{3})*',t)];assigned={}
     for b,t in ww:
      yb,y=min(yy,key=lambda x:abs(cx(x[0])-cx(b)));assert abs(cx(yb)-cx(b))<18 and y not in assigned;assigned[y]=(b,t)
     assert len(assigned)==12
     for _,y in yy:emit(p,y,product,label,'THS_T',*assigned[y])
 assert len(facts)==len(evidence)==75 and len({r['fact_value_id'] for r in facts})==75
 assert len({(r['source_id'],r['snapshot_sha256'],r['page'],r['bbox']) for r in evidence})==75
 return facts,evidence

def main():
 p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--r4',type=Path);g.add_argument('--verify-package',type=Path);p.add_argument('--out',type=Path);a=p.parse_args()
 if a.verify_package:
  with zipfile.ZipFile(a.verify_package) as z:
   assert z.testzip() is None;m=json.loads(z.read('manifest.json'));assert set(z.namelist())==set(m['member_sha256'])|{'manifest.json'}
   for n,h in m['member_sha256'].items():assert sha(z.read(n))==h
   data={fam:z.read('raw/'+v[2]+'.pdf') for fam,v in SOURCES.items()};facts,evidence=extract(data)
   assert csv_bytes(FACT,facts)==z.read('facts.csv') and csv_bytes(EVI,evidence)==z.read('evidence.csv')
   print('ISTAT_ORIGINAL_REPLAY_PASS',len(facts));return
 assert a.out and sha(a.r4.read_bytes())==PIN
 data={};sources=[];snaps=[];members={};attribution=[]
 with zipfile.ZipFile(a.r4) as z:
  assert z.testzip() is None;m=json.loads(z.read('manifest.json'));rs={r['family']:(u,r) for u,r in m['new_receipts'].items() if r['family'] in SOURCES}
  for fam,(source,slug,h,url,rights) in sorted(SOURCES.items()):
   u,r=rs[fam];assert u==url and r['sha256']==h;b=z.read(r['path']);assert sha(b)==h and len(b)==r['size_bytes'];data[fam]=b;path='raw/'+h+'.pdf';members[path]=b
   sources.append(dict(source_id=source,category='socioeconomic-demand',dataset_slug=slug,official_url=url));snaps.append(dict(source_id=source,snapshot_sha256=h,raw_file_path='release:cat4-mase-r8-delta-20261204/WDS_MASE_ISTAT_COMPARISON_R9.zip!'+path,retrieved_at=r['retrieved_at_utc'][:19],published_at=''));attribution.append(dict(source_id=source,sha256=h,url=url,rights=rights))
 facts,evidence=extract(data)
 for n,fields,rows in [('facts.csv',FACT,facts),('evidence.csv',EVI,evidence),('snapshots.csv',SNAP,snaps),('sources.csv',SRC,sources)]:members[n]=csv_bytes(fields,rows)
 manifest=dict(status='ACADEMIC_NONCOMMERCIAL_SCOPE',source_r4_sha256=PIN,attribution=attribution,excluded_unem={'sha256':'4851d341200d2c91671f1dba16cbc73bb894fbffdda608542eadb3ee7d6189b8','url':'https://www.unem.it/wp-content/uploads/2016/01/STATISTICHE.pdf','positions':138,'reason':'redistribution permission unverified; comparison only outside canonical rebuild'},member_sha256={k:sha(v) for k,v in sorted(members.items())},counts={'sources':2,'snapshots':2,'facts':75,'evidence':75})
 members['manifest.json']=(json.dumps(manifest,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode('utf-8')
 with zipfile.ZipFile(a.out,'x') as z:
  for k,v in sorted(members.items()):
   i=zipfile.ZipInfo(k,(2026,12,4,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v,compresslevel=3)
 with zipfile.ZipFile(a.out) as z:assert z.testzip() is None
 print(json.dumps({'archive_sha256':sha(a.out.read_bytes()),'size_bytes':a.out.stat().st_size,**manifest['counts']}))
if __name__=='__main__':main()
