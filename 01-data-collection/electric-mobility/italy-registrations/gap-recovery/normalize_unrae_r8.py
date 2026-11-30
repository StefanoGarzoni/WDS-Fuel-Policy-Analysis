#!/usr/bin/env python3
"""Selected international UNRAE charts/tables: exact native printed values only."""
import argparse, collections, csv, hashlib, json, re, zipfile
from decimal import Decimal as D
from pathlib import Path
import fitz
PIN='2bd443b0180fc80096513ed924c90604b1523b4fdf68ce94b1b37b03fa568f3b'
SID='ELECTRIC_MOBILITY__ITALY_REGISTRATIONS'
FIELDS='source_id source_snapshot_sha256 cell_id page table_key row_no column_no area_kind geo area_label label_basis source_heading source_provider report_year observation_year comparison_year metric original_token value bbox quality_flag'.split()
COUNTRY={'France':'FR','Germany':'DE','U.K.':'GB','Spain':'ES','Italy':'IT','Germania':'DE','UK':'GB','Francia':'FR','Spagna':'ES','Italia':'IT','Gran Bretagna':'GB','5 MMs ex IT':None}
EV=[('c2287c2a',14,2021,419.2,604.6),('90416d21',14,2022,390.5,588.4),('ee4241fe',14,2023,390.5,588.4),('ecd32674',14,2024,416.9,654.5),('fecbc861',16,2025,411.8,652.1)]
CORP=[('227b92e9',20,2019,409.0),('f9fb3191',20,2019,434.8),('dd513b63',24,2020,434.8),('c2287c2a',28,2021,386.3),('90416d21',28,2022,361.3),('ee4241fe',28,2023,360.5),('ecd32674',28,2024,391.8),('fecbc861',30,2025,391.8)]
# Flag positions visually checked in all three original renderings; coordinate anchors for literal level and change.
CO2=[('227b92e9',36,2019,2018,[(200,299.9,206.1,315), (276.2,336.1,279.2,348.9),(214.2,367.9,222.6,382.5),(296.7,407,305.1,425.1),(128.5,419,135.2,435.1)]),('f9fb3191',36,2019,2018,[(184.8,318.7,191.5,334.9),(265.8,357.3,269.2,370.9),(199.9,391.1,209,406.6),(287.6,432.6,296.7,451.9),(108.8,445.3,116.2,462.5)]),('dd513b63',39,2020,2019,[(184.8,318.7,191.5,334.9),(265.8,357.3,269.2,370.9),(199.9,391.1,206.9,406.6),(287.6,432.6,296.7,451.9),(108.8,445.3,116.2,462.5)])]
PCT=re.compile(r'[+-]?\d+(?:,\d+)?%');DEC=re.compile(r'\d+,\d+');INT=re.compile(r'\d{1,3}(?:\.\d{3})+')
def req(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def cx(w):return (w[0]+w[2])/2
def cy(w):return (w[1]+w[3])/2
def one(v,msg):
 req(len(v)==1,(msg,v));return v[0]
def decimal(w):return D(w[4].rstrip('%').replace('.','').replace(',','.'))
def jwrite(p,x):p.write_bytes((json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();req(fitz.VersionBind=='1.26.7','PyMuPDF version');req(digest(a.archive)==PIN,'R3 archive SHA');a.out.mkdir(parents=True,exist_ok=False)
 facts=[];tables=[];checks=[];seen=set();docs_used=set();source_tokens=0
 with zipfile.ZipFile(a.archive) as z:
  manifest=json.loads(z.read('review_manifest.json'));req(len(manifest)==31 and z.testzip() is None and set(z.namelist())=={x['path'] for x in manifest}|{'review_manifest.json'},'archive inventory')
  for x in manifest:
   b=z.read(x['path']);req(len(b)==x['bytes'] and sha(b)==x['sha256'],'archive member '+x['path'])
  docs={d['sha256']:d for d in json.loads(z.read('document_inventory.json'))};req(len(docs)==221,'source document census')
  def get(pref,page):
   h=one([h for h in docs if h.startswith(pref)],pref);b=z.read('supplementary_pdfs/'+h+'.pdf');req(sha(b)==h and len(b)==docs[h]['bytes'],'original identity');doc=fitz.open(stream=b,filetype='pdf');pg=doc[page-1];docs_used.add(h);return h,doc,pg,pg.get_text('words')
  def add(h,pg,table,row,col,area,geo,basis,heading,provider,edition,year,metric,w,flag='',prior=None):
   nonlocal source_tokens
   req(tuple(w[:5]) in {tuple(q[:5]) for q in pg.get_text('words',sort=True)},'native token readback');source_tokens+=1
   val=decimal(w);req((0<=val<=100) if metric.endswith('share_pct') else (metric.endswith('yoy_pct') or val>=0),'numeric range');req(not metric.endswith('_count') or val==val.to_integral_value(),'count integral')
   key=(h,pg.number+1,table,row,col);req(key not in seen,'duplicate physical cell');seen.add(key)
   cell=sha(json.dumps(list(key),separators=(',',':')).encode());bbox=json.dumps([round(q,3) for q in w[:4]],separators=(',',':'))
   facts.append(dict(zip(FIELDS,(SID,h,cell,pg.number+1,table,row,col,'country' if geo else 'four_major_markets_ex_it',geo,area,basis,heading,provider,edition,year,prior,metric,w[4],str(val),bbox,flag))));return val
  def named(ws,labels,y):return [one([w for w in ws if w[4]==s and abs(cy(w)-y)<1.5],s) for s in labels]
  def at(ws,x,y,rx):return one([w for w in ws if rx.fullmatch(w[4]) and abs(cx(w)-x)<1 and abs(cy(w)-y)<1],(x,y))
  for pref,page,year,y,aggx in EV:
   h,doc,pg,ws=get(pref,page);labels=sorted(named(ws,['France','Germany','U.K.','Spain','Italy'],y),key=cx);agg=sorted([w for w in ws if abs(cy(w)-y)<1.5 and abs(cx(w)-aggx)<45 and w[4] in ('5','MMs','ex','IT')],key=cx);req([w[4] for w in agg]==['5','MMs','ex','IT'],'aggregate label')
   legend=[w[4] for w in sorted([w for w in ws if w[4] in ('BEV','PHEV','HEV') and cy(w)<y-180],key=cx)];req(legend==['BEV','PHEV','HEV'],'legend order')
   for i,(label,x) in enumerate([(w[4],cx(w)) for w in labels]+[('5 MMs ex IT',aggx)],1):
    pp=sorted([w for w in ws if abs(cx(w)-x)<4 and y-240<cy(w)<y-4 and PCT.fullmatch(w[4])],key=cy,reverse=True);req(len(pp)==3,(pref,label,'chart values',pp));vals=[]
    for j,(metric,w) in enumerate(zip(['new_car_bev_share_pct','new_car_phev_share_pct','new_car_hev_share_pct'],pp),1):vals.append(add(h,pg,'five_market_electrified_share',i,j,label,COUNTRY[label],'native_label','Auto elettrificate 5 Major Markets (quote %)', 'ACEA' if year==2025 else None,year,year,metric,w,'printed_chart_label'))
    req(sum(vals)<=100,'electrified total range');checks.append({'pdf':h,'page':page,'area':label,'kind':'electrified_share_sum_range','value':str(sum(vals)),'pass':True})
   tables.append({'pdf':h,'page':page,'table':'five_market_electrified_share','positions':18});doc.close()
  h,doc,pg,ws=get('cf624f91',11)
  for i,(label,y) in enumerate(zip(['Germania','Francia','Gran Bretagna','Spagna','Italia'],[249.8,281.1,312.4,343.6,374.9]),1):
   names=' '.join(w[4] for w in sorted([w for w in ws if abs(cy(w)-y)<1.5 and cx(w)<200],key=cx));req(names==label,'2012 country label');vv=sorted([w for w in ws if abs(cy(w)-y)<1.5 and cx(w)>200 and (INT.fullmatch(w[4]) or PCT.fullmatch(w[4]))],key=cx);req(len(vv)==3 and INT.fullmatch(vv[0][4]),'2012 row')
   values=[add(h,pg,'five_market_company_2012',i,j,label,COUNTRY[label],'native_label','Le auto aziendali nei 5 Grandi Mercati','Centro Studi UNRAE',2012,2012,m,w,'printed_table') for j,(m,w) in enumerate(zip(['market_total_count','private_share_pct','company_share_pct'],vv),1)];req(values[1]+values[2]==100,'2012 private/company sum');checks.append({'pdf':h,'page':11,'area':label,'kind':'private_company_sum','delta':str(values[1]+values[2]-100),'pass':True})
  tables.append({'pdf':h,'page':11,'table':'five_market_company_2012','positions':15});doc.close()
  for pref,page,year,y in CORP:
   h,doc,pg,ws=get(pref,page);labels=named(ws,['Germania','UK','Francia','Spagna','Italia'],y);step=cx(labels[1])-cx(labels[0]);req(step>50,'country ordering')
   for i,w in enumerate(labels,1):
    label=w[4];x=cx(w);vv=sorted([q for q in ws if abs(cx(q)-x)<step*.36 and y-290<cy(q)<y-8 and DEC.fullmatch(q[4])],key=cy);req(len(vv)==3,(pref,label,'company chart census',vv));req(any(q[4]=='mln' and abs(cy(q)-cy(vv[0]))<1 and 0<cx(q)-cx(vv[0])<50 for q in ws),'million unit')
    flags='printed_chart_label;rounded_million' + (';same_printed_total_as_prior_edition' if ((year==2025 and label in ('Germania','UK','Francia')) or (year==2020 and label=='Francia')) else '')
    total=add(h,pg,'five_market_company',i,1,label,COUNTRY[label],'native_label','Auto a società in Europa (quote %)','varie',year,year,'market_total_million',vv[0],flags)
    company=add(h,pg,'five_market_company',i,2,label,COUNTRY[label],'native_label','Auto a società in Europa (quote %)','varie',year,year,'company_share_pct',vv[1],'printed_chart_label');private=add(h,pg,'five_market_company',i,3,label,COUNTRY[label],'native_label','Auto a società in Europa (quote %)','varie',year,year,'private_share_pct',vv[2],'printed_chart_label');delta=company+private-100;req(abs(delta)<=D('.1'),'private/company rounding');checks.append({'pdf':h,'page':page,'area':label,'kind':'private_company_sum','delta':str(delta),'pass':True})
   tables.append({'pdf':h,'page':page,'table':'five_market_company','positions':15});doc.close()
  for pref,page,edition,year,anchors in CO2:
   h,doc,pg,ws=get(pref,page)
   for i,(label,(x,y,px,py)) in enumerate(zip(['U.K.','Germany','France','Italy','Spain'],anchors),1):
    lev=at(ws,x,y,DEC);pct=at(ws,px,py,PCT);provider='UNRAE' if label=='Italy' else 'Jato Dynamics'
    add(h,pg,'five_market_co2_map',i,1,label,COUNTRY[label],'flag_visual','Europa: emissioni medie ponderate di CO2 (g/km)',provider,edition,year,'new_car_co2_unspecified_g_km',lev,'printed_map_label;protocol_unspecified');add(h,pg,'five_market_co2_map',i,2,label,COUNTRY[label],'flag_visual','Europa: emissioni medie ponderate di CO2 (g/km)',provider,edition,year,'new_car_co2_yoy_pct',pct,'printed_map_label;protocol_unspecified',year-1)
   tables.append({'pdf':h,'page':page,'table':'five_market_co2_map','positions':10});doc.close()
 facts.sort(key=lambda r:(r['source_snapshot_sha256'],r['page'],r['table_key'],r['row_no'],r['column_no']));req(len(facts)==len(seen)==len({r['cell_id'] for r in facts})==source_tokens==255,'frozen census');req(len(docs_used)==9 and len(tables)==17,'document/table census')
 # Compare only printed levels; repeated 2018 editions must agree, not independent samples.
 idx=collections.defaultdict(list)
 for r in facts:
  if r['metric']=='new_car_co2_unspecified_g_km':idx[r['geo'],r['observation_year']].append(D(r['value']))
 req(all(len(set(v))==1 for v in idx.values()),'map variant disagreement')
 for r in facts:
  if r['metric']=='new_car_co2_yoy_pct' and r['observation_year']==2019:
   g=r['geo'];prior=idx[g,2018][0];cur=idx[g,2019][0];reported=D(r['value']);calc=(cur/prior-1)*100
   lo=((cur-D('.05'))/(prior+D('.05'))-1)*100-D('.05');hi=((cur+D('.05'))/(prior-D('.05'))-1)*100+D('.05');ok=lo<=reported<=hi
   checks.append({'pdf':r['source_snapshot_sha256'],'page':r['page'],'area':r['area_label'],'kind':'co2_yoy_cross_edition','reported':str(reported),'calculated':str(calc.quantize(D('.000001'))),'within_printed_rounding':ok,'pass':ok})
   if not ok:r['quality_flag']+=';cross_edition_yoy_mismatch'
 qa={'scope':'selected international printed native values only; no graph-height inference or aggregate-as-country mapping','archive_sha256':PIN,'positions':len(facts),'documents':len(docs_used),'pages':len({(r['source_snapshot_sha256'],r['page']) for r in facts}),'tables':tables,'source_snapshots':sorted(docs_used),'native_token_matches':source_tokens,'metric_counts':dict(collections.Counter(r['metric'] for r in facts)),'area_kind_counts':dict(collections.Counter(r['area_kind'] for r in facts)),'checks':checks,'cross_edition_yoy_mismatches':sum(not c['pass'] for c in checks),'flagged_repeated_totals':sum('same_printed_total_as_prior_edition' in r['quality_flag'] for r in facts)}
 with (a.out/'unrae_r8_europe_cells.csv').open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=FIELDS,lineterminator='\n');w.writeheader();w.writerows(facts)
 jwrite(a.out/'unrae_r8_qa.json',qa);print('UNRAE_R8_NORMALIZATION_PASS',json.dumps({k:qa[k] for k in ('positions','documents','pages','metric_counts','area_kind_counts','cross_edition_yoy_mismatches','flagged_repeated_totals')}));print(json.dumps({x.name:digest(x) for x in sorted(a.out.iterdir())}))
if __name__=='__main__':main()
