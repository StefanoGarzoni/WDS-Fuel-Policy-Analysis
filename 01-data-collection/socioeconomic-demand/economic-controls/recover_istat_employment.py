#!/usr/bin/env python3
"""Recover only the missing ISTAT monthly employment-rate flow in disjoint time windows."""
import argparse, datetime as dt, hashlib, json, re, tempfile, zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
import collect_istat_controls as c
FID='150_872_DF_DCCV_TAXOCCUMENS1_1'
BASE_MANIFEST='9d9bd2c8f1c6f0cf846c281e1f1f86c144e497174111b30f054f92ba59614fdd'
BASE_ARCHIVE='66f1dc57fd9988c90fd2c2f34ff7da42a4429ca245223ae4452f8f90815f0b47'
DIMS={'FREQ','REF_AREA','DATA_TYPE','ADJUSTMENT','SEX','AGE','EDITION'}
WINDOWS=[('1970-01','2008-12'),('2009-01','2013-12'),('2014-01','2018-12'),('2019-01','2023-12'),('2024-01',None)]
def require(ok,msg):
    if not ok:raise ValueError(msg)
def inspect(p,start,end):
    periods=set();keys=set();n=0;header=False;series_count=0;missing=0
    with p.open('rb') as f:
        for event,e in ET.iterparse(f,events=('end',)):
            t=c.tag(e)
            if t=='Header':
                refs=[x for x in e.iter() if c.tag(x)=='Ref' and x.get('id')==FID and x.get('agencyID')=='IT1' and x.get('version')=='1.0']
                require(len(refs)==1,'wrong/missing flow in SDMX header');header=True
            if t!='Series':continue
            ks=[x for x in e if c.tag(x)=='SeriesKey'];require(len(ks)==1,'series key count')
            pairs=[(x.get('id'),x.get('value')) for x in ks[0] if c.tag(x)=='Value'];d=dict(pairs)
            require(len(pairs)==len(d)==len(DIMS) and set(d)==DIMS and all(d.values()) and d['FREQ']=='M','unexpected series dimensions')
            sk=tuple(sorted(pairs));require(sk not in keys,'duplicate series');keys.add(sk);series_count+=1;seen=set()
            for o in e:
                if c.tag(o)!='Obs':continue
                pp=[x.get('value') for x in o if c.tag(x)=='ObsDimension'];vv=[x.get('value') for x in o if c.tag(x)=='ObsValue']
                require(len(pp)==1 and re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])',pp[0] or '') and len(vv)<=1,'invalid month/value')
                month=pp[0];require(start<=month and (end is None or month<=end) and month not in seen,'outside window or duplicate month')
                seen.add(month);periods.add(month);n+=1;missing+=not vv or vv[0] in ('',None)
            e.clear()
    require(header and n>0,'missing header or observations')
    return {'observations':n,'series':series_count,'periods':sorted(periods),'missing_value_positions':missing}
def selftest():
    pairs=''.join(f'<Value id="{k}" value="'+('M' if k=='FREQ' else 'X')+'"/>' for k in sorted(DIMS))
    xml=f'<GenericData><Header><Ref agencyID="IT1" id="{FID}" version="1.0"/></Header><DataSet><Series><SeriesKey>{pairs}</SeriesKey><Obs><ObsDimension value="2004-01"/><ObsValue value="0"/></Obs></Series></DataSet></GenericData>'
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'fixture.xml';p.write_bytes(xml.encode());assert inspect(p,*WINDOWS[0])['observations']==1
        for bad in (xml.replace(FID,'WRONG'),xml.replace('2004-01','2009-01'),xml.replace('2004-01','2004-13'),xml.replace('id="AGE"','id="SEX"'),xml.replace('</Series>','<Obs><ObsDimension value="2004-01"/></Obs></Series>')):
            p.write_bytes(bad.encode())
            try:inspect(p,*WINDOWS[0])
            except ValueError:pass
            else:raise AssertionError('invalid fixture accepted')
            p.unlink()
    print('RECOVERY_SELF_TEST_PASS',flush=True)
def main():
    a=argparse.ArgumentParser();a.add_argument('--base',type=Path);a.add_argument('--out',type=Path);a.add_argument('--self-test',action='store_true');args=a.parse_args()
    if args.self_test:selftest();return 0
    if not args.base or not args.out:a.error('--base and --out required')
    require(args.base.resolve()!=args.out.resolve(),'separate recovery cache required')
    p=args.base/'manifest.json';require(c.digest(p)==BASE_MANIFEST,'baseline manifest SHA mismatch');m=json.loads(p.read_bytes())
    require(m['summary']['completed_flows']==17 and m['summary']['unique_objects']==42 and FID not in m['completed'],'baseline census')
    for r in m['receipts'].values():
        if r['status']=='OK':
            f=args.base/r['path'];require(f.stat().st_size==r['size_bytes'] and c.digest(f)==r['sha256'],'baseline raw SHA '+r['family'])
    print('BASE_42_OBJECTS_VERIFIED',flush=True)
    col=c.Collector(args.out);results=[];issues=[];periods=set()
    for start,end in WINDOWS:
        url=c.BASE+f'data/IT1,{FID},1.0/all?startPeriod={start}'+(f'&endPeriod={end}' if end else '')+'&dimensionAtObservation=TIME_PERIOD'
        try:
            p=col.get(url,'data',c.DATA,'employment_rate_monthly_'+start)
            if not p:issues.append({'start':start,'end':end,'error':'request_failed'});continue
            q=inspect(p,start,end);require(not periods.intersection(q['periods']),'overlapping windows');periods.update(q['periods'])
            results.append({'start':start,'end':end,'sha256':c.digest(p),'profile':q});print('WINDOW_PASS',start,end,q['observations'],flush=True)
        except Exception as e:
            issues.append({'start':start,'end':end,'error':str(e)[:400]})
            if col.blocked:break
    if periods:
        y,mo=map(int,min(periods).split('-'));ly,lm=map(int,max(periods).split('-'));expected=set()
        while (y,mo)<=(ly,lm):
            expected.add(f'{y:04d}-{mo:02d}');y,mo=(y+1,1) if mo==12 else (y,mo+1)
        if expected-periods:issues.append({'missing_global_months':sorted(expected-periods)})
    ok=len(results)==len(WINDOWS) and not issues
    summary={'status':'PARTITION_RECOVERY_PASS_REVIEW_PENDING' if ok else 'PARTITION_RECOVERY_PARTIAL','baseline_archive_sha256':BASE_ARCHIVE,'baseline_manifest_sha256':BASE_MANIFEST,'flow':FID,'results':results,'issues':issues,'receipts':col.receipts,'observations':sum(x['profile']['observations'] for x in results),'period_min':min(periods) if periods else None,'period_max':max(periods) if periods else None}
    c.save(args.out/'manifest.json',summary);archive=args.out.parent/(args.out.name+'_'+dt.datetime.now().strftime('%Y%m%d-%H%M%S')+'_EVIDENCE.zip')
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for f in sorted(args.out.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(args.out).as_posix())
    with zipfile.ZipFile(archive) as z:require(z.testzip() is None,'ZIP CRC')
    print(summary['status'],'windows',len(results),'/',len(WINDOWS),'observations',summary['observations'],'issues',len(issues),flush=True);print('EVIDENCE:',archive,'SHA256:',c.digest(archive),flush=True)
    return 0 if ok else 2
if __name__=='__main__':raise SystemExit(main())
