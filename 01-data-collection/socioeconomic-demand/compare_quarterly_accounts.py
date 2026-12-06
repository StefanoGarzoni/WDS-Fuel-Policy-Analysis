#!/usr/bin/env python3
"""Frozen-source comparison of quarterly accounts; no inferred equivalence."""
import argparse, collections, hashlib, json, zipfile
from decimal import Decimal
from pathlib import Path
from lxml import etree as E
PIN='66f1dc57fd9988c90fd2c2f34ff7da42a4429ca245223ae4452f8f90815f0b47'
FLOWS=('163_156_DF_DCCN_SQCQ_1','163_184_DF_DCCN_PILQ_1')
def require(ok,msg):
    if not ok: raise ValueError(msg)
def tag(e):return e.tag.rsplit('}',1)[-1]
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def attrs(e):
    pairs=[(v.get('id'),v.get('value')) for a in e.iterchildren('{*}Attributes') for v in a.iterchildren('{*}Value')];require(len(dict(pairs))==len(pairs),'duplicate attribute');return tuple(sorted(pairs))
def read(z,m,rs,fid):
    c=m['completed'][fid];r=rs[c['data_sha256']];d=rs[c['structure_sha256']];data=z.read(r['path']);structure=z.read(d['path']);require(sha(data)==r['sha256'] and sha(structure)==d['sha256'],'raw SHA')
    root=E.fromstring(structure);ds=[e for e in root.iter('{*}DataStructure') if [e.get(k) for k in ('agencyID','id','version')]==m['official_flows'][fid]['dsd']];require(len(ds)==1,'DSD');refs={}
    for e in ds[0].iter('{*}Dimension'):
        if not e.get('id'):continue
        rr=[v for v in e.iter('{*}Ref') if v.get('class')=='Codelist'];require(len(rr)==1,'enum');refs[e.get('id')]=tuple(rr[0].get(k) for k in ('agencyID','id','version'))
    labels={}
    for cl in root.iter('{*}Codelist'):
        if tuple(cl.get(k) for k in ('agencyID','id','version'))==refs['DATA_TYPE_AGGR']:
            labels={e.get('id'):tuple(sorted((v.get('{http://www.w3.org/XML/1998/namespace}lang'), ' '.join((v.text or '').split())) for v in e.iterchildren('{*}Name'))) for e in cl.iterchildren('{*}Code')}
    require(labels,'measure codelist');out={};x=E.fromstring(data);require(any(v.get('id')==fid and v.get('agencyID')=='IT1' for v in x.find('.//{*}Header').iter('{*}Ref')),'data identity')
    for s in x.iter('{*}Series'):
        pairs=tuple(sorted((v.get('id'),v.get('value')) for v in s.find('{*}SeriesKey')));require(len(dict(pairs))==len(pairs) and set(dict(pairs))==set(refs),'series dims');a=attrs(s)
        for o in s.iterchildren('{*}Obs'):
            k=(pairs,o.find('{*}ObsDimension').get('value'));v=o.find('{*}ObsValue');require(k not in out,'native duplicate');out[k]=(None if v is None else v.get('value'),a,attrs(o))
    require(len(out)==c['profile']['observations'],'profile count');return out,refs,labels

def audit(p):
    require(digest(p)==PIN,'archive pin')
    with zipfile.ZipFile(p) as z:
        m=json.loads(z.read('manifest.json'));rs={r['sha256']:r for r in m['receipts'].values() if r['status']=='OK'};a,ra,la=read(z,m,rs,FLOWS[0]);b,rb,lb=read(z,m,rs,FLOWS[1])
    require(set(ra)==set(rb) and all(ra[k]==rb[k] for k in ra if k!='DATA_TYPE_AGGR'),'other dimension codelists differ')
    common=a.keys()&b.keys();by=collections.defaultdict(collections.Counter);examples=[];same_labels={};payload_differences=collections.Counter()
    for k in sorted(common):
        code=dict(k[0])['DATA_TYPE_AGGR'];x,y=a[k],b[k];q=by[code];q['common']+=1;same_labels[code]={'resources_uses':dict(la[code]),'gdp':dict(lb[code]),'labels_exact':la[code]==lb[code]}
        if x==y:q['exact_payload']+=1
        else:
            if x[0]!=y[0]:payload_differences['original_token']+=1
            for i,scope in ((1,'series'),(2,'observation')):
                u,w=map(dict,(x[i],y[i]))
                for name in u.keys()|w.keys():
                    if u.get(name)!=w.get(name):payload_differences[scope+':'+name]+=1
        vx,vy=x[0],y[0];same_semantics=all(dict(x[1]).get(i)==dict(y[1]).get(i) for i in ('UNIT_MEAS','UNIT_MULT','BASE_PER'))
        if not same_semantics:q['unit_base_difference']+=1
        if vx in (None,'') and vy in (None,''):q['both_missing']+=1
        elif vx in (None,'') or vy in (None,''):q['one_missing']+=1
        elif Decimal(vx)==Decimal(vy):q['equal_numeric']+=1
        else:q['different_numeric']+=1
        if x!=y and len(examples)<8:examples.append({'series':dict(k[0]),'period':k[1],'resources_uses':x,'gdp':y})
    return {'status':'DIAGNOSTIC_NO_AUTOMATIC_MERGE','archive_sha256':PIN,'flow_positions':dict(zip(FLOWS,[len(a),len(b)])),'common_native_code_period_keys':len(common),'resources_uses_only':len(a.keys()-b.keys()),'gdp_only':len(b.keys()-a.keys()),'measure_codelists':[ra['DATA_TYPE_AGGR'],rb['DATA_TYPE_AGGR']],'measure_labels':same_labels,'per_measure':{k:dict(v) for k,v in by.items()},'totals':dict(sum(by.values(),collections.Counter())),'payload_differences':dict(payload_differences),'examples_not_exact':examples}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();q=audit(a.base);a.out.write_bytes((json.dumps(q,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode());print(q['totals'],q['common_native_code_period_keys'],q['resources_uses_only'],q['gdp_only'],digest(a.out))
