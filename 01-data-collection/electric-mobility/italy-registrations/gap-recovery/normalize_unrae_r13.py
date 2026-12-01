#!/usr/bin/env python3
"""Frozen printed chart labels, official Credit & Mobility Feb 2026. No height estimates."""
import argparse,calendar,collections,json,zipfile,datetime as dt
from decimal import Decimal as D
from pathlib import Path
import fitz
from normalize_unrae_r9 import SID,FIELDS,META,req,sha,digest,save,jwrite
PIN='944735d0645be224908345097c4990e5ea16457382045c7c3a722ea2422585c8'
DOC='5b4667d17ace8791779a008c84f53515650f61c03645795d86bc9b60a0f175bc'
MEMBER='pdf/'+DOC+'.pdf'; ARCHIVE='WDS_UNRAE_CREDIT_MOBILITY_FULL_REVIEW.zip'
ARTICLE='https://unrae.it/pubblicazioni/osservatorio-credit-mobility/7529/osservatorio-credit-mobility'
URL='https://unrae.it/files/Osservatorio%20Credit%20%20Mobility%20-%20Febbraio%202026%20-%20finale_6996d806a9b29.pdf'
RETRIEVED='2026-12-01T09:31:21.148571+00:00'
FLAG='manual_visual_printed_label;chart_region_bbox'
# page, chart key, literal title, scope, rows, series (metric, period year, end month, comparison, flag)
# Published bars are rounded distributions and independent printed changes (not relative changes of shares).
def specs():
 s=[]
 gender=['Donne','Uomini','Società']; age=['18-29','30-45','46-60','61-75','oltre 75']
 duration=['fino a 2 anni','> 2 - 3 anni','> 3 - 4 anni','> 4 - 5 anni','> 5 anni'];price=['fino a 15.000','15.001 - 25.000','25.001 - 35.000','35.001 - 50.000','> 50.000'];fuel=['Benzina','Diesel','Gpl','Metano','Ibride (HEV)','Ibride plug-in (PHEV+Rex)','Elettriche (BEV)','Totale ECV (BEV+PHEV+Rex)']
 def ser(metric,y=2025,m=12,comp=None,flag=''):return ('r13_'+metric,y,m,comp,flag)
 def three(prefix,years=(2024,2025),month=12,flag=''):
  return [ser(prefix+'_share_pct',y,month,flag=flag) for y in years]+[ser(prefix+'_reported_change_pct',2025,month,2024,flag)]
 def add(p,key,h,scope,labels,values,series,*,total=None):
  req(len(labels)==len(values),'spec labels');table='r13_'+key
  for i,(label,tokens) in enumerate(zip(labels,values),1):
   ts=tokens.split();req(len(ts)==len(series),'spec width '+key)
   for j,(t,(metric,y,m,comp,flag)) in enumerate(zip(ts,series),1):
    if t=='?':continue
    role='total' if label==total else 'category';parent=None
    if total and label in fuel[5:7]:parent=total
    # ECV is overlapping subtotal, not grand total.
    if label==total:role='subtotal'
    if p==14 and j==1 and i<=2:flag='prose_rounding_difference'
    s.append((p,table,i,j,h,scope,label,role,parent,metric,y,m,comp,t,flag))
 add(10,'new_gender','Distribuzioni Genere - 12 mesi 2025','credit_full_new',gender,['22.4% 32.0%','31.4% 52.7%','46.2% 15.4%'],[ser('registrations_gender_share_pct'),ser('requests_gender_share_pct')])
 add(11,'new_age','Distribuzioni età - 12 mesi 2025','credit_full_new',age,['7.2% 8.8%','23.1% 25.5%','36.1% 38.9%','27.1% 22.9%','6.5% 3.9%'],[ser('registrations_age_share_pct',flag='age_denominator_unspecified'),ser('requests_age_share_pct',flag='age_denominator_unspecified')])
 for key,head,prefix,vs in [('new_requests_gender','Richieste di Finanziamento Auto Nuova','new_only_requests_gender',['37.4% 37.7% -7.3%','56.5% 56.3% -8.1%','6.1% 6.1% -9.1%']),('lease_gender','Richieste di Finanziamento Leasing e Renting','lease_requests_gender',['13.7% 12.1% -8.7%','42.9% 39.9% -4.2%','43.4% 48.0% 13.9%']),('new_all_gender','Immatricolazioni auto nuova, leasing e renting','registrations_gender',['24.1% 22.4% -9.5%','33.9% 31.4% -9.7%','42.0% 46.2% 7.3%'])]:add(12,key,head,'credit_full_new',gender,vs,three(prefix))
 add(13,'new_duration','Durata richieste di finanziamento per auto nuova','credit_full_new',duration,['6.7% 7.8% 14.4%','37.0% 33.5% -11.2%','34.1% 35.1% 0.8%','12.4% 13.2% 3.8%','9.8% 10.4% 4.0%'],three('requests_duration'))
 add(14,'new_price','Distribuzione fasce di prezzo','credit_full_new',price,['6.5% 23.5%','39.9% 37.6%','29.8% 22.1%','15.3% 10.7%','8.6% 6.1%'],[ser('registered_vehicle_price_share_pct'),ser('requested_credit_amount_share_pct')])
 add(15,'new_balloon','Distribuzione importo Maxi Rata finale contratti finanziamento auto nuova','credit_full_new',['5,000 €','10,000 €','15,000 €','20,000 €','>20,000 €'],['1.4% 2.5% 60.6%','11.9% 12.4% -10.9%','34.0% 31.1% -21.7%','29.2% 29.4% -13.9%','23.5% 24.5% -10.8%'],three('contract_balloon',flag='literal_amount_bins'))
 add(19,'new_fuel','ALIMENTAZIONI IMMATRICOLAZIONI','credit_full_new',fuel,['29.0% 24.3% -18.3%','13.9% 9.4% -33.7%','9.4% 9.2% -3.7%','0.1% 0.0% -99.7%','40.1% 44.3% 7.7%','3.4% 6.5% 89.3%','4.2% 6.2% 44.0%','7.6% 12.7% 64.2%'],three('registration_fuel'),total=fuel[-1])
 add(20,'new_segment','SEGMENTI IMMATRICOLAZIONI','credit_full_new',['Sportive','S.Wagon','MPV','E/F-SUV','E/F-BERLINE','D-SUV','D-BERLINE','C-SUV','C-BERLINE','B-SUV','B-BERLINE','A-SUV','A-BERLINE'],['0.8% 0.7% 2.1%','2.8% 3.4% -20.8%','2.1% 2.1% -2.8%','1.5% 1.5% -7.0%','0.2% 0.2% -12.9%','7.6% 6.5% 14.9%','1.0% 1.1% -6.9%','20.0% 19.2% 1.3%','4.8% 4.6% 1.8%','31.0% 28.0% 8.1%','17.0% 20.7% -20.2%','2.2% 2.2% -4.2%','9.2% 9.7% -8.3%'],three('registration_segment',(2025,2024)))
 add(24,'used_gender','Distribuzioni Genere - 12 mesi 2025','credit_full_used',gender,['37.2% 35.0%','57.3% 61.5%','5.5% 3.4%'],[ser('used_legend_immatricolazioni_gender_share_pct',flag='used_legend_conflict'),ser('requests_gender_share_pct')])
 add(25,'used_age','Distribuzioni età - 12 mesi 2025','credit_full_used',age,['13.2% 18.6%','27.8% 29.6%','35.7% 33.8%','18.4% 16.4%','4.8% 1.7%'],[ser('used_legend_immatricolazioni_age_share_pct',flag='used_legend_conflict;age_denominator_unspecified'),ser('requests_age_share_pct',flag='age_denominator_unspecified')])
 add(26,'used_duration','Durata richieste di finanziamento','credit_full_used',duration,['5.9% 6.2% -1.5%','14.4% 15.1% -0.8%','18.6% 19.3% 0.4%','20.4% 20.9% 1.2%','40.8% 38.5% 10.4%'],three('requests_duration',(2025,2024),flag='printed_growth_basis_uncertain'))
 add(27,'used_price','Distribuzione fasce di prezzo','credit_full_used',price,['75.0% -0.95pp 63.0% -0.95pp','16.2% +0.50pp 26.4% +0.50pp','5.5% +0.24pp 7.5% +0.24pp','2.2% +0.17pp 2.5% +0.17pp','1.1% +0.03pp 0.8% +0.03pp'],[ser('transfer_vehicle_price_share_pct',m=11,flag='jan_nov'),ser('transfer_vehicle_price_printed_delta_pp',m=11,flag='jan_nov;duplicate_pp_labels;comparison_unspecified'),ser('requested_credit_amount_share_pct'),ser('requested_credit_amount_printed_delta_pp',flag='duplicate_pp_labels;comparison_unspecified')])
 add(31,'used_fuel',"ALIMENTAZIONI TRASFERIMENTI DI PROPRIETA'",'credit_full_used',fuel,['38.7% 38.6% 1.7%','44.9% 41.5% -6.0%','4.8% 5.3% 11.4%','2.2% 2.1% -2.9%','7.7% 10.2% 34.8%','1.0% 1.3% 36.4%','0.8% 1.1% 41.1%','1.8% 2.4% 38.5%'],three('transfer_fuel',month=11,flag='jan_nov'),total=fuel[-1])
 add(32,'used_segment',"SEGMENTI TRASFERIMENTI DI PROPRIETA'",'credit_full_used',['A-BERLINE','A-SUV','B-BERLINE','B-SUV','C-BERLINE','C-SUV','D-BERLINE','D-SUV','E/F-BERLINE','E/F-SUV','MPV','S.Wagon','Sportive'],['18.4% 17.7% -2.0%','0.5% 0.7% 43.0%','26.5% 25.9% ?','10.6% 12.2% 17.1%','9.4% 9.3% 0.5%','9.2% 9.8% 8.6%','1.5% 1.5% -2.4%','4.9% 5.0% 3.7%','0.6% 0.5% -6.0%','1.3% 1.3% -2.9%','9.2% 8.8% -2.8%','5.7% 5.2% -7.1%','2.2% 2.2% 1.5%'],three('transfer_segment',month=11,flag='jan_nov'))
 add(38,'commercial_duration','Durata richieste di finanziamento','credit_full_commercial',duration,['7.8% 7.8% 15.8%','16.3% 20.0% 43.1%','23.0% 23.6% 18.9%','33.2% 30.3% 6.1%','19.8% 18.2% 7.0%'],three('requests_duration'))
 add(39,'commercial_price','Distribuzione fasce di prezzo richieste finanziamento','credit_full_commercial',price,['48.1% 53.0% 27.4%','32.3% 29.7% 6.3%','13.5% 12.9% 10.3%','5.4% 3.9% -15.2%','0.6% 0.6% 7.1%'],three('requested_credit_amount'))
 return s
PAGES=tuple(sorted({x[0] for x in specs()}))
PENDING={6:'monthly YoY new combined; overlapping/partial labels',7:'monthly distribution new combined; overlapping/partial labels',8:'monthly YoY new/leasing series; overlapping/partial labels',9:'monthly distribution new/leasing series; overlapping/partial labels',16:'regional YoY new',17:'regional shares new',18:'top-five maps new',22:'monthly distribution used',23:'monthly YoY used',28:'regional YoY used',29:'regional shares used',30:'top-five maps used',34:'regional commercial new provisional',35:'regional commercial transfers 11 months',36:'regional commercial requests',37:'commercial top-five maps'}
def records(charts):
 rr=[]
 for p,table,r,c,h,scope,lab,role,par,metric,y,m,comp,t,flag in specs():
  v=D(t.removesuffix('%').removesuffix('pp'));cid=sha(json.dumps([DOC,p,table,r,c],separators=(',',':')).encode());bbox=json.dumps(charts[p]['bbox'],separators=(',',':'));rr.append(dict(zip(FIELDS,(SID,DOC,cid,'annual',p,table,r,c,'IT',scope,h,lab,role,par,metric,f'{y}-01-01',f'{y}-{m:02d}-{calendar.monthrange(y,m)[1]}',None,2025,comp,t,'numeric',str(v),bbox,FLAG+(';' +flag if flag else '')))))
 return rr

def metadata():return [dict(zip(META,(SID,DOC,PIN,ARCHIVE,MEMBER,URL,'2026-02-19',RETRIEVED,'official_article_unique')))]
def checks(rows):
 out=[]; groups=collections.defaultdict(list)
 for r in rows:
  if r['metric'].endswith('_share_pct') and r['role']!='subtotal':groups[(r['table_key'],r['metric'],r['period_start'])].append(D(r['value']))
 for k,vs in sorted(groups.items()):
  tot=sum(vs);tol=D('.05')*len(vs);out.append(dict(group=list(k),actual=str(tot),expected='100',tolerance=str(tol),passed=abs(tot-D(100))<=tol))
 for page in [19,31]:
  for y in [2024,2025]:
   vv={r['label']:D(r['value']) for r in rows if r['page']==page and r['period_start'].startswith(str(y)) and r['metric'].endswith('_share_pct')};actual=vv['Ibride plug-in (PHEV+Rex)']+vv['Elettriche (BEV)'];expected=vv['Totale ECV (BEV+PHEV+Rex)'];out.append(dict(group=[page,y,'ECV subtotal'],actual=str(actual),expected=str(expected),tolerance='.15',passed=abs(actual-expected)<=D('.15')))
 return out

def cross_checks(rows):
 # Conditional comparison only: whole used market request growth in p4 prose is +4.5%.
 # No claim that all duration bins have exactly that denominator.
 out=[]
 for i in range(1,6):
  vv={r['column_no']:D(r['value']) for r in rows if r['page']==26 and r['row_no']==i};a,b,c=vv[1],vv[2],vv[3]
  lo=((a-D('.05'))/(b+D('.05'))*D('1.0445')-1)*100;hi=((a+D('.05'))/(b-D('.05'))*D('1.0455')-1)*100
  out.append(dict(page=26,row=i,assumption='same total request denominator as page 4; printed 4.5% rounded',printed=str(c),expected_interval=[str(lo),str(hi)],within_rounding=c+D('.05')>=lo and c-D('.05')<=hi))
 out.append(dict(page=14,prose_value='47%',printed_bin_sum='46.4%',note='prose approximation not substituted for two printed chart shares'))
 return out

def build(archive):
 req(digest(archive)==PIN and fitz.VersionBind=='1.26.7','source pin/version')
 with zipfile.ZipFile(archive) as z:
  req(z.testzip() is None and set(z.namelist())=={MEMBER,'cover.png','acquisition_manifest.json'} and len(z.namelist())==3,'archive census');a=json.loads(z.read('acquisition_manifest.json'));b=z.read(MEMBER);req(len(b)==1996828 and sha(b)==DOC and a['sha256']==DOC and a['bytes']==len(b) and a['member_path']==MEMBER and a['final_url']==URL and a['source_article']==ARTICLE and a['retrieved_at']==RETRIEVED and a['pages']==41 and a['article_publication_date']=='2026-02-19','source manifest');req(sha(z.read('cover.png'))==a['cover_png_sha256']=='e1d5ca2de03e3943322854fad7a9dc9fbe11405ec96443c9d4a1e751ed5eb991','cover pin')
 charts={};inventory=[]
 with fitz.open(stream=b,filetype='pdf') as doc:
  req(len(doc)==41 and not doc[0].get_text().strip() and 'Osservatorio Credit & Mobility' in doc[1].get_text() and 'Febbraio 2026' in doc[1].get_text(),'visual cover/title and page census');req(sha(doc[0].get_pixmap(matrix=fitz.Matrix(1,1),alpha=False).tobytes('png'))==a['cover_png_sha256'],'cover rendering')
  for i,pg in enumerate(doc,1):
   images=[x for x in pg.get_image_info(xrefs=True) if x['xref']!=17];status='selected_chart' if i in PAGES else 'pending_chart' if i in PENDING else 'summary_prose_pending' if i in (3,4) else 'context';inventory.append(dict(page=i,status=status,native_text_chars=len(pg.get_text()),image_count=len(images),pending_reason=PENDING.get(i)))
   if i in PAGES:
    req(len(images)==1,'single chart image');im=images[0];req(im['xref']>0,'xref');charts[i]=dict(xref=im['xref'],decoded_md5=im['digest'].hex(),width=im['width'],height=im['height'],bbox=[round(v,3) for v in im['bbox']])
 rows=records(charts);cc=checks(rows);qa=dict(scope='manual printed-label transcription; source-image identity, not independent pixel interpretation',positions=len(rows),documents=1,charts=charts,page_inventory=inventory,checks=cc,conditional_cross_checks=cross_checks(rows),failed_checks=[x for x in cc if not x['passed']],grouped_checksums=len({(r['table_key'],r['metric']) for r in rows}),metric_counts=dict(collections.Counter(r['metric'] for r in rows)),omitted_grid_positions=[dict(page=32,label='B-BERLINE',series='var.%',reason='overlapping category text; not sufficiently legible')],source_archive_sha256=PIN,source_pdf_sha256=DOC,new_snapshots=1)
 return rows,metadata(),qa

def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();rows,meta,qa=build(a.archive);a.out.mkdir(parents=True,exist_ok=False);save(a.out/'unrae_r13_cells.csv',FIELDS,rows);save(a.out/'unrae_r13_snapshots.csv',META,meta);jwrite(a.out/'unrae_r13_qa.json',qa);print('UNRAE_R13_NORMALIZATION_PASS',len(rows),len(meta),len(qa['checks']),len(qa['failed_checks']),qa['grouped_checksums']);print({f.name:digest(f) for f in sorted(a.out.iterdir())})
if __name__=='__main__':main()
