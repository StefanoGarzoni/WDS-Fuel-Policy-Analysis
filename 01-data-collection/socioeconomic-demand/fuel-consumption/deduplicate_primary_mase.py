#!/usr/bin/env python3
"""Collapse exact native-scope value repeats, keeping every physical evidence cell."""
import argparse,collections,csv,hashlib,json
from decimal import Decimal
from pathlib import Path
SOURCE='SOCIOECONOMIC_DEMAND__FUEL_CONSUMPTION'
SCOPE='family reference_start reference_end grain geo_level geo_code geo_name product_code product_label channel source_unit'.split()
FACT=['source_id','observation_key','fact_value_id']+SCOPE+['cell_state','value']
EVIDENCE='source_id fact_value_id snapshot_sha256 sheet_index sheet_name row_no column_no revision evidence_role original_token unit_basis'.split()
def sha(data):return hashlib.sha256(data).hexdigest()
def identity(seq):return sha(json.dumps(seq,ensure_ascii=False,separators=(',',':')).encode('utf-8'))
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--primary',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    q=json.loads((a.primary/'qa.json').read_text(encoding='utf-8'));src=a.primary/'primary_native_cells.csv';assert digest(src)==q['exports'][src.name]
    fact_path=a.out/'fuel_demand_candidates.csv';evi_path=a.out/'fuel_demand_evidence.csv';tot=0;counts=collections.Counter();precision=collections.Counter()
    seen=set();physical=set();obs_state={};state_mask={'numeric':1,'blank':2,'non_numeric':4}
    if True:
        with src.open(encoding='utf-8',newline='') as f,fact_path.open('w',encoding='utf-8',newline='') as fo,evi_path.open('w',encoding='utf-8',newline='') as eo:
            fw=csv.writer(fo,lineterminator='\n');ew=csv.writer(eo,lineterminator='\n');fw.writerow(FACT);ew.writerow(EVIDENCE)
            for x in csv.DictReader(f):
                scope=[x[k] for k in SCOPE];obs=identity([SOURCE,*scope]);state=x['cell_state'];assert state in ('numeric','blank','non_numeric');v=''
                if state=='numeric':
                    d=Decimal(x['value']);assert d.is_finite();v=format(d.normalize(),'f') if d else '0';precision[max(0,-Decimal(v).as_tuple().exponent)]+=1
                fid=identity([obs,state,v]);b=bytes.fromhex(fid);o=bytes.fromhex(obs);counts['evidence:'+state]+=1
                if b not in seen:
                    seen.add(b);obs_state[o]=(obs_state.get(o,0)|state_mask[state])+(8 if state=='numeric' else 0)
                    fw.writerow([SOURCE,obs,fid,*scope,state,v]);counts['facts:'+state]+=1
                pk=(bytes.fromhex(x['snapshot_sha256']),int(x['sheet_index']),int(x['row_no']),int(x['column_no']));assert pk not in physical;physical.add(pk)
                unit_basis='companion_2023_workbook' if x['snapshot_sha256']=='ad39bf46813847821820f232fbd150944181eaebadd467695f2d9eb9f6062b32' else 'native_header'
                ew.writerow([SOURCE,fid,*[x[k] for k in EVIDENCE[2:-1]],unit_basis]);tot+=1
        assert tot==sum(q['cell_counts'].values())==len(physical)
        observation_keys=len(obs_state);numeric_conflicts=sum(v//8>1 for v in obs_state.values());mixed_state_keys=sum((v&7).bit_count()>1 for v in obs_state.values())
    report={'source_primary_sha256':digest(src),'counts':dict(counts),'physical_evidence_rows':tot,'candidate_fact_rows':sum(v for k,v in counts.items() if k.startswith('facts:')),'observation_keys':observation_keys,'numeric_conflict_keys':numeric_conflicts,'mixed_state_keys':mixed_state_keys,'numeric_precision_histogram':dict(sorted(precision.items())),'exports':{p.name:digest(p) for p in (fact_path,evi_path)}}
    report['exact_repeated_evidence_rows']=tot-report['candidate_fact_rows'];(a.out/'qa.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
