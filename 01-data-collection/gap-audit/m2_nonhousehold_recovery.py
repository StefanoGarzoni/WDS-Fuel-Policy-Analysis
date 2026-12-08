#!/usr/bin/env python3
"""M2 targeted audit recovery; no SQL, no mutation, no new source data."""
import argparse, csv, gzip, hashlib, io, json, subprocess, tempfile, zipfile
from pathlib import Path
from collections import Counter
REPO='StefanoGarzoni/WDS-Fuel-Policy-Analysis'
TAG='electric-mobility-electricity-post-s09-20261202'
ASSET='WDS_ELECTRICITY_ADDITIVE_NORMALIZED_20261202.zip'
ZIP_SHA='479273fe0ed2a4152559ce95bcb8abf1fd913406ae960ace26b99704345609e8'
CSV_SHA='2255f583090561d592726d2f11cbbe79ec19be010410f7e7a499928e08e28b68'
HEADER='source_id source_snapshot_sha256 frequency siec consumption unit tax currency geo period original_cell flag value source_row source_column'.split()
PERIODS=[f'{y}-S{s}' for y in range(2019,2026) for s in (1,2)]
COUNTRIES={'IT','DE','FR','ES'}
def req(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def profile(raw,strict=True):
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig'),newline=''))
    req(reader.fieldnames==HEADER,'normalized header mismatch')
    seen=set(); groups={}; physical=numeric=0
    for r in reader:
        req(None not in r and all(v is not None for v in r.values()),'CSV row shape')
        physical+=1; numeric+=bool(r['value'])
        k=tuple(r[x] for x in HEADER[2:9]); p=r['period']
        req((k,p) not in seen,'duplicate dimension/period'); seen.add((k,p))
        if r['geo'] in COUNTRIES and r['currency']=='EUR':
            v=groups.setdefault(k,set())
            if r['value'] and p in PERIODS:v.add(p)
    if strict: req((physical,numeric,len({k for k,p in seen}))==(287133,95895,3729),'frozen census')
    req(groups,'no selected series')
    series=[{'key':list(k),'numeric_periods':len(v),'absent_or_nonnumeric':[p for p in PERIODS if p not in v]} for k,v in sorted(groups.items())]
    return {'physical_rows':physical,'numeric_all':numeric,'selected_series':len(series),'coverage_distribution':dict(sorted(Counter(x['numeric_periods'] for x in series).items())),'series':series,'scope':'All represented EUR series in IT DE FR ES, 2019-2025. All-missing bands are not automatically material gaps.'}
def selftest():
    f=io.StringIO();w=csv.writer(f,lineterminator='\n');w.writerow(HEADER)
    row=['s','h','S','E7000','MWH_LT20','KWH','X_VAT','EUR','IT','2019-S1','0','','0','2','3'];w.writerow(row);row[9]='2019-S2';row[10]=':';row[12]='';w.writerow(row)
    raw=f.getvalue().encode();q=profile(raw,False);req(q['series'][0]['numeric_periods']==1 and q['series'][0]['absent_or_nonnumeric'][0]=='2019-S2','zero/missing fixture')
    try:profile(raw.replace(b'frequency',b'freq',1),False)
    except ValueError:pass
    else:raise AssertionError('bad header accepted')
    print('M2_NONHOUSEHOLD_SELF_TEST_PASS',flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--downloads',type=Path);p.add_argument('--self-test',action='store_true');a=p.parse_args();selftest()
    if a.self_test:return
    req(a.downloads and a.downloads.is_dir(),'downloads missing')
    with tempfile.TemporaryDirectory(prefix='m2-nonhousehold-') as td:
        subprocess.run(['gh','release','download',TAG,'--repo',REPO,'--pattern',ASSET,'--dir',td],check=True,timeout=240)
        zpath=Path(td)/ASSET;req(sha(zpath.read_bytes())==ZIP_SHA,'release SHA')
        with zipfile.ZipFile(zpath) as z:
            req(z.testzip() is None,'release CRC');raw=gzip.decompress(z.read('nrg_pc_205.csv.gz'))
        req(sha(raw)==CSV_SHA,'decoded CSV SHA');q=profile(raw)
    out=a.downloads/'WDS_M2_NONHOUSEHOLD_RECOVERY_20261208.json';result={'status':'M2_NONHOUSEHOLD_COVERAGE_PASS','release_tag':TAG,'asset':ASSET,'archive_sha256':ZIP_SHA,'decoded_csv_sha256':CSV_SHA,'result':q}
    out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n',encoding='utf-8');print('M2_NONHOUSEHOLD_COVERAGE_PASS',q['physical_rows'],q['numeric_all'],q['selected_series'],q['coverage_distribution']);print('EVIDENCE:',out,'\nSHA256:',sha(out.read_bytes()))
if __name__=='__main__':main()
