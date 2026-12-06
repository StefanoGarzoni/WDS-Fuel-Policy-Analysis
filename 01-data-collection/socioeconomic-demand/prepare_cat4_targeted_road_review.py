#!/usr/bin/env python3
"""Bounded review of exact printed road tables and local historical addendum; no SQL/network."""
import argparse, datetime as dt, gzip, hashlib, io, json, shutil, tempfile, zipfile
from pathlib import Path
import prepare_historical_supplement as hist

TRAFFIC='WDS_CAT4_TRAFFIC_TOURISM_20261205-181234_EVIDENCE.zip'
TRAFFIC_SHA='629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b'
S05='WDS_CAT4_S05_20261206-104802_EVIDENCE.zip'
TRANSFER='WDS_CAT4_LOCAL_TRANSFER_20261206-210954-341144.zip'
TRANSFER_SHA='b4e7aaf55bfd70513c87ab7ac98bbf2adb7d38afaf34b67c2921f8371c2da4b7'
SUPPLEMENT_CONTENT_SHA='cb45b0d98d59ec656853e9304d6b7f997ea3920f9bc7f9930d45c1d407b2a607'
# Page numbers are original 1-based PDF page indexes, not printed book pagination.
SPEC={
 'cnit_2005':('2d325afaef7868af55ba7d3cb51ffa81cfb6f910a4d32cc1b81d18e4860e6c3b',455,[170,171,172,173]),
 'cnit_2008':('1f8ce36baf641a8d6309104d98f1b6bb33b3a08d0ccda520f1fee5363674392c',502,[175,176,177]),
 'cnit_2022_23':('3173133f770b8cbf6d995f01d4d3c50830d7d2c9ddd8a031289c64c8ffb2fd3e',541,[190,191,192,193]),
 'cnit_2023_24':('ec4bcc884ef551745e1f1a63f169af71317f8cd6488853c1030d44cc5c61296d',328,[74,75,76,77]),
 'mit_2025q2':('50d91b5ed6b6aae329cfa0393e9bb692ee91989e631cbe0875bbab802c34d95d',315,[151,152,153,154,155]),
}

def req(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
def pack(root,target,purpose):
    files=sorted(p for p in root.rglob('*') if p.is_file());manifest={p.relative_to(root).as_posix():{'bytes':p.stat().st_size,'sha256':digest(p)} for p in files};req('manifest.json' not in manifest,'manifest already present');write(root/'manifest.json',{'purpose':purpose,'members':manifest})
    with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for p in sorted(root.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(root).as_posix())
    with zipfile.ZipFile(target) as z:
        req(z.testzip() is None and len(z.namelist())==len(set(z.namelist())) and set(z.namelist())==set(manifest)|{'manifest.json'},'ZIP integrity')
        for n,v in manifest.items():
            b=z.read(n);req(len(b)==v['bytes'] and sha(b)==v['sha256'],'archive readback '+n)
    return {'name':target.name,'bytes':target.stat().st_size,'sha256':digest(target),'members':len(manifest)+1}

def capture(raw,pin,total,pages,folder):
    import fitz
    req(sha(raw)==pin,'PDF pin');req(len(set(pages))==len(pages) and all(1<=n<=total for n in pages),'page indexes');folder.mkdir()
    result=[]
    with fitz.open(stream=raw,filetype='pdf') as d:
        req(d.page_count==total,'PDF page count')
        for n in pages:
            p=d[n-1];text=p.get_text();words=[list(w) for w in p.get_text('words')];req(bool(text.strip()) and bool(words),'textless selected page '+str(n));pix=p.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False);png=pix.tobytes('png');req(png.startswith(b'\x89PNG\r\n\x1a\n'),'render format');(folder/f'page_{n:04d}.png').write_bytes(png);write(folder/f'page_{n:04d}.json',{'source_sha256':pin,'page_1based':n,'rect_points':list(p.rect),'rotation':p.rotation,'image_pixels':[pix.width,pix.height],'text':text,'words':words});result.append({'page':n,'words':len(words),'png_sha256':sha(png)})
    return result

def selftest():
    import fitz
    with tempfile.TemporaryDirectory() as t:
        root=Path(t);d=fitz.open();p=d.new_page();p.insert_text((72,72),'Printed road table 2025 123');raw=d.tobytes();d.close();pin=sha(raw);res=capture(raw,pin,1,[1],root/'capture');req(res[0]['words']==5,'fixture words')
        for h,pages in [('0'*64,[1]),(pin,[2]),(pin,[1,1])]:
            try:capture(raw,h,1,pages,root/'rejected')
            except ValueError:pass
            else:raise AssertionError('bad input accepted')
        pack(root/'capture',root/'fixture.zip','LOCAL_REVIEW_ONLY')
    print('TARGETED_ROAD_FIXTURE_PASS',flush=True)

def main(downloads):
    stamp=dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f');review=downloads/('WDS_CAT4_ROAD_REVIEW_'+stamp+'_EVIDENCE.zip');add=downloads/('WDS_CAT4_HISTORICAL_ADDENDUM_'+stamp+'.zip');gates={};error=None
    with tempfile.TemporaryDirectory(prefix='cat4-road-review-',dir=downloads) as tmp:
        root=Path(tmp);r=root/'review';r.mkdir();a=root/'addendum';a.mkdir()
        try:
            req(shutil.disk_usage(downloads).free>=2*1024**3,'2 GiB free required');selftest();gates['fixture']='PASS'
            for name,pin in ((TRAFFIC,TRAFFIC_SHA),(S05,hist.PIN),(TRANSFER,TRANSFER_SHA)):
                req((downloads/name).is_file() and digest(downloads/name)==pin,'archive pin '+name)
            gates['archives']='PASS'
            hist.run(downloads/S05,a);q=json.loads((a/'historical_supplement_qa.json').read_text(encoding='utf-8'));req(q['rows']==42510 and q['csv_content_sha256']==SUPPLEMENT_CONTENT_SHA and sha(gzip.decompress((a/'historical_supplement.csv.gz').read_bytes()))==SUPPLEMENT_CONTENT_SHA,'historical supplement content pin');shutil.copyfile(a/'historical_supplement_qa.json',r/'historical_supplement_qa.json');write(a/'base_transfer.json',{'name':TRANSFER,'sha256':TRANSFER_SHA,'publication':'NOT_AUTHORIZED_LOCAL_TRANSFER_ONLY'});meta=pack(a,add,'LOCAL_TRANSFER_ADDENDUM_ONLY');write(r/'addendum_summary.json',meta);gates['historical_addendum']='PASS';print('HISTORICAL_ADDENDUM_PASS',meta,flush=True)
            with zipfile.ZipFile(downloads/TRAFFIC) as z:
                m=json.loads(z.read('manifest.json'));rs=m['receipts'];req(rs==json.loads(z.read('receipts.json')),'receipt manifest');report={}
                for name,(pin,n,pages) in SPEC.items():
                    matches=[v for v in rs.values() if v.get('status')=='OK' and v.get('sha256')==pin and v.get('kind')=='pdf'];req(bool(matches),'PDF receipt '+name);v=matches[0];req('anas' not in v.get('family','').lower(),'ANAS quarantine');raw=z.read(v['path']);req(len(raw)==v['size_bytes'],'PDF size');report[name]={'sha256':pin,'url':v['url'],'pages':capture(raw,pin,n,pages,r/name)};print('ROAD_PAGES_PASS',name,len(pages),flush=True)
                write(r/'road_index.json',report)
            gates['road_pages']='PASS'
        except Exception as e:error=str(e);print('GATE_ERROR',error,flush=True)
        status='CAT4_TARGETED_ROAD_REVIEW_PASS' if error is None and set(gates)=={'fixture','archives','historical_addendum','road_pages'} else 'CAT4_TARGETED_ROAD_REVIEW_PARTIAL'
        write(r/'gate_report.json',{'status':status,'error':error,'gates':gates,'runner_sha256':digest(Path(__file__)),'historical_runner_sha256':digest(Path(hist.__file__))});meta=pack(r,review,'LOCAL_REVIEW_ONLY');print(status,'\nEVIDENCE:',review,'\nSHA256:',meta['sha256'],flush=True)
        if add.exists():print('LOCAL_ADDENDUM:',add,flush=True)
    return 0 if status.endswith('_PASS') else 2

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--downloads',type=Path);p.add_argument('--self-test',action='store_true');a=p.parse_args()
    if a.self_test:selftest()
    else:
        req(a.downloads is not None,'downloads required');raise SystemExit(main(a.downloads))
