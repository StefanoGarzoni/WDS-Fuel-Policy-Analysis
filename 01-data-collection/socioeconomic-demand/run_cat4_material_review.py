#!/usr/bin/env python3
"""Cat4 M1.2: focused material review of frozen local sources, no SQL or new acquisition."""
import argparse, collections, datetime as dt, gzip, hashlib, io, json, re, shutil, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

PREVIOUS=('WDS_CAT4_REMAINING_BOUNDED_20261207-161102-065976_EVIDENCE.zip','4410bd4777e9e525baf2d7139a9cbae93bcb1c3a68c856e6dfcc35a444e473cd')
S05=('WDS_CAT4_S05_20261206-104802_EVIDENCE.zip','87396f19c25b0e3ede50aaa06e0fb483adc7b96c4656e7e1ef95be1862ca8cda')
GIB=1024**3
ROAD=re.compile(r'autostrad\w*|veicoli[- ]?km|veicoli\s+(?:leggeri|pesanti)|traffico\s+(?:stradale|veicolare)|transiti\s+(?:stradali|autostradali)|rete\s+stradale|percorrenz\w*|TGM|IMR',re.I)
MEASURE=re.compile(r'\b(?:traffico|transiti|veicoli|percorrenze|mobilit[aà]|chilometri|confronto|variazioni|TGM|IMR)\b',re.I)
NUM=re.compile(r'\d+(?:[.,]\d+)*\s*%?')
NOTICE=re.compile(r'uso\s+(?:esclusivamente\s+)?interno|tutti\s+i\s+diritti\s+riservati|riproduzione\s+(?:\w+\s+){0,4}vietata|vietat[ao]\s+(?:la\s+)?riproduzione|all\s+rights\s+reserved|do\s+not\s+distribute|confidential',re.I)
MACRO={'t3','t4','t5','t6','t27','t28','t36','t42','t49'}

def req(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,x):
    p.write_bytes((json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
def load_previous(path):
    req(digest(path)==PREVIOUS[1],'previous evidence pin')
    with zipfile.ZipFile(path) as z:
        a=json.loads(z.read('gate_report.json'));names=z.namelist()
        req(z.testzip() is None and len(names)==len(set(names))==36,'previous ZIP integrity')
        req(a['status']=='CAT4_REMAINING_BOUNDED_OWNER_PASS_REVIEW_PENDING' and len(a['gates'])==8 and set(a['gates'].values())=={'PASS'},'previous gate')
        req(set(names)=={'gate_report.json'}|{x['path'] for x in a['outputs']},'manifest inventory')
        for x in a['outputs']:
            b=z.read(x['path']);req(len(b)==x['bytes'] and sha(b)==x['sha256'],'evidence member '+x['path'])
        return json.loads(z.read('residual_inventory_qa.json')),json.loads(z.read('historical_sheet_inventory.json'))

def classify_original(x):
    d=x['disposition'];a=x['receipts'][0];family=a.get('family') or '';kind=a['kind']
    if d.startswith('RIGHTS_HOLD_'):
        return d,'Original and any derived held scope excluded; retain local bytes, no review export.'
    if d=='SELECTED_REMOTE_RAW':
        return 'SELECTED_PUBLISHED','Existing selected source publication; no inference that every source position is selected.'
    if d=='EARLIER_S03_RAW_REMOTE_SCOPE_REVIEW':
        return 'EARLIER_REMOTE_SUPPORT','Exact earlier S03 archive receipt verified; catalogue or methodology support, not a new numeric fact.'
    req(d=='UNSELECTED_MATERIAL_REVIEW_REQUIRED','unknown original disposition')
    if kind=='pdf' and family.startswith('mit_'):
        return 'ROAD_REPORT_MATERIAL_REVIEW','Review actual road-flow and vehicle-km coverage, especially 2020–2025; no assumed equivalence.'
    if kind=='zip' and family.startswith('cnit_'):
        return 'ANNEX_MEMBER_REVIEW','Check nested road-freight/frontier data; other modes, stock and infrastructure context separate; no blanket reuse authorization.'
    return 'SUPPORT_CONTEXT_RETAIN','Index, methodology or collection context by receipt metadata; preserve locally; not a new measurement export. Verify scope-relevant methodology as needed.'

def classify_sheet(x):
    f=x['family'];s=x['sheet'].strip();n=x['selected_positions']
    if s.lower()=='indice':return 'INDEX_SUPPORT','Navigation and table inventory; retain raw.'
    if f=='labour_input_1970_2010':
        req(n>0,'unselected labour measure sheet')
        return 'SELECTED_LABOUR_SCOPE','Selected native hours/positions/employed/units; pre-1980 hours outside published scope; headers and notes not observations.'
    if f=='accounts_1970_2010':
        if s in MACRO:
            return 'HISTORICAL_MACRO_MATERIAL_REVIEW','Review income, wages, consumption or investment labels and units for genuine complementary measures.'
        if n:
            return 'SELECTED_MACRO_SCOPE','Selected GDP, labour, expenditure or activity cells; remaining sectors/valuation context not automatically facts in target scope.'
        return 'ALTERNATIVE_MACRO_DEFER','Other accounts/valuation/tax/contribution tables outside selected analytical controls; retain originals, reconsider if global gap audit identifies material need.'
    if f in ('istat_2009','istat_2010'):
        if n:return 'SELECTED_TOURISM_SCOPE','Selected national/regional/provincial monthly arrivals/nights and occupancy, annual reference where defined; headers not facts.'
        return 'DETAILED_PRESTUDY_TOURISM_DEFER','Additional locality, residence, accommodation and annual breakdowns for 2009–2010; outside core 2019–2025, no automatic duplicate or completeness claim.'
    req(f=='istat_history_2026','unknown historical family')
    return 'EDITORIAL_TOURISM_REVIEW','Review small historical editorial tables and labels for genuinely complementary series; selected figure 1 retained.'

def ledger(res,sheets):
    rows=[];hist=[]
    for x in res['rows']:
        code,why=classify_original(x);rows.append({**x,'review_disposition':code,'rationale':why})
    for x in sheets['rows']:
        code,why=classify_sheet(x);hist.append({**x,'review_disposition':code,'rationale':why})
    c=collections.Counter(x['review_disposition'] for x in rows)
    req(c=={'SELECTED_PUBLISHED':81,'RIGHTS_HOLD_ANAS':9,'RIGHTS_HOLD_CNIT':2,'EARLIER_REMOTE_SUPPORT':8,'ROAD_REPORT_MATERIAL_REVIEW':16,'ANNEX_MEMBER_REVIEW':4,'SUPPORT_CONTEXT_RETAIN':17},'original material census')
    req(len(hist)==526 and sum(x['selected_positions'] for x in hist)==79758 and sum(x['physical_nonempty'] for x in hist)==368779,'historical ledger census')
    return {'originals':rows,'sheets':hist,'original_counts':dict(c),'sheet_counts':dict(collections.Counter(x['review_disposition'] for x in hist)),'failed_receipts':res['failed_receipts'],'scope':'Material triage, not final certification; no silent exclusion of unresolved high-value additions.'}

def page_candidate(text):
    lines=[' '.join(l.split()) for l in text.splitlines() if l.strip()]
    anchors=[(i,l) for i,l in enumerate(lines) if ROAD.search(l)]
    nums=len(NUM.findall(text))
    keep=bool(anchors and (nums>=5 or MEASURE.search(text)))
    return keep,nums,[l[:180] for i,l in anchors[:12]]

def road_review(orig,rows,out):
    import fitz
    targets=[x for x in rows if x['review_disposition']=='ROAD_REPORT_MATERIAL_REVIEW' or
        (x['review_disposition']=='SELECTED_PUBLISHED' and x['receipts'][0]['kind']=='pdf' and (x['receipts'][0].get('family') or '').startswith('mit_'))]
    req(len(targets)==21,'road report review target census')
    results=[]
    for x in targets:
        h=x['sha256'];b,_=orig.raw(h,'material_review');req(sha(b)==h,'PDF raw pin')
        with fitz.open(stream=b,filetype='pdf') as pdf:
            flags=[];pages=[];texts={};notice=[]
            for no,page in enumerate(pdf,1):
                t=page.get_text('text',sort=True);keep,nums,anchors=page_candidate(t)
                matches=NOTICE.findall(t)
                if matches:notice.append(no)
                if not t.strip():flags.append(no)
                if keep:pages.append({'page':no,'numeric_tokens':nums,'anchors':anchors});texts[no]=t
            q={'sha256':h,'receipts':x['receipts'],'pages':len(pdf),'textless_pages':flags,
               'candidate_pages':[{k:v for k,v in a.items() if k!='anchors'} for a in pages],
               'notice_pages':notice,'status':'RIGHTS_REVIEW_REQUIRED' if notice else 'CANDIDATE_PAGE_REVIEW'}
            if not notice:
                member=out/('road_'+h+'.json.gz')
                with member.open('xb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as z:
                    payload=[]
                    for a in pages:
                        no=a['page'];page=pdf[no-1]
                        payload.append({**a,'text':texts[no],'words':page.get_text('words',sort=True),'size_points':[page.rect.width,page.rect.height]})
                    z.write(json.dumps(payload,ensure_ascii=False,separators=(',',':')).encode())
                q['review_member']=member.name;q['review_sha256']=digest(member)
            results.append(q);write(out/'road_report_index.json',{'status':'PARTIAL','rows':results})
            print('ROAD_REPORT_REVIEW',h[:12],len(pdf),len(pages),q['status'],flush=True)
    write(out/'road_report_index.json',{'status':'ROAD_REPORT_MATERIAL_REVIEW_CAPTURED','rows':results,'scope':'Candidate text and coordinates, no new facts or publication approval; textless pages explicitly retained.'})

def annex_review(orig,rows,out):
    targets=[x for x in rows if x['review_disposition']=='ANNEX_MEMBER_REVIEW'];req(len(targets)==4,'annex census')
    results=[]
    for x in targets:
        h=x['sha256'];b,_=orig.raw(h,'material_review')
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            infos=[i for i in z.infolist() if not i.is_dir()]
            req(len({i.filename for i in infos})==len(infos),'annex duplicate member')
            expected={v['name']:v['bytes'] for v in x['review']['archive_members']}
            req({i.filename:i.file_size for i in infos}==expected,'annex inventory changed')
            for i in infos:
                name=i.filename;lo=name.lower();data=z.read(i);q={'parent_sha256':h,'member':name,'sha256':sha(data),'bytes':len(data)}
                target=('aiscat/' in lo or 'trasporto merci su strada' in lo)
                if target and lo.endswith(('.xls','.xlsx')):
                    import profile_historical_istat as profiler
                    headings=[];total=0;notices=0
                    def emit(c):
                        nonlocal total,notices
                        total+=1
                        if isinstance(c['value'],str) and NOTICE.search(c['value']):notices+=1
                        if c['row']<=8 and c['col']<=16:headings.append(c)
                    profile=(profiler.xls if lo.endswith('.xls') else profiler.xlsx)(data,emit)
                    q.update(status='ROAD_MEMBER_REVIEW',physical_nonempty=total,notice_count=notices,rights_hold=bool(notices))
                    if not notices:q.update(profile=profile,header_cells=headings)
                elif target and lo.endswith('.docx'):
                    with zipfile.ZipFile(io.BytesIO(data)) as d:
                        root=ET.fromstring(d.read('word/document.xml'))
                    ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
                    para=[''.join(t.text or '' for t in a.findall('.//w:t',ns)) for a in root.findall('.//w:p',ns)]
                    text='\n'.join(para);q.update(status='ROAD_MEMBER_REVIEW',paragraphs=len(para),text_chars=len(text),notice=bool(NOTICE.search(text)))
                    if not q['notice']:q['review_text']=text[:20000]
                else:
                    q['status']='ANCILLARY_OR_CROSS_CATEGORY_REVIEW'
                    q['rationale']='Member inventory retained; not automatically a road-flow fact. Review member subject from exact path; no third-party reuse inferred.'
                results.append(q)
        print('ANNEX_REVIEW',h[:12],len(infos),flush=True)
    req(len(results)==63 and sum(x['status']=='ROAD_MEMBER_REVIEW' for x in results)==3,'annex member census')
    write(out/'annex_member_index.json',{'status':'ANNEX_MEMBER_INVENTORY_CAPTURED','rows':results,'scope':'AISCAT and ISTAT road-freight headers/text for local review only; third-party rights not granted; no raw member publication.'})

def historical_review(downloads,ledger,out):
    p=downloads/S05[0];req(digest(p)==S05[1],'historical evidence pin')
    with zipfile.ZipFile(p) as z:
        profile=json.loads(z.read('historical/historical_profile.json'));data=z.read('historical/historical_cells.jsonl.gz')
    req(sha(data)==profile['cells_sha256'],'historical physical cells pin')
    keys={(x['parent_sha256'],x['workbook_sha256'],x['member'],x['sheet']):x for x in ledger['sheets']}
    selected={k for k,x in keys.items() if x['family'] in ('accounts_1970_2010','istat_history_2026')}
    review=collections.defaultdict(list);counts=collections.Counter()
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as z:
        for l in z:
            c=json.loads(l);k=(c['parent_sha256'],c['workbook_sha256'],c['member'],c['sheet'])
            req(k in keys,'unknown historical sheet');counts[k]+=1
            if k in selected and (keys[k]['family']=='istat_history_2026' or c['row']<=6 or c['col']==1):
                review[k].append(c)
    req(sum(counts.values())==368779 and all(counts[k]==x['physical_nonempty'] for k,x in keys.items()),'historical exact census')
    rows=[{'sheet':keys[k],'review_cells':review[k]} for k in sorted(selected)]
    req(len(rows)==64,'macro/editorial sheet review census')
    write(out/'historical_material_review.json',{'status':'HISTORICAL_MATERIAL_REVIEW_CAPTURED','rows':rows,'scope':'All macro sheet axes/row labels and all small editorial workbook cells, original physical locators. No new normalized facts.'})
    print('HISTORICAL_MATERIAL_REVIEW',len(rows),sum(len(x['review_cells']) for x in rows),flush=True)

def selftest():
    req(page_candidate('Traffico autostradale\nVeicoli leggeri 1.234 2.345 3.456 4 5')[0],'road positive fixture')
    req(not page_candidate('Trasporto ferroviario\n1 2 3 4 5')[0],'road negative fixture')
    req(bool(NOTICE.search('Tutti i diritti riservati')),'rights fixture')
    print('MATERIAL_REVIEW_SELF_TEST_PASS',flush=True)

def main(a):
    selftest();res,sheets=load_previous(a.downloads/PREVIOUS[0]);l=ledger(res,sheets)
    if a.ledger_only:
        write(a.ledger_only,l);print('MATERIAL_LEDGER_PASS',l['original_counts'],l['sheet_counts']);return 0
    import run_cat4_doc_oil_gate as g
    import prepare_cat4_handoff as handoff
    req(shutil.disk_usage(a.downloads).free>=4*GIB,'4 GiB free required')
    out=a.downloads/('WDS_CAT4_MATERIAL_REVIEW_'+dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f'));out.mkdir()
    gates={};errors={};orig=None
    def gate(key,fn):
        try:fn();gates[key]='PASS'
        except Exception as ex:gates[key]='FAIL';errors[key]=str(ex);print('MATERIAL_GATE_ERROR',key,str(ex),flush=True)
    write(out/'material_ledger.json',l);gates['ledger']='PASS'
    gate('archive_previous',lambda:write(out/'previous_evidence_publication.json',handoff.publish_evidence(a.repo,a.downloads,a.publish_head,files={PREVIOUS[0]:PREVIOUS[1]})))
    gate('historical_review',lambda:historical_review(a.downloads,l,out))
    try:
        orig=g.Originals(a.downloads);gates['original_pins']='PASS'
        gate('road_review',lambda:road_review(orig,l['originals'],out))
        gate('annex_review',lambda:annex_review(orig,l['originals'],out))
    except Exception as ex:gates['original_pins']='FAIL';errors['original_pins']=str(ex)
    finally:
        if orig is not None:orig.close()
    status='CAT4_MATERIAL_REVIEW_OWNER_PASS_REVIEW_PENDING' if len(gates)==6 and set(gates.values())=={'PASS'} else 'CAT4_MATERIAL_REVIEW_PARTIAL'
    write(out/'gate_report.json',{'status':status,'gates':gates,'errors':errors,'runner_sha256':digest(Path(__file__)),
        'outputs':[{'path':p.name,'bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted(out.iterdir()) if p.is_file()],
        'scope':'Local review only. No acquisition, SQL, raw-data publication, or fixed-PC task.'})
    zp=out.with_name(out.name+'_EVIDENCE.zip')
    with zipfile.ZipFile(zp,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out.iterdir()):
            if p.is_file():z.write(p,p.name)
    with zipfile.ZipFile(zp) as z:req(z.testzip() is None,'ZIP CRC')
    print(status,'\nEVIDENCE:',zp,'\nSHA256:',digest(zp),flush=True)
    return 0 if status.endswith('REVIEW_PENDING') else 2

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true');p.add_argument('--ledger-only',type=Path)
    p.add_argument('--downloads',type=Path);p.add_argument('--repo',type=Path);p.add_argument('--publish-head')
    a=p.parse_args()
    if a.self_test:selftest()
    else:
        req(a.downloads is not None and (a.ledger_only is not None or (a.repo is not None and a.publish_head)),'required arguments')
        raise SystemExit(main(a))
