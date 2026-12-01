#!/usr/bin/env python3
"""Selected exact numerical claims in the archived Experian–UNRAE press release.
Native word boxes, not a reconstruction of financing microdata. Canonical occurrence per claim.
"""
import argparse,collections, json, zipfile
from decimal import Decimal as D
from pathlib import Path
import fitz
from normalize_unrae_r9 import PIN,SID,FIELDS,META,req,sha,digest,save,jwrite
DOC='8a19f7d5cdd5d4998e50bb44ee89a5d7585f6121b5d643c76703314ad3b8e283'
# Page, PyMuPDF block/line/word, exact token, normalized value, metric, segment, label, period start/end, comparison year, additional flags.
Y25=('2025-01-01','2025-12-31');Y24=('2024-01-01','2024-12-31');J25=('2025-01-01','2025-11-30');J24=('2024-01-01','2024-11-30');N25=('2025-11-01','2025-11-30')
CLAIMS=[
(1,(5,2,10),'(-2,5%),','-2.5','credit_new_registration_yoy_pct','new','All new cars',Y25,2024,''),
(1,(8,1,1),'(1.538.378','1538378','credit_new_registration_count','new','All new cars',Y25,None,''),
(1,(8,3,1),'+11%','11','credit_request_yoy_pct','new','All new cars',N25,2024,'rounded_press_value'),
(1,(8,4,3),'(39,9%),','39.9','credit_registration_price_share_pct','new','EUR 15000–25000',Y25,None,''),
(1,(8,5,18),'3,9','3.9','credit_request_vehicle_price_share_change_pp','new','Vehicle price > EUR 25000',Y25,2024,''),
(2,(0,2,3),'36%','36','credit_market_age_share_pct','new','Age 46–60',Y25,None,'denominator_market_unspecified'),
(2,(0,3,17),'15,3%.','-15.3','credit_new_registration_yoy_pct','new','Age 18–29',Y25,2024,'negative_from_prose'),
(2,(2,1,0),'1,8%','1.8','credit_used_transfer_yoy_pct','used','All used cars',Y25,2024,''),
(2,(2,1,9),'4,5%','4.5','credit_request_yoy_pct','used','All used cars',Y25,2024,''),
(2,(2,3,13),'10,4%','10.4','credit_request_yoy_pct','used','Duration > 5 years',Y25,2024,''),
(2,(2,4,5),'40,8%','40.8','credit_financing_duration_share_pct','used','Duration > 5 years',Y25,None,'financing_as_reported'),
(2,(2,6,1),'0,74','0.74','credit_market_price_share_change_pp','used','EUR 15000–35000',Y25,2024,'denominator_market_unspecified'),
(2,(3,0,16),'(34%),','34','credit_request_age_share_pct','used','Age 46–60',Y25,None,''),
(2,(3,1,18),'+2,9%','2.9','credit_used_transfer_yoy_pct','used','Age 18–29',Y25,2024,''),
(2,(3,2,12),'(+5,3%','5.3','credit_used_transfer_yoy_pct','used','Age 61–75',Y25,2024,''),
(2,(3,3,2),'+7,6%','7.6','credit_used_transfer_yoy_pct','used','Age > 75',Y25,2024,''),
(2,(3,4,5),'34%','34','credit_request_area_share_pct','used','Sicilia + Campania + Puglia',Y25,None,'regional_aggregate'),
(2,(5,1,12),'40,1%','40.1','credit_new_registration_fuel_share_pct','new','HEV',Y24,None,''),
(2,(5,2,0),'44,3%','44.3','credit_new_registration_fuel_share_pct','new','HEV',Y25,None,''),
(2,(5,2,16),'34,8%','34.8','credit_used_transfer_yoy_pct','used','HEV',J25,2024,'jan_nov_comparison'),
(2,(5,3,16),'7,7%','7.7','credit_used_transfer_fuel_share_pct','used','HEV',J24,None,'jan_nov_comparison'),
(2,(5,3,18),'10,2%','10.2','credit_used_transfer_fuel_share_pct','used','HEV',J25,None,'jan_nov_comparison'),
(2,(5,5,4),'6,2%','6.2','credit_new_registration_fuel_share_pct','new','BEV',Y25,None,''),
(2,(7,1,13),'43,1%','43.1','credit_request_yoy_pct','commercial','Duration 2–3 years',Y25,2024,''),
(2,(7,4,0),'27,4%,','27.4','credit_request_yoy_pct','commercial','Financed amount up to EUR 15000',Y25,2024,''),
(2,(7,4,11),'15,2%.','-15.2','credit_request_yoy_pct','commercial','Financed amount EUR 35001–50000',Y25,2024,'negative_from_prose'),
]
TABLE='credit_press_claims'; HEADING='Osservatorio Credit & Mobility — mercato auto 2025'; FULL_URL='https://unrae.it/files/Osservatorio%20Credit%20%20Mobility%20-%20Febbraio%202026%20-%20finale_6996d806a9b29.pdf'
def numeric_token(token,flags):
 s=token.strip('(),.').rstrip('%').replace('.','').replace(',','.');v=D(s)
 return -abs(v) if 'negative_from_prose' in flags else v

def build(archive):
 req(digest(archive)==PIN and fitz.VersionBind=='1.26.7','source pin/version')
 with zipfile.ZipFile(archive) as z:
  mf=json.loads(z.read('review_manifest.json'));req(z.testzip() is None and len(mf)==31 and set(z.namelist())=={x['path'] for x in mf}|{'review_manifest.json'},'archive inventory')
  for x in mf:
   b=z.read(x['path']);req(len(b)==x['bytes'] and sha(b)==x['sha256'],'archive member '+x['path'])
  inv=json.loads(z.read('document_inventory.json'));m=next(x for x in inv if x['sha256']==DOC);b=z.read('supplementary_pdfs/'+DOC+'.pdf');req(sha(b)==DOC and len(b)==188590==m['bytes'] and not m['used_in_s09'],'source identity');req(m['published_date']=='2026-02-19' and m['publication_date_status']=='official_article_unique','publication date');meta=[dict(zip(META,[SID,DOC,m['archive_sha256'],m['archive_name'],m['member_path'],m['url'],m['published_date'],m['retrieved_at'],m['publication_date_status']]))]
 rows=[];locators=[]
 with fitz.open(stream=b,filetype='pdf') as doc:
  req(len(doc)==3,'page census')
  for i,(page,loc,token,value,metric,segment,label,period,comp,extra) in enumerate(CLAIMS,1):
   pg=doc[page-1];ww=[w for w in pg.get_text('words') if tuple(w[5:8])==loc];req(len(ww)==1 and ww[0][4]==token,'native word locator '+str(i));w=ww[0];req(numeric_token(token,extra)==D(value),'numeric normalization '+str(i));box=[round(v,3) for v in w[:4]];cid=sha(json.dumps([DOC,page,TABLE,i,1],separators=(',',':')).encode());flag='native_prose_claim'+(';' + extra if extra else '')
   rows.append(dict(zip(FIELDS,(SID,DOC,cid,'annual',page,TABLE,i,1,'IT','credit_press_'+segment,HEADING,label,'category',None,metric,*period,None,2025,comp,token,'numeric',value,json.dumps(box,separators=(',',':')),flag))))
   # Source paragraph's text and hash provide auditable context for denominator and sign.
   para=' '.join(x[4] for x in pg.get_text('words') if x[5]==loc[0]);locators.append(dict(row_no=i,page=page,word_locator=list(loc),token=token,bbox=box,paragraph_sha256=sha(para.encode()),metric=metric,scope=segment,period=list(period),comparison_year=comp))
  req(any(l.get('uri','').endswith('/7529/osservatorio-credit-mobility') for l in doc[1].get_links()),'linked full report')
 req(len(rows)==len({r['cell_id'] for r in rows})==26,'census')
 qa=dict(scope='selected exact native prose claims; no forecasts, approximations, repeated mentions or implied loan grants',positions=len(rows),documents=1,pages=2,metric_counts=dict(collections.Counter(r['metric'] for r in rows)),scope_counts=dict(collections.Counter(r['market_scope'] for r in rows)),native_token_matches=len(rows),locators=locators,grouped_checksums=len({(r['source_snapshot_sha256'],r['table_key'],r['metric']) for r in rows}),full_report_article='https://unrae.it/pubblicazioni/osservatorio-credit-mobility/7529/osservatorio-credit-mobility',full_report_pdf=FULL_URL,full_report_included=False,exclusions=['Repeated headline/bullet/quote values','Approximate five-region share (quasi 60%)','2026 forecast and January 2026 quoted commentary outside selected 2025 scope','Methodology database sizes, corporate details and thresholds as standalone observations','No loan approvals, loan disbursements, individual records or causal claims inferred'])
 return rows,meta,qa

def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();rows,meta,qa=build(a.archive);a.out.mkdir(parents=True,exist_ok=False);save(a.out/'unrae_r11_cells.csv',FIELDS,rows);save(a.out/'unrae_r11_snapshots.csv',META,meta);jwrite(a.out/'unrae_r11_qa.json',qa);print('UNRAE_R11_NORMALIZATION_PASS',len(rows),len(meta),qa['native_token_matches'],qa['grouped_checksums'],qa['scope_counts']);print({f.name:digest(f) for f in sorted(a.out.iterdir())})
if __name__=='__main__':main()
