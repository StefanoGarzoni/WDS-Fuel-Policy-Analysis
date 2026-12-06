#!/usr/bin/env python3
"""Compare frozen and refreshed Eurostat oil matrices, with exact native-cell lineage."""
import argparse, collections, csv, gzip, hashlib, io, json, re, subprocess, tempfile, zipfile
from decimal import Decimal
from pathlib import Path
PIN='55843ef4d00d3be7fcb720bb1310bcef2b7675441900a55ba037956da0a74ff1'
OLD_COMMIT='5d3ad237ba8512bc58aff7f2bdccb1c10411a779'
SPEC={
 'nrg_stk_oilm':('8dac7006fe8b52946dafe1dc94822949d01b7d2ac5d6b131b42b47ac5e419e19','004ee067af7519f7b34a46b79c6f83d7ec2c4d3fb0e8fb09bbb2be261ecfbacc',('freq','stk_flow','siec','unit','geo'),7934613,7972528,2920791,2882876),
 'nrg_ti_oilm':('c517110aa35957707b66b714f24ffc138976099938bc2c425a8d731e030adf41','4ad8a67ebd8a65689d0f9087c6f72adfcddaef7ab9b29840998e88c42ce9d594',('freq','siec','partner','unit','geo'),24385642,24498556,22435004,22322090)}
TOKEN=re.compile(rb'(:|[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)(?:\s+([^\s]+(?:\s+[^\s]+)*))?\Z')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(raw,dims):
    rows={};counts=collections.Counter();cache={}
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:
        h=f.readline().rstrip(b'\r\n').split(b'\t');names,sep,axis=h[0].partition(b'\\');periods=[v.strip() for v in h[1:]]
        require(sep and axis.upper()==b'TIME_PERIOD' and tuple(names.decode().split(','))==dims and periods and len(set(periods))==len(periods),'axis/dims');require(all(re.fullmatch(rb'\d{4}-(0[1-9]|1[0-2])',v) for v in periods),'month')
        for line_no,line in enumerate(f,2):
            k,sep,row=line.rstrip(b'\r\n').partition(b'\t');parts=k.split(b',');require(sep and len(parts)==len(dims) and all(parts) and parts[0]==b'M' and parts[dims.index('unit')]==b'THS_T' and k not in rows,'series');cells=row.split(b'\t');require(len(cells)==len(periods),'width');rows[k]=(line_no,row)
            for v,n in collections.Counter(cells).items():
                if v not in cache:
                    m=TOKEN.fullmatch(v.strip());require(m is not None,'bad cell');cache[v]=('missing' if m[1]==b':' else 'numeric',m[1],m[2] or b'')
                counts[cache[v][0]]+=n
    return periods,rows,counts,cache

def compare(old,new,dims,emit=None):
    op,orr,oc,ot=read(old,dims);np,nrr,nc,nt=read(new,dims);p=sorted(set(op)|set(np));oi={t:i for i,t in enumerate(op)};ni={t:i for i,t in enumerate(np)};stats=collections.Counter();by_geo=collections.defaultdict(collections.Counter)
    for key in sorted(orr.keys()|nrr.keys()):
        o=orr.get(key);n=nrr.get(key);geo=key.split(b',')[dims.index('geo')].decode()
        if o and n and op==np and o[1]==n[1]:stats['identical_raw_cell']+=len(p);continue
        ov=o[1].split(b'\t') if o else [];nv=n[1].split(b'\t') if n else []
        for t in p:
            a=ov[oi[t]] if o and t in oi else None;b=nv[ni[t]] if n and t in ni else None
            if a is None and b is None:continue
            if a==b:stats['identical_raw_cell']+=1;continue
            x=ot[a] if a is not None else ('absent',None,None);y=nt[b] if b is not None else ('absent',None,None)
            if x==y:kind='whitespace_only'
            elif x[0]!=y[0]:kind=x[0]+'_to_'+y[0]
            elif x[0]=='missing':kind='missing_flag_change'
            elif Decimal(x[1].decode())!=Decimal(y[1].decode()):kind='numeric_value_change'
            elif x[2]!=y[2]:kind='numeric_flag_change'
            else:kind='numeric_token_change'
            stats[kind]+=1;by_geo[geo][kind]+=1
            if emit:emit([key.decode(),t.decode(),kind,o[0] if o and t in oi else '',n[0] if n and t in ni else '',a.decode() if a is not None else '',b.decode() if b is not None else ''])
    oldn=oc['numeric'];newn=nc['numeric'];delta=sum(v for k,v in stats.items() if k.endswith('_to_numeric'))-sum(v for k,v in stats.items() if k.startswith('numeric_to_'));require(newn-oldn==delta,'numeric transition reconciliation');require(sum(stats.values())==len(orr)*len(op)+len(nrr)*len(np)-len(orr.keys()&nrr.keys())*len(set(op)&set(np)),'position reconciliation')
    return dict(old_counts=dict(oc),new_counts=dict(nc),old_series=len(orr),new_series=len(nrr),common_series=len(orr.keys()&nrr.keys()),old_periods=[v.decode() for v in op],new_periods=[v.decode() for v in np],changes=dict(stats),numeric_net_delta=delta,by_geo={k:dict(v) for k,v in by_geo.items()})

def selftest():
    dims=SPEC['nrg_stk_oilm'][2];h=b'freq,stk_flow,siec,unit,geo\\TIME_PERIOD\t2020-01\t2020-02\t2020-03\n';a=b'M,S,P,THS_T,IT\t0\t: @C\t1 p\n';b=b'M,S,P,THS_T,DE\t2\t3\t: \n';c=b'M,S,P,THS_T,FR\t: \t4\t5\n';x=gzip.compress(h+a+b);y=gzip.compress(h+c+a.replace(b'0\t: @C\t1 p',b'0.0\t2\t1') );q=compare(x,y,dims);require(q['numeric_net_delta']==1 and q['changes']=={'numeric_to_absent':2,'missing_to_absent':1,'absent_to_missing':1,'absent_to_numeric':2,'numeric_token_change':1,'missing_to_numeric':1,'numeric_flag_change':1},str(q['changes']));require(compare(x,x,dims)['changes']=={'identical_raw_cell':6},'self comparison');print('OIL_DIFF_SELF_TEST_PASS')
    reordered=b'freq,stk_flow,siec,unit,geo\\TIME_PERIOD\t2020-03\t2020-02\t2020-01\t2020-04\n';q=compare(gzip.compress(h+a),gzip.compress(reordered+b'M,S,P,THS_T,IT\t2 p\t: p\t 0 \t4\n'),dims);require(q['changes']=={'whitespace_only':1,'missing_flag_change':1,'numeric_value_change':1,'absent_to_numeric':1} and q['numeric_net_delta']==1,str(q));print('OIL_PERIOD_ALIGNMENT_SELF_TEST_PASS')

def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path);p.add_argument('--archive',type=Path);p.add_argument('--out',type=Path);p.add_argument('--self-test',action='store_true');p.add_argument('--check-current',action='store_true');a=p.parse_args()
    if a.self_test:selftest();return
    require(a.archive and a.out and (a.repo or a.check_current),'required args');require(digest(a.archive)==PIN,'refresh archive pin');a.out.mkdir(parents=True,exist_ok=True);results={}
    with zipfile.ZipFile(a.archive) as z:
        m=json.loads(z.read('manifest.json'))
        for code,(oldpin,newpin,dims,oldn,newn,oldm,newm) in SPEC.items():
            r=m['receipts'][code+':data'];new=z.read(r['path']);require(sha(new)==newpin==r['sha256'],'refresh pin');old=new if a.check_current else subprocess.check_output(['git','-C',str(a.repo),'cat-file','blob',OLD_COMMIT+':01-data-collection/fuel-market/oil-imports-stocks/raw/eurostat_'+code+'_2026-11-22.tsv.gz']);require(sha(old)==(newpin if a.check_current else oldpin),'frozen pin');f=a.out/(code+'_changes.csv.gz')
            with f.open('wb') as raw, gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as g,io.TextIOWrapper(g,encoding='utf-8',newline='') as t:
                w=csv.writer(t,lineterminator='\n');w.writerow(['native_series','period','change_kind','old_tsv_row','new_tsv_row','old_cell','new_cell']);q=compare(old,new,dims,w.writerow)
            require(q['new_counts']=={'numeric':newn,'missing':newm} and q['old_counts']=={'numeric':newn if a.check_current else oldn,'missing':newm if a.check_current else oldm},'certified census');q.update(old_sha256=sha(old),new_sha256=sha(new),changes_sha256=digest(f));results[code]=q;print('OIL_MATRIX_PASS',code,q['changes'],flush=True)
    (a.out/'oil_revision_qa.json').write_bytes((json.dumps(dict(status='CURRENT_SELF_COMPARE_ONLY' if a.check_current else 'OIL_REVISION_AUDIT_PASS_REVIEW_PENDING',archive_sha256=PIN,results=results),sort_keys=True,indent=2)+'\n').encode());print('AUDIT_COMPLETE',flush=True)
if __name__=='__main__':main()
