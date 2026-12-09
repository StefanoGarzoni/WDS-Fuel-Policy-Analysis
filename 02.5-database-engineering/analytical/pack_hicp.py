#!/usr/bin/env python3
"""Lossless HICP series packing pilot. No live SQL mutation.
Input: exact published structured ZIP; output: per-series compressed JSONL
and receipts. SQL loader and actual SQL readback are subsequent gates.
"""
import argparse, csv, gzip, hashlib, io, json, re, shutil, tempfile, time, zipfile
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

ASSET_SHA="56501a0bfe98ab01dda8e5d35c509b9369868d0063aae6c82e50a228ee7933c3"
ASSET_BYTES=128603602
NUM=re.compile(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?\Z',re.ASCII)
def req(ok,msg):
    if not ok: raise ValueError(msg)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(x):
    return json.dumps(x,ensure_ascii=False,separators=(',',':'))
@lru_cache(maxsize=65536)
def classify(token):
    req(isinstance(token,str) and 0<len(token.encode('utf-8'))<=128 and bool(token.strip()),'token width/state')
    first=token.strip().split()[0]
    if first==':':return False,None
    req(NUM.fullmatch(first),'nonnumeric token')
    d=Decimal(first)
    if not d:return True,'0'
    sign,digits,exp=d.as_tuple()
    while digits[-1]==0:
        digits=digits[:-1];exp+=1
    if exp < -12 or len(digits)+exp>26:return True,None
    return True,format(Decimal((sign,digits,exp)),'f')

def header_bytes(h):
    return ('\t'.join([','.join(h['dimensions'])+'\\'+h['axis_name']]+h['axis_native'])+'\n').encode()
def pack(src, out, q):
    """Streaming pack + full matrix reconstruction from input and output."""
    with gzip.open(src,'rt',encoding='utf-8',newline='') as f, gzip.open(out,'wt',encoding='utf-8',newline='\n') as w:
        h=json.loads(f.readline())
        for k in ('code','data_sha256','metadata_sha256','metadata_archive_sha256'):
            req(h[k]==q[k],'header pin '+k)
        axis=h['axis_native'];width=len(axis);dims=h['dimensions']
        req(width==q['axis_columns'] and len(set(v.strip() for v in axis))==width,'axis')
        req(h['axis_name'].upper()=='TIME_PERIOD' and 'geo' in dims and len(set(dims))==len(dims),'dimensions')
        gi=dims.index('geo');seen=set();digest=hashlib.sha256(header_bytes(h));n=m=rows=0
        w.write(js(h)+'\n')
        for i,line in enumerate(f,2):
            rid,key,runs=json.loads(line)
            req(type(rid) is int and rid==i and key not in seen,'native row/key')
            seen.add(key);parts=key.split(',')
            req(len(parts)==len(dims),'native dimensions')
            cells=[]; packed=[];prev=None;nn=mm=0
            for count,token in runs:
                req(type(count) is int and 0<count<=width-len(cells) and token!=prev,'run bounds')
                prev=token;yes,proj=classify(token);cells.extend([token]*count)
                packed.append([count,token,proj])
                if yes:nn+=count
                else:mm+=count
            req(len(cells)==width,'axis coverage')
            digest.update(('\t'.join([key]+cells)+'\n').encode())
            w.write(js([rid,key,parts[gi],nn,mm,packed])+'\n')
            n+=nn;m+=mm;rows+=1
    req((rows,n,m)==(q['series'],q['counts']['numeric'],q['counts']['missing']),'scope census')
    req(digest.hexdigest()==q['matrix_sha256'],'native matrix hash')
    # Reconstruct the entire native matrix from serialized output; compare
    # every projected run and independently reproduce the original fingerprint.
    with gzip.open(out,'rt',encoding='utf-8',newline='') as f:
        hh=json.loads(f.readline());req(hh==h,'header readback')
        d2=hashlib.sha256(header_bytes(hh));nn=mm=nr=0
        seen2=set()
        for i,line in enumerate(f,2):
            rid,key,geo,cn,cm,runs=json.loads(line)
            req(rid==i and key not in seen2 and geo==key.split(',')[gi],'readback key')
            seen2.add(key);cells=[];rn=rm=0;prev=None
            for count,token,proj in runs:
                req(type(count) is int and 0<count<=width-len(cells) and token!=prev,'readback run')
                prev=token;yes,wanted=classify(token);req(proj==wanted,'projection mismatch')
                cells.extend([token]*count)
                if yes:rn+=count
                else:rm+=count
            req(len(cells)==width and (rn,rm)==(cn,cm),'readback census')
            d2.update(('\t'.join([key]+cells)+'\n').encode());nn+=rn;mm+=rm;nr+=1
    req((nr,nn,mm)==(rows,n,m) and d2.hexdigest()==q['matrix_sha256'],'lossless readback')
    return {'code':q['code'],'series':rows,'numeric':n,'missing':m,'axis':width,
            'matrix_sha256':d2.hexdigest(),'export_sha256':sha(src),'packed_sha256':sha(out),
            'packed_bytes':out.stat().st_size,'readback':'PASS'}

def fixture():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);a=p/'in.gz';b=p/'out.gz'
        h={'code':'fixture','data_sha256':'a'*64,'metadata_sha256':'b'*64,
           'metadata_archive_sha256':'c'*64,'dimensions':['unit','geo'],'axis_name':'TIME_PERIOD',
           'axis_native':['2020-01','2020-02','2020-03','2020-04']}
        rows=[[2,'I15,IT',[[1,'100.0'],[1,': '],[2,'101.2 p']]],
              [3,'I15,FR',[[4,'0']]]]
        with gzip.open(a,'wt',encoding='utf-8') as f:
            f.write(js(h)+'\n')
            for x in rows:f.write(js(x)+'\n')
        d=hashlib.sha256(header_bytes(h))
        d.update('I15,IT\t100.0\t: \t101.2 p\t101.2 p\nI15,FR\t0\t0\t0\t0\n'.encode())
        q={**h,'axis_columns':4,'series':2,'counts':{'numeric':7,'missing':1},'matrix_sha256':d.hexdigest()}
        r=pack(a,b,q);req(r['series']==2 and r['numeric']==7,'fixture')
        bad={**q,'matrix_sha256':'0'*64}
        try:pack(a,b,bad)
        except ValueError as ex:req('matrix hash' in str(ex),'negative fixture reason')
        else:raise AssertionError('bad matrix accepted')
    print('OPT_HICP_SELF_TEST_PASS',flush=True)

def main():
    a=argparse.ArgumentParser()
    a.add_argument('--self-test',action='store_true')
    a.add_argument('--archive',type=Path);a.add_argument('--pins',type=Path);a.add_argument('--out',type=Path)
    opt=a.parse_args()
    if opt.self_test:fixture();return
    req(opt.archive and opt.pins and opt.out,'required archive/pins/out')
    req(opt.archive.stat().st_size==ASSET_BYTES and sha(opt.archive)==ASSET_SHA,'structured asset identity')
    pins=json.loads(opt.pins.read_text(encoding='utf-8'));req(len(pins)==5 and len({q['code'] for q in pins})==5,'five HICP flows')
    req(sum(q['series'] for q in pins)==182712 and sum(q['counts']['numeric'] for q in pins)==40810752 and sum(q['counts']['missing'] for q in pins)==25432592,'certified totals')
    opt.out.mkdir(parents=True,exist_ok=False)
    req(shutil.disk_usage(opt.out).free>=5*1024**3,'free disk')
    t=time.perf_counter();reports=[]
    try:
        with zipfile.ZipFile(opt.archive) as z:
            req(len(z.namelist())==len(set(z.namelist())),'duplicate ZIP path')
            for q in pins:
                code=q['code'];req(re.fullmatch('prc_hicp_[a-z0-9]+',code),'scope code')
                member='native/eurostat/'+code+'.jsonl.gz'
                with tempfile.TemporaryDirectory(dir=opt.out) as temp:
                    p=Path(temp)/'input.gz'
                    with z.open(member) as f,p.open('wb') as o:shutil.copyfileobj(f,o)
                    req(sha(p)==q['output_sha256'],'source export hash '+code)
                    r=pack(p,opt.out/(code+'.packed.jsonl.gz'),q)
                reports.append(r);print('OPT_HICP_SCOPE_PASS',code,r['series'],r['numeric'],r['missing'],flush=True)
        status='PASS_PACKED_FILES_NOT_SQL'
    except Exception as e:
        status='PARTIAL';print('OPT_HICP_STOP',str(e),flush=True);raise
    finally:
        (opt.out/'summary.json').write_text(json.dumps({'status':status,'reports':reports,'seconds':round(time.perf_counter()-t,3),'sql_mutated':False,'pins_sha256':sha(opt.pins)},indent=2)+'\n',encoding='utf-8')
    print('OPT_HICP_PACK_PASS',sum(r['series'] for r in reports),flush=True)
if __name__=='__main__':main()
