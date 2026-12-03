#!/usr/bin/env python3
"""Build a self-contained licensed SISEN archive, excluding third-party publications."""
import argparse,collections,hashlib,json,zipfile
from pathlib import Path
R3='d36b46e47f66619f893c2e9f4ccd3147c292f65ee0005f292e983153e3c9caab'
R4='abeed3cb1a15000ce21b0729320a39fe269fa4650e4b813afc7b665f0d3abe55'
SOURCE='SOCIOECONOMIC_DEMAND__FUEL_CONSUMPTION'
def sha(b):return hashlib.sha256(b).hexdigest()
def js(x):return (json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode('utf-8')
def pinned(p,h):
    if sha(p.read_bytes())!=h:raise ValueError('input SHA mismatch')
    z=zipfile.ZipFile(p)
    if z.testzip() is not None:raise ValueError('input CRC')
    return z

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--r3',type=Path,required=True);ap.add_argument('--r4',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    if a.out.exists():raise FileExistsError(a.out)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with pinned(a.r3,R3) as z,pinned(a.r4,R4) as q:
        m=json.loads(z.read('manifest.json'));n=json.loads(q.read('manifest.json'));p=json.loads(q.read('profiles.json'));members={};objects={};receipts={};occurrences=list(m['occurrences']);external=[]
        for archive,rs in [(z,m['receipts']),(q,n['new_receipts'])]:
            for u,v in rs.items():
                b=archive.read(v['path']);h=sha(b);assert v['status']=='OK' and h==v['sha256'] and len(b)==v['size_bytes']
                if v.get('family','').startswith('historical_'):
                    external.append({'url':u,**v,'disposition':'external publication; full bytes/text excluded pending redistribution-rights review'});continue
                assert u.startswith('https://sisen.mase.gov.it/')
                path=f'raw/objects/{h}.{v["format"]}'
                if path in members:assert members[path]==b
                else:members[path]=b
                objects[h]={'path':path,'sha256':h,'format':v['format'],'size_bytes':len(b)}
                receipts[u]={**v,'path':path}
                if archive is q:occurrences.append({'url':u,**v})
        assert len(receipts)==715 and len(objects)==712 and len(external)==3 and {x['url'] for x in occurrences}==set(receipts)
        indexes=[]
        for x in m['indexes']:
            b=z.read(x['path']);assert sha(b)==x['sha256'];path='source_indexes/'+x['path'];members[path]=b;indexes.append({**x,'path':path})
        references=[]
        for x in n['references']:
            b=q.read(x['path']);assert sha(b)==x['sha256'];members[x['path']]=b;references.append(x)
        native=q.read('native_rows.jsonl');assert sha(native)==n['native_rows_sha256'];lines=[];counts=collections.Counter();rowcounts=collections.Counter()
        for l in native.splitlines(keepends=True):
            h,i,s,j,c=json.loads(l)
            if h in objects:lines.append(l);counts[h]+=len(c);rowcounts[h]+=1
        profiles=[v for v in p if v['sha256'] in objects]
        for v in profiles:assert v['status']=='OK' and counts[v['sha256']]==v['positions'] and rowcounts[v['sha256']]==v['rows']
        assert len(profiles)==len(counts)==712
        members['native_rows.jsonl']=b''.join(lines);members['profiles.json']=js(profiles)
        manifest={'source_id':SOURCE,'r3_sha256':R3,'r4_sha256':R4,'objects':objects,'receipts':receipts,'occurrences':occurrences,'indexes':indexes,'references':references,'external_exclusions':external,'native_positions':sum(counts.values()),'native_rows':sum(rowcounts.values()),'native_rows_sha256':sha(members['native_rows.jsonl']),'attribution':'Ministero dell’ambiente e della sicurezza energetica - Direzione generale fonti energetiche e titoli abilitativi; SISEN general CC-BY 4.0 unless otherwise indicated, open data IODL 2.0; third-party rights exceptions retained','member_sha256':{k:sha(v) for k,v in sorted(members.items())}}
        members['manifest.json']=js(manifest)
    with zipfile.ZipFile(a.out,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as out:
        for k,v in sorted(members.items()):
            info=zipfile.ZipInfo(k,(2026,12,3,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.create_system=0;out.writestr(info,v,compresslevel=3)
    with zipfile.ZipFile(a.out) as z:
        assert z.testzip() is None and set(z.namelist())==set(members)
        for k,v in manifest['member_sha256'].items():assert sha(z.read(k))==v
    print(json.dumps({'objects':len(objects),'urls':len(receipts),'external_exclusions':len(external),'native_positions':manifest['native_positions'],'native_rows':manifest['native_rows'],'archive_sha256':sha(a.out.read_bytes()),'size_bytes':a.out.stat().st_size},sort_keys=True))
if __name__=='__main__':main()
