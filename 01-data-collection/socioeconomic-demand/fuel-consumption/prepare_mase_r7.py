#!/usr/bin/env python3
"""Consolidate frozen R4-R6 SISEN facts without inventing cross-family equivalence."""
import argparse,calendar,collections,csv,datetime as dt,hashlib,io,json,re,zipfile
from decimal import Decimal
from pathlib import Path
SOURCE='SOCIOECONOMIC_DEMAND__FUEL_CONSUMPTION'
PINS={'originals':'592180ed57d29d61080f99513378ebb86c2eba46b6844152db8395520bfb5059','primary':'ee0ff0e7a109b1c9b71f9de84146fcc0dd39478a90b85f227ca07b0ee571a996'}
INPUTS={'fuel_demand_candidates.csv':'5f732c694d364230c8e2b9002091f6d78392b483874a5d444bf45ad37c39f312','fuel_demand_evidence.csv':'fde305f1d239a68947f554c0eca72bcd63201b7d278eb8aa985b552a22568612','core_monthly.csv':'5bab254b36c5f50f153e8ccb9f55aa7309a66bcc118672431b1f0421119917c2','legacy_candidates.csv':'ec3d1fb734402ec7c88ee2aa4a4da1aaeda528918d17b9ba95fd3f38b4141820','legacy_evidence.csv':'195c5523759b0d1ddf51a61cc2b4924d48792717419411e82eb8691e02c79f4b','conflict_decisions.csv':'3f01ccf61924c8e8b881251d2141a614173b8b09f292a88cc8ecbc7d1b5918c6','mixed_state_evidence.csv':'0bc6e10adef04a5046e0d285e6914d571dc259038229ab6b068518d4a0d4d3ba','ben_road_energy.csv':'8216ab33efa9d2bab977b5a57e391fe7b3279621bff1e5e38d442c166e4b3814','ben_road_mass.csv':'002f8f89bcd8445e29c25ef96d1eee91fb306415fd1782821c65d9f8b457fb70'}
SCOPE='family reference_start reference_end grain geo_level geo_code geo_name product_code product_label channel source_unit'.split()
FACT=['source_id','observation_key','fact_value_id']+SCOPE+['cell_state','value','value_scale']
EVI='source_id fact_value_id snapshot_sha256 locator_kind sheet_index sheet_name row_no column_no page bbox revision evidence_role original_token unit_basis quality_flag'.split()
DEC='source_id observation_key selected_fact_id decision'.split()
CORE='source_id month product family fact_value_id unit conversion_multiplier series_role'.split()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ident(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def pinned(p,h):
    if digest(p)!=h:raise ValueError('archive hash mismatch: '+str(p))
    z=zipfile.ZipFile(p)
    if z.testzip() is not None:raise ValueError('CRC')
    return z
def read_rows(f,expected):
    with f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==expected
        f.seek(0)
        yield from csv.DictReader(io.TextIOWrapper(f,encoding='utf-8',newline=''))
def file_rows(p):return read_rows(p.open('rb'),INPUTS[p.name])
def zip_rows(z,n):return read_rows(z.open(n),INPUTS[n])
def writer(stack,p,fields):
    f=stack.enter_context(p.open('w',encoding='utf-8',newline=''));w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();return w

def main():
    from contextlib import ExitStack
    p=argparse.ArgumentParser();p.add_argument('--originals',type=Path,required=True);p.add_argument('--primary',type=Path,required=True);p.add_argument('--legacy',type=Path,required=True);p.add_argument('--r6',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    facts={};physical=set();seen=set();obs={};states=collections.Counter();counts=collections.Counter();selected={};special={};core_by_cell={};core_candidates={};core_map={};core_compare={};family_counts=collections.Counter();scale_max=0
    with ExitStack() as st:
        z=st.enter_context(pinned(a.originals,PINS['originals']));q=st.enter_context(pinned(a.primary,PINS['primary']));m=json.loads(z.read('manifest.json'));objects=m['objects'];assert len(objects)==712
        for h,v in objects.items():
            b=z.read(v['path']);assert hashlib.sha256(b).hexdigest()==h and len(b)==v['size_bytes']
        receipts=collections.defaultdict(list)
        for u,v in m['receipts'].items():receipts[v['sha256']].append(v)
        assert set(receipts)==set(objects) and sum(map(len,receipts.values()))==715
        sw=writer(st,a.out/'snapshots.csv','source_id snapshot_sha256 raw_file_path retrieved_at published_at'.split())
        for h,v in sorted(objects.items()):
            t=min(dt.datetime.fromisoformat(x['retrieved_at_utc']).astimezone(dt.timezone.utc) for x in receipts[h]);sw.writerow(dict(source_id=SOURCE,snapshot_sha256=h,raw_file_path='release:cat4-mase-r4-primary-20261203/WDS_MASE_SISEN_ORIGINALS_R4.zip!'+v['path'],retrieved_at=t.strftime('%Y-%m-%dT%H:%M:%S'),published_at=''))
        fw=writer(st,a.out/'facts.csv',FACT);ew=writer(st,a.out/'evidence.csv',EVI);dw=writer(st,a.out/'decisions.csv',DEC);cw=writer(st,a.out/'core_map.csv',CORE)
        for r in zip_rows(q,'core_monthly.csv'):
            k=(r['snapshot_sha256'],int(r['sheet_index']),int(r['row_no']),int(r['column_no']));assert k not in core_by_cell;core_by_cell[k]=r
        assert len(core_by_cell)==864
        for r in file_rows(a.r6/'conflict_decisions.csv'):
            key=bytes.fromhex(r['observation_key']);assert key not in special
            special[key]=(r['selected_fact_id'],r['status'],{r['candidate_a'],r['candidate_b']})
        for r in file_rows(a.r6/'mixed_state_evidence.csv'):
            key=bytes.fromhex(r['observation_key']);assert key not in special or special[key][1]=='mixed_preliminary_numeric_definitive_blank'
            if key not in special:special[key]=('', 'mixed_preliminary_numeric_definitive_blank',set())
            special[key][2].add(r['fact_value_id'])
        assert len(special)==1019
        def add_fact(r):
            nonlocal scale_max
            assert r['source_id']==SOURCE and r['observation_key']==ident([SOURCE,*[r[k] for k in SCOPE]])
            assert r['fact_value_id']==ident([r['observation_key'],r['cell_state'],r['value']]);key=bytes.fromhex(r['fact_value_id']);o=bytes.fromhex(r['observation_key']);assert key not in facts
            s=r['cell_state'];v=r['value'];assert s in ('numeric','blank','non_numeric') and (s=='numeric')==bool(v)
            if v:
                d=Decimal(v);assert d.is_finite() and re.fullmatch(r'-?(?:0|[1-9]\d*)(?:\.\d+)?',v);scale=max(0,-d.as_tuple().exponent);assert len(v)<=80;scale_max=max(scale_max,scale);r['value_scale']=scale
            else:r['value_scale']=''
            # Keep full exact source decimal text; typed projection only when exactly representable.
            mask=obs.get(o,0);obs[o]=(mask|{'numeric':1,'blank':2,'non_numeric':4}[s])+(8 if s=='numeric' else 0)
            if o in special:assert r['fact_value_id'] in special[o][2];selected.setdefault(o,set()).add(r['fact_value_id'])
            facts[key]=(o,s,v,r['family']);states[s]+=1;family_counts[r['family']]+=1;fw.writerow(r)
            if r['family']=='bulletin_tab9' and r['grain']=='month' and r['geo_code']=='IT' and r['channel']=='TOTALE' and r['product_code'] in ('D3','F1','C4'):
                prod={'D3':'petrol_unleaded','F1':'diesel_motors','C4':'lpg_autotrazione'}[r['product_code']];core_candidates.setdefault((r['reference_start'],prod),[]).append((key,o,v,s))
        def add_evi(r):
            key=bytes.fromhex(r['fact_value_id']);assert r['source_id']==SOURCE and key in facts and r['snapshot_sha256'] in objects
            o,s,v,fam=facts[key];h=r['snapshot_sha256'];kind=r['locator_kind']
            if kind=='pdf':pk=(h,kind,int(r['page']),r['bbox']);assert r['bbox'] and not r['sheet_index']
            else:pk=(h,kind,int(r['sheet_index']),int(r['row_no']),int(r['column_no']));assert not r['page'] and not r['bbox']
            assert pk not in physical;physical.add(pk);seen.add(key);counts['evidence:'+s]+=1
            t=r['original_token']
            if s=='numeric':
                d=Decimal(t.replace('.','')) if kind in ('html','pdf') else Decimal(t)
                assert d==Decimal(v),(fam,t,v)
            elif s=='blank':assert not t.strip()
            else:assert t.strip()
            if kind!='pdf':
                ck=(h,int(r['sheet_index']),int(r['row_no']),int(r['column_no']))
                if ck in core_by_cell:
                    c=core_by_cell.pop(ck);assert fam=='annual_consumption' and s=='numeric' and Decimal(v)==Decimal(c['value_thousand_tonnes']) and r['evidence_role']=='own_year'
                    k=(c['period'],c['product']);assert k not in core_map;core_map[k]=(key,'THS_T','1000','definitive_annual_workbook')
            ew.writerow(r)
        for rows in (zip_rows(q,'fuel_demand_candidates.csv'),file_rows(a.legacy/'legacy_candidates.csv')):
            for r in rows:add_fact(r)
        for rows in (zip_rows(q,'fuel_demand_evidence.csv'),file_rows(a.legacy/'legacy_evidence.csv')):
            for r in rows:
                r.update(locator_kind='html' if objects[r['snapshot_sha256']]['format']=='html' else 'spreadsheet',page='',bbox='',quality_flag='');add_evi(r)
        assert len(facts)==980197 and len(physical)==1067540 and not core_by_cell and len(core_map)==864
        # Convert the two BEN representations to the same candidate/evidence relation, without unit inference.
        for n in ('ben_road_energy.csv','ben_road_mass.csv'):
            for r in file_rows(a.r6/n):
                energy=n=='ben_road_energy.csv';fam='ben_road_energy' if energy else 'ben_road_mass';y=r['year'];state=r['cell_state'];v=r['value'];v=format(Decimal(v).normalize(),'f') if v else '';v='0' if v and not Decimal(v) else v
                scope=[fam,y+'-01-01',y+'-12-31','annual','country','IT','Italia',r.get('product_code',r['product_label']),r['product_label'],r.get('flow_code',r.get('flow','')),r['unit'] or 'UNSPECIFIED'];o=ident([SOURCE,*scope]);fid=ident([o,state,v]);add_fact(dict(source_id=SOURCE,observation_key=o,fact_value_id=fid,**dict(zip(SCOPE,scope)),cell_state=state,value=v))
                add_evi(dict(source_id=SOURCE,fact_value_id=fid,snapshot_sha256=r['snapshot_sha256'],locator_kind='spreadsheet' if energy else 'pdf',sheet_index=r.get('sheet_index',''),sheet_name=r.get('sheet_name',''),row_no=r.get('row_no',''),column_no=r.get('column_no',''),page=r.get('page',''),bbox=r.get('bbox',''),revision='unspecified',evidence_role='road_balance',original_token=r['original_token'],unit_basis='native_header' if r['unit'] else 'missing_printed_unit',quality_flag=r['quality_flag']))
        assert len(facts)==980970 and len(physical)==1068313 and seen==set(facts) and selected.keys()==special.keys()
        for k,(_,_,ids) in special.items():assert selected[k]==ids
        # A view may resolve single numeric, homogeneous state keys. Explicit decisions override only their native key.
        for o,(winner,decision,ids) in sorted(special.items()):
            if winner:assert facts[bytes.fromhex(winner)][0]==o
            dw.writerow(dict(source_id=SOURCE,observation_key=o.hex(),selected_fact_id=winner,decision=decision))
        # Do not silently use the repeated blank rows in legacy Friuli: leave the four mixed keys unresolved.
        mixed={o for o,mask in obs.items() if (mask&7).bit_count()>1};conflicts={o for o,mask in obs.items() if mask//8>1};assert len(mixed)==28 and len(conflicts)==995
        for o in sorted(mixed-set(special)):dw.writerow(dict(source_id=SOURCE,observation_key=o.hex(),selected_fact_id='',decision='legacy_mixed_state_preserve_both'))
        # Keep Tab.9 series separately from definitive workbook totals; no automatic equivalence or extension.
        for k,vs in sorted(core_candidates.items()):
            assert len({v[1] for v in vs})==1;o=vs[0][1];nums=[v for v in vs if v[3]=='numeric'];winner=special.get(o,(None,))[0] if o in special else nums[0][0].hex() if len(vs)==len(nums)==1 else None
            if winner:core_compare[k]=(bytes.fromhex(winner),'T','1','tab9_internal_market_reported')
        for k,(fid,unit,mult,role) in sorted(core_map.items()):cw.writerow(dict(source_id=SOURCE,month=k[0],product=k[1],family='annual_consumption',fact_value_id=fid.hex(),unit=unit,conversion_multiplier=mult,series_role=role))
        for k,(fid,unit,mult,role) in sorted(core_compare.items()):cw.writerow(dict(source_id=SOURCE,month=k[0],product=k[1],family='bulletin_tab9',fact_value_id=fid.hex(),unit=unit,conversion_multiplier=mult,series_role=role))
        assert len(core_compare)==459 and sum(k[0].startswith('2026') for k in core_compare)==27
        print('FULL_FK_AND_IDENTITY_PASS',len(facts),len(physical),flush=True)
    report={'source_pins':PINS,'objects':len(objects),'facts':len(facts),'evidence':len(physical),'observation_keys':len(obs),'fact_states':dict(states),'evidence_states':dict(counts),'family_counts':dict(family_counts),'numeric_conflicts':len(conflicts),'mixed_state_keys':len(mixed),'decision_rows':1023,'max_value_scale':scale_max,'annual_core_rows':len(core_map),'tab9_core_rows':len(core_compare),'tab9_2026_rows':27,'exports':{p.name:digest(p) for p in sorted(a.out.glob('*.csv'))}}
    (a.out/'qa.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf8');print(json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
