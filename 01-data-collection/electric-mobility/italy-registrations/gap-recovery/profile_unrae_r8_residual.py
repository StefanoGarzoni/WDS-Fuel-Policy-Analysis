#!/usr/bin/env python3
"""Frozen R8 residual document/page inventory. Dispositions are human review labels, not extracted facts."""
import argparse, json, zipfile, collections
from pathlib import Path
import fitz
from normalize_unrae_r8 import PIN, digest, req, sha, jwrite
# All 12 unused PDF identities after R7; R8 reuses nine existing snapshot IDs.
DOCS={
 '025111bc':'Book 2017; native/raster mixed; market structure and older CO2 candidate',
 '06fe8d53':'Book 2013 variant 1; textless quantitative panels, native tables still open',
 '1c68bb73':'Book 2013 variant 2; retain distinct PDF identity; same topics',
 '60375892':'Book 2014; native/raster mixed; older market structure candidate',
 '806f142d':'Book 2015; native/raster mixed; older market structure and CO2 candidate',
 'a839b295':'Book 2016; native/raster mixed; older market structure and CO2 candidate',
 'b3600004':'Book 2018; native/raster mixed; older market structure and CO2 candidate',
 '91cead0d':'Dec 2020 press; monthly and annual CO2 and incentive commentary candidate',
 'a3c53c4e':'Dec 2018 press; fuel, geography, CO2 and fiscal commentary candidate',
 'd4a72683':'Nov 2020 press; channel, CO2, incentives and used market candidate',
 'eac6f7b8':'Dec 2024 press plus infographic; pages 4–7 structured numeric candidates; distinguish UNRAE/ACEA and estimates',
 '8a19f7d5':'Experian/UNRAE finance; distinct financing and demographic metrics; not registrations or causal effects'
}
# Exact 14 panel topics in both image-only variants. These classifications are visual reviewer judgements;
# rerun verifies page/identity, not human reading of the printed numbers.
PAGES={1:('cover','context'),17:('buyer sex shares','observed_quantitative'),21:('regional rankings','observed_quantitative'),22:('provincial rankings','observed_quantitative'),23:('private buyers by sex and geographic area','observed_quantitative'),28:('body type counts','observed_quantitative'),35:('used market by counterparty','observed_quantitative'),38:('exports by vehicle age','observed_quantitative'),40:('turnover by sales channel','observed_quantitative'),41:('consumer credit flows','observed_quantitative'),44:('2014 scenario','context'),45:('2014 forecast','forecast_not_observation'),53:('UNRAE business dimensions','organization_context'),54:('authors and methodology','context')}
def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();req(fitz.VersionBind=='1.26.7' and digest(a.archive)==PIN,'source pin/version');docs=[];pages=[]
 with zipfile.ZipFile(a.archive) as z:
  inventory=json.loads(z.read('document_inventory.json'));req(len(inventory)==221,'document census')
  for pref,description in sorted(DOCS.items()):
   matches=[d for d in inventory if d['sha256'].startswith(pref)];req(len(matches)==1,'prefix');m=matches[0];h=m['sha256'];b=z.read('supplementary_pdfs/'+h+'.pdf');req(sha(b)==h and len(b)==m['bytes'],'original pin')
   with fitz.open(stream=b,filetype='pdf') as pdf:
    no_text=[p.number+1 for p in pdf if not p.get_text().strip()];req(len(pdf)==m['pages'],'page count');docs.append({'sha256':h,'pages':len(pdf),'native_textless_pages':no_text,'source_url':m['url'],'published_date':m['published_date'],'disposition':description,'normalized_in_r8':False})
    if pref in ('06fe8d53','1c68bb73'):
     req(no_text==sorted(PAGES),'textless page inventory')
     for n in no_text:
      topic,kind=PAGES[n];pages.append({'sha256':h,'page':n,'topic':topic,'kind':kind,'native_text_chars':0,'review_status':'visual_topic_screen_only; not numeric extraction'})
 req(len(docs)==12 and sum(d['pages'] for d in docs)==453 and len(pages)==28,'residual census');jwrite(a.out,{'scope':'12 unused identities after R7; R8 uses only existing contributors; 28 panels re-screened visually by reviewer, numeric extraction open','archive_sha256':PIN,'documents':docs,'textless_pages':pages,'textless_topic_counts':dict(collections.Counter(p['kind'] for p in pages)),'unused_pages':453,'no_monthly_powertrain_gap_closure':True});print('R8_RESIDUAL_PROFILE_PASS',len(docs),len(pages))
if __name__=='__main__':main()
