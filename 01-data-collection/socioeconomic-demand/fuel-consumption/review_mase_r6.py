#!/usr/bin/env python3
"""R6: audit numeric revisions and extract selected BEN road-consumption observations."""
import argparse,collections,csv,hashlib,io,json,re,zipfile
from decimal import Decimal
from pathlib import Path
import fitz,pyxlsb
PINS={'primary':'ee0ff0e7a109b1c9b71f9de84146fcc0dd39478a90b85f227ca07b0ee571a996','originals':'592180ed57d29d61080f99513378ebb86c2eba46b6844152db8395520bfb5059'}
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def pinned(p,h):
    if digest(p)!=h:raise ValueError('archive hash mismatch')
    z=zipfile.ZipFile(p)
    if z.testzip() is not None:raise ValueError('archive CRC')
    return z
def records(z,name):
    with z.open(name) as f:yield from csv.DictReader(io.TextIOWrapper(f,encoding='utf-8'))
def write(path,rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def reconcile(z):
    c=collections.Counter(); masks=collections.defaultdict(int)
    for r in records(z,'fuel_demand_candidates.csv'):
        k=bytes.fromhex(r['observation_key']);s=r['cell_state'];masks[k]|={'numeric':1,'blank':2,'non_numeric':4}[s]
        if s=='numeric':c[k]+=1
    keys={k.hex() for k,v in c.items() if v>1};mixed={k.hex() for k,v in masks.items() if v.bit_count()>1};del c,masks
    assert len(keys)==995 and len(mixed)==24
    g=collections.defaultdict(list);ids=set();e=collections.defaultdict(list)
    for r in records(z,'fuel_demand_candidates.csv'):
        if r['observation_key'] in keys|mixed:g[r['observation_key']].append(r);ids.add(r['fact_value_id'])
    for r in records(z,'fuel_demand_evidence.csv'):
        if r['fact_value_id'] in ids:e[r['fact_value_id']].append(r)
    out=[];mixed_out=[]
    for key in sorted(keys):
        a,b=g[key];assert a['cell_state']==b['cell_state']=='numeric' and len(e[a['fact_value_id']])==len(e[b['fact_value_id']])==1
        revisions={e[r['fact_value_id']][0]['revision']:r for r in (a,b)}
        if set(revisions)=={'definitive','preliminary'}:
            winner,other=revisions['definitive'],revisions['preliminary'];assert winner['reference_start'][:4]=='2017';status='prefer_explicit_definitive_within_native_scope'
        else:
            assert a['family']==b['family']=='annual_consumption' and a['reference_start'][:4]=='2022' and set(revisions)=={'definitive'}
            roles={e[r['fact_value_id']][0]['evidence_role']:r for r in (a,b)};assert set(roles)=={'own_year','later_comparison'}
            winner,other=roles['own_year'],roles['later_comparison'];status='unresolved_same_definitive_status_no_winner'
        we,oe=e[winner['fact_value_id']][0],e[other['fact_value_id']][0]
        delta=Decimal(winner['value'])-Decimal(other['value']);assert delta!=0
        out.append(dict(observation_key=key,family=a['family'],reference_start=a['reference_start'],reference_end=a['reference_end'],geo_code=a['geo_code'],product_label=a['product_label'],channel=a['channel'],unit=a['source_unit'],candidate_a=winner['fact_value_id'],candidate_b=other['fact_value_id'],value_a=winner['value'],value_b=other['value'],delta=str(delta),snapshot_a=we['snapshot_sha256'],snapshot_b=oe['snapshot_sha256'],revision_a=we['revision'],revision_b=oe['revision'],role_a=we['evidence_role'],role_b=oe['evidence_role'],selected_fact_id=winner['fact_value_id'] if status.startswith('prefer') else '',status=status))
    for key in sorted(mixed):
        for r in sorted(g[key],key=lambda x:x['fact_value_id']):
            for v in e[r['fact_value_id']]:mixed_out.append(dict(observation_key=key,cell_state=r['cell_state'],value=r['value'],family=r['family'],**v))
    assert collections.Counter(r['status'] for r in out)=={'prefer_explicit_definitive_within_native_scope':982,'unresolved_same_definitive_status_no_winner':13}
    return out,mixed_out

def ben(z):
    m=json.loads(z.read('manifest.json'));objects=m['objects'];h=next(h for h,v in objects.items() if v['format']=='xlsb');b=z.read(objects[h]['path']);assert hashlib.sha256(b).hexdigest()==h
    native=collections.defaultdict(dict)
    for l in z.open('native_rows.jsonl'):
        if h.encode() not in l[:80]:continue
        hh,i,s,j,c=json.loads(l)
        if i>1 and j in (4,5,122):native[s][j]={v[0]:v[2] for v in c}
    out=[];pdf=[];dispositions=[]
    with pyxlsb.open_workbook(io.BytesIO(b)) as w:
        assert w.sheets==['Cover']+[str(y) for y in range(2020,1989,-1)]
        for i,s in enumerate(w.sheets[1:],2):
            with w.get_sheet(i) as sh:
                rows={row[0].r+1:{c.c+1:c.v for c in row if c.v is not None} for row in sh.rows() if row[0].r+1 in (4,5,122)}
            assert rows==native[s] and rows[5][4]=='ktoe' and int(rows[5][6])==int(s) and rows[122][8]=='FC_TRA_ROAD_E'
            for k in range(30,53):
                v=rows[122][k];assert isinstance(v,(int,float)) or v=='Z';state='numeric' if isinstance(v,(int,float)) else 'non_numeric'
                out.append(dict(snapshot_sha256=h,sheet_index=i,sheet_name=s,row_no=122,column_no=k,year=int(s),geo='IT',flow_code='FC_TRA_ROAD_E',product_code=rows[4][k],product_label=rows[5][k],unit='KTOE',original_token=str(v),cell_state=state,value=str(v) if state=='numeric' else '',quality_flag='zero_ambiguous_per_methodology' if v==0 else 'literal_Z' if v=='Z' else ''))
    assert len(out)==713
    for x in m['occurrences']:
        r=m['receipts'][x['url']];label=x['label']
        if r['format']!='pdf':continue
        b=z.read(r['path']);assert hashlib.sha256(b).hexdigest()==r['sha256']
        match=re.fullmatch(r'BEN_(19\d\d|20(?:0\d|1[0-7]))\.pdf',label)
        if not match:
            assert label in ('BEN_2020.pdf','Note BEN Eurostat - Edizione 2020.pdf');dispositions.append(dict(sha256=r['sha256'],label=label,status='chart_or_methodology_reference',selected_positions=0));continue
        with fitz.open(stream=b,filetype='pdf') as p:
            hits=[]
            for page in p:
                t=page.get_text()
                if 'Benzine' in t and 'Gasolio' in t and 'quantita' in t and 'Allegato 3' in t and page.search_for('Trasporti stradali'):hits.append(page.number)
            assert len(hits)==1,(label,hits);page=p[hits[0]];mat=page.rotation_matrix
            rr=[v*mat for v in page.search_for('Trasporti stradali')];assert len(rr)==1;y=(rr[0].y0+rr[0].y1)/2
            words=[(fitz.Rect(w[:4])*mat,w[4]) for w in page.get_text('words')];row=[(b,t) for b,t in words if abs((b.y0+b.y1)/2-y)<3]
            for product in ('G. P. L.','Benzine','Gasolio'):
                header=[v*mat for v in page.search_for(product) if (v*mat).y1<y and (v*mat).x0>200];assert len(header)==1,(label,product,header);head=header[0]
                unit=[t for b,t in words if t=='kt' and abs((b.x0+b.x1-head.x0-head.x1)/2)<12 and head.y1<b.y0<head.y1+50];assert len(unit)<=1,(label,product,unit)
                hits=[(b,t) for b,t in row if abs(b.x1-head.x1)<8 and re.fullmatch(r'(?:\d{1,3}(?:\.\d{3})*|#+)',t)];assert len(hits)==1,(label,product,hits);box,t=hits[0];numeric=not t.startswith('#')
                pdf.append(dict(snapshot_sha256=r['sha256'],page=page.number+1,year=int(match[1]),geo='IT',flow='Trasporti stradali',product_label=product,unit='THS_T' if unit else '',original_token=t,cell_state='numeric' if numeric else 'non_numeric',value=str(int(t.replace('.',''))) if numeric else '',bbox=' '.join(f'{v:.3f}' for v in box),bbox_basis='rotated_display_points',quality_flag=';'.join((['printed_overflow'] if not numeric else [])+([] if unit else ['missing_printed_unit']))))
        dispositions.append(dict(sha256=r['sha256'],label=label,status='selected_road_mass_subset',selected_positions=3))
    assert len(pdf)==60 and len(dispositions)==22 and {r['year'] for r in pdf}==set(range(1998,2018))
    return out,pdf,dispositions

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--primary',type=Path,required=True);ap.add_argument('--originals',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    with pinned(a.primary,PINS['primary']) as z:conf,mixed=reconcile(z)
    with pinned(a.originals,PINS['originals']) as z:excel,pdf,disp=ben(z)
    exports={'conflict_decisions.csv':conf,'mixed_state_evidence.csv':mixed,'ben_road_energy.csv':excel,'ben_road_mass.csv':pdf,'ben_pdf_dispositions.csv':disp}
    for name,r in exports.items():write(a.out/name,r)
    report={'pins':PINS,'conflicts':dict(collections.Counter(r['status'] for r in conf)),'conflicts_by_family':dict(collections.Counter(r['family'] for r in conf)),'mixed_state_keys':len({r['observation_key'] for r in mixed}),'mixed_state_evidence':len(mixed),'ben_energy_positions':len(excel),'ben_energy_states':dict(collections.Counter(r['cell_state'] for r in excel)),'ben_energy_zero_flags':sum(r['quality_flag']=='zero_ambiguous_per_methodology' for r in excel),'ben_mass_positions':len(pdf),'ben_mass_states':dict(collections.Counter(r['cell_state'] for r in pdf)),'ben_pdf_dispositions':len(disp),'exports':{name:digest(a.out/name) for name in exports}}
    (a.out/'qa.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
