#!/usr/bin/env python3
"""Lossless native row/run representation of the pinned non-oil Eurostat matrices."""
import argparse, collections, gzip, hashlib, io, itertools, json, zipfile
from pathlib import Path
PINS={'macro':'55843ef4d00d3be7fcb720bb1310bcef2b7675441900a55ba037956da0a74ff1','traffic':'629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b','delta':'e256ab420da9ab89525ff8f47795e4f5a005259f45e1f2daca0738bbf29faee9'}
CODES={'nama_10r_2hhinc','prc_hicp_midx','prc_hicp_manr','prc_hicp_mmor','prc_hicp_mv12r','prc_hicp_minr','road_go_ta_tott','road_go_tq_tott','tour_occ_arm','tour_occ_nim','tour_occ_nin2m'}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def sha(b):return hashlib.sha256(b).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def pack(cells):return [[len(list(g)),v] for v,g in itertools.groupby(cells)]
def unpack(runs,n):
    cells=[]
    for count,v in runs:
        require(type(count) is int and 0<count<=n-len(cells) and isinstance(v,str),'run bounds/token');cells.extend([v]*count)
    require(len(cells)==n,'axis length');return cells

def one(z,r,s,metadata,code,out,archive_pin,meta_pin):
    raw=z.read(r['path']);require(sha(raw)==r['sha256'] and len(raw)==r['size_bytes'],'data pin');require(sha(metadata)==s['sha256'] and len(metadata)==s['size_bytes'],'structure pin');q=r['profile'];counts=collections.Counter();runs_count=collections.Counter();keys=set();original=hashlib.sha256();path=out/(code+'.jsonl.gz');axis=[]
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as g,io.TextIOWrapper(g,encoding='utf-8-sig',newline='') as f,path.open('wb') as o,gzip.GzipFile(filename='',fileobj=o,mode='wb',mtime=0,compresslevel=3) as gz,io.TextIOWrapper(gz,encoding='utf-8',newline='\n') as t:
        h=f.readline().rstrip('\r\n').split('\t');head,sep,axis_name=h[0].partition('\\');dims=head.split(',');axis=h[1:];periods=[v.strip() for v in axis];require(sep and axis_name.upper()=='TIME_PERIOD' and dims==q['dimensions'] and len(set(periods))==len(periods),'axis');require(set(periods)==set(q.get('period_columns',q.get('periods',q.get('native_years',[])))),'profile axis');header={'code':code,'archive_sha256':archive_pin,'data_sha256':r['sha256'],'metadata_sha256':s['sha256'],'metadata_archive_sha256':meta_pin,'dimensions':dims,'axis_native':axis,'axis_name':axis_name};t.write(j(header)+'\n');original.update(('\t'.join(h)+'\n').encode());state_cache={}
        for row,line in enumerate(f,2):
            v=line.rstrip('\r\n').split('\t');k=v[0];cells=v[1:];require(len(cells)==len(axis) and len(k.split(','))==len(dims) and k not in keys,'row shape/key');keys.add(k);rs=pack(cells)
            for n,x in rs:
                if x not in state_cache:state_cache[x]='missing' if x.strip().split()[0]==':' else 'numeric'
                state=state_cache[x];counts[state]+=n;runs_count[state]+=1
            t.write(j([row,k,rs])+'\n');original.update(('\t'.join(v)+'\n').encode())
    require(len(keys)==q['series'] and all(counts[k]==q['counts'][k] for k in ('numeric','missing')),'census');readback=hashlib.sha256();nrows=0
    with gzip.open(path,'rt',encoding='utf-8',newline='') as f:
        require(json.loads(f.readline())==header,'header readback');readback.update(('\t'.join([','.join(dims)+'\\'+axis_name]+axis)+'\n').encode())
        for line in f:
            row,k,rs=json.loads(line);require(row==nrows+2,'row ordinal');v=unpack(rs,len(axis));readback.update(('\t'.join([k]+v)+'\n').encode());nrows+=1
    require(nrows==len(keys) and readback.digest()==original.digest(),'exact native matrix reconstruction');return {'code':code,'series':nrows,'axis_columns':len(axis),'data_sha256':r['sha256'],'metadata_sha256':s['sha256'],'metadata_archive_sha256':meta_pin,'counts':dict(counts),'runs':dict(runs_count),'matrix_sha256':original.hexdigest(),'readback_sha256':readback.hexdigest(),'output_sha256':digest(path),'output_bytes':path.stat().st_size}

def run(paths,out,selected):
    out.mkdir(parents=True,exist_ok=True);reports=[];seen=set();catalog={}
    for k,p in paths.items():
        require(digest(p)==PINS[k],'archive pin '+k)
        with zipfile.ZipFile(p) as z:
            m=json.loads(z.read('manifest.json'));rs=m['receipts'];require(rs==json.loads(z.read('receipts.json')),'receipts');data={}
            for r in rs.values():
                if r['status']!='OK':continue
                code=r.get('code') or r.get('family','').removeprefix('eurostat_')
                if code not in selected:continue
                if r['kind'] in ('data','tsv'):require(code not in data,'duplicate data receipt');data[code]=r
                elif r['kind']=='structure':require(code not in catalog,'duplicate structure receipt');catalog[code]=(r,z.read(r['path']),PINS[k])
            for code,r in sorted(data.items()):
                require(code not in seen,'duplicate flow');seen.add(code);s,b,mp=catalog[code];q=one(z,r,s,b,code,out,PINS[k],mp);reports.append(q);print('MATRIX_ROUNDTRIP_PASS',code,q['counts'],q['runs'],flush=True)
    require(seen==selected,'flow inventory');report={'status':'NATIVE_MATRIX_ROUNDTRIP_PASS','flows':sorted(reports,key=lambda x:x['code']),'positions':sum(sum(x['counts'].values()) for x in reports),'runs':sum(sum(x['runs'].values()) for x in reports),'sql_server':'NOT_RUN'};(out/'matrix_qa.json').write_bytes((json.dumps(report,indent=2,sort_keys=True)+'\n').encode());print('MATRIX_GATE_PASS',report['positions'],report['runs'],digest(out/'matrix_qa.json'),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();
    for k in ('macro','traffic','delta','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--flows',nargs='+',choices=sorted(CODES));a=p.parse_args();run({k:getattr(a,k) for k in PINS},a.out,set(a.flows) if a.flows else CODES)
