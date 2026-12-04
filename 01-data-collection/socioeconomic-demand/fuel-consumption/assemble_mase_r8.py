#!/usr/bin/env python3
"""Merge SHA-pinned R7/R8 exports with streaming cross-scope collision checks."""
import argparse,collections,csv,hashlib,json,tempfile
from pathlib import Path
SOURCE='SOCIOECONOMIC_DEMAND__FUEL_CONSUMPTION'
R7={
 'facts.csv':('44c55cf56a8023428ea1eaaddaf6f40e312bf52ce1bf4736236c9334a8166ac0',980970),
 'evidence.csv':('2aff6c0e11fb425ca85159753ca688d42ed402788215351d5edb23dd06cd2f49',1068313),
 'decisions.csv':('bb47128787fc6cb591e1ce7a0c7b158c580690808ad5480e4acfc6e4cb20de4e',1023),
 'snapshots.csv':('35ca696983ae30afebe2c72940a8de23bc36792ce62f32f31225b1859743929b',712),
 'core_map.csv':('63da39dc0ce88d6402bd9dc14df0c4c3dac87bee6361c8662b787a665e156503',1323)}
R8={
 'facts.csv':('d6921abcb75062cc0eb776fb33216530fe492813d1ee7720a3b33033ea2bf317',2880),
 'evidence.csv':('c03c265b4aeae2681820064f0c9369141eab06c5b1e34522720e4e932e8fd69f',5760),
 'snapshots.csv':('7d099522f17c27c2be130bbc28b078f68d4afdb906e1611982faf80cffc6b50e',10),
 'core_map.csv':('8d938698cfdff74db08efb4d636a8522b3f2712388a15914bd1c67dce42fe4e6',30)}
FIELDS={
 'facts.csv':'source_id observation_key fact_value_id family reference_start reference_end grain geo_level geo_code geo_name product_code product_label channel source_unit cell_state value value_scale'.split(),
 'evidence.csv':'source_id fact_value_id snapshot_sha256 locator_kind sheet_index sheet_name row_no column_no page bbox revision evidence_role original_token unit_basis quality_flag'.split(),
 'decisions.csv':'source_id observation_key selected_fact_id decision'.split(),
 'snapshots.csv':'source_id snapshot_sha256 raw_file_path retrieved_at published_at'.split(),
 'core_map.csv':'source_id month product family fact_value_id unit conversion_multiplier series_role'.split()}
FAMILIES={'preliminary_consumption','preliminary_lubricants'}
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def records(p):
    with p.open(encoding='utf-8',newline='') as f:
        r=csv.DictReader(f);assert r.fieldnames==FIELDS[p.name],p
        for x in r:
            assert None not in x and all(v is not None for v in x.values()) and x['source_id']==SOURCE,p
            yield x
def verify(p,spec):
    assert digest(p)==spec[0],f'Input SHA mismatch: {p}'
def key(n,r):
    if n=='facts.csv':return r['fact_value_id']
    if n=='snapshots.csv':return r['snapshot_sha256']
    if n=='core_map.csv':return (r['month'],r['product'],r['family'])
    if n=='evidence.csv':return (r['snapshot_sha256'],r['locator_kind'],r['page'],r['bbox'],r['sheet_index'],r['row_no'],r['column_no'])
    return r['observation_key']
def unique(rows,k):
    out={k(r) for r in rows};assert len(out)==len(rows),'duplicate key';return out
def validate_delta(delta):
    ids=unique(delta['facts.csv'],lambda r:r['fact_value_id']);obs=unique(delta['facts.csv'],lambda r:r['observation_key']);snap=unique(delta['snapshots.csv'],lambda r:r['snapshot_sha256'])
    assert {r['family'] for r in delta['facts.csv']}==FAMILIES
    assert {r['fact_value_id'] for r in delta['evidence.csv']}==ids
    assert {r['snapshot_sha256'] for r in delta['evidence.csv']}==snap
    assert {r['fact_value_id'] for r in delta['core_map.csv']}<=ids
    assert all(r['family']=='preliminary_consumption' and r['series_role']=='preliminary_monthly_workbook' for r in delta['core_map.csv'])
    for n,rs in delta.items():unique(rs,lambda r:key(n,r))
    assert set(collections.Counter(r['fact_value_id'] for r in delta['evidence.csv']).values())=={2}
    return ids,obs,snap

def assemble(r7,r8,out,r7pins=R7,r8pins=R8):
    delta={}
    for n,pin in r8pins.items():
        verify(r8/n,pin);delta[n]=list(records(r8/n));assert len(delta[n])==pin[1]
    ids,obs,snap=validate_delta(delta);out.mkdir(parents=True,exist_ok=False)
    results={}
    for n,pin in r7pins.items():
        verify(r7/n,pin);added=delta.get(n,[]);newkeys={key(n,r) for r in added};count=0
        with (out/n).open('w',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=FIELDS[n],lineterminator='\n');w.writeheader()
            for r in records(r7/n):
                assert key(n,r) not in newkeys,(n,'cross-batch duplicate')
                if n=='facts.csv':assert r['observation_key'] not in obs and r['family'] not in FAMILIES
                if n=='evidence.csv':assert r['snapshot_sha256'] not in snap and r['fact_value_id'] not in ids
                if n=='decisions.csv':assert r['observation_key'] not in obs and r['selected_fact_id'] not in ids
                if n=='core_map.csv':assert r['fact_value_id'] not in ids
                w.writerow(r);count+=1
            assert count==pin[1],(n,count,pin[1]);w.writerows(added)
        results[n]={'rows':count+len(added),'sha256':digest(out/n)};print('MERGED',n,results[n]['rows'],flush=True)
    qa={'status':'PINNED_ASSEMBLY_PASS','r7_inputs':r7pins,'r8_inputs':r8pins,'outputs':results}
    (out/'assembly_qa.json').write_text(json.dumps(qa,indent=2,sort_keys=True)+'\n',encoding='utf-8');return qa

def self_test():
    with tempfile.TemporaryDirectory() as t:
        root=Path(t);a=root/'a';b=root/'b';a.mkdir();b.mkdir()
        def make(n,**kw):return {**dict.fromkeys(FIELDS[n],''),'source_id':SOURCE,**kw}
        def fixture(folder,rows):
            spec={}
            for n,rs in rows.items():
                with (folder/n).open('w',encoding='utf-8',newline='') as f:
                    w=csv.DictWriter(f,fieldnames=FIELDS[n],lineterminator='\n');w.writeheader();w.writerows(rs)
                spec[n]=(digest(folder/n),len(rs))
            return spec
        old={n:[] for n in FIELDS};old['facts.csv']=[make('facts.csv',fact_value_id='old',observation_key='old_obs',family='annual_consumption')]
        new={n:[] for n in R8};new['facts.csv']=[make('facts.csv',fact_value_id='new'+str(i),observation_key='new_obs'+str(i),family=fam) for i,fam in enumerate(sorted(FAMILIES))]
        new['snapshots.csv']=[make('snapshots.csv',snapshot_sha256='new_snap')]
        new['evidence.csv']=[make('evidence.csv',fact_value_id='new'+str(i),snapshot_sha256='new_snap',locator_kind='spreadsheet',sheet_index=str(j),row_no=str(i+1),column_no='1') for i in range(2) for j in (1,2)]
        new['core_map.csv']=[make('core_map.csv',month='2026-01-01',product='diesel_motors',family='preliminary_consumption',fact_value_id='new0',series_role='preliminary_monthly_workbook')]
        p=fixture(a,old);q=fixture(b,new);x=assemble(a,b,root/'out',p,q);assert x['outputs']['facts.csv']['rows']==3
        old['facts.csv'][0]['observation_key']='new_obs0';p=fixture(a,old)
        try:assemble(a,b,root/'collision',p,q)
        except AssertionError:pass
        else:raise AssertionError('collision not rejected')
        with (b/'facts.csv').open('a',encoding='utf-8') as f:f.write('tamper\n')
        try:assemble(a,b,root/'tamper',p,q)
        except AssertionError:pass
        else:raise AssertionError('digest mismatch not rejected')
    print('ASSEMBLY_SELF_TEST_PASS')

def main():
    p=argparse.ArgumentParser();p.add_argument('--r7',type=Path);p.add_argument('--r8',type=Path);p.add_argument('--out',type=Path);p.add_argument('--self-test',action='store_true');a=p.parse_args()
    if a.self_test:self_test();return
    if not all((a.r7,a.r8,a.out)):p.error('r7, r8, out required')
    print(json.dumps(assemble(a.r7,a.r8,a.out),sort_keys=True))
if __name__=='__main__':main()
