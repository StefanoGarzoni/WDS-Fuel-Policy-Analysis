import zipfile,json,collections,xml.etree.ElementTree as ET,hashlib,argparse
from pathlib import Path
a=argparse.ArgumentParser();a.add_argument('--archive',type=Path,required=True);a.add_argument('--out',type=Path,required=True);args=a.parse_args();p=args.archive
with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b'
tag=lambda x:x.tag.split('}')[-1]
def attrs(x):return tuple(sorted((v.get('id'),v.get('value')) for a in x if tag(a)=='Attributes' for v in a if tag(v)=='Value'))
with zipfile.ZipFile(p) as z:
 rs=json.loads(z.read('manifest.json'))['receipts'];d={};repeat=0;conflict=set();equal=0;summary=[];sample=[]
 for r in sorted(rs.values(),key=lambda x:x['family']):
  if r['status']!='OK' or r['kind']!='sdmx':continue
  q=r['profile'];n=0;keys=set();fr=collections.Counter();series_count=0;miss=0;dates=set()
  with z.open(r['path']) as f:
   for _,e in ET.iterparse(f,events=('end',)):
    if tag(e)!='Series':continue
    sk=tuple(sorted((v.get('id'),v.get('value')) for k in e if tag(k)=='SeriesKey' for v in k if tag(v)=='Value'));assert len(sk)==11 and sk not in keys;keys.add(sk);series_count+=1;sa=attrs(e);ts=set()
    for o in e:
     if tag(o)!='Obs':continue
     t=next(v.get('value') for v in o if tag(v)=='ObsDimension'); vv=[v.get('value') for v in o if tag(v)=='ObsValue'];assert t not in ts and len(vv)<=1;ts.add(t);v=vv[0] if vv else None;miss+=v in (None,'');n+=1;dates.add(t);fr[dict(sk)['FREQ']]+=1;key=(sk,t);val=(v,sa,attrs(o))
     if key in d:
      repeat+=1
      if d[key]==val:equal+=1
      else:
       conflict.add(key)
       if len(sample)<4:sample.append((key,d[key],val))
     else:d[key]=val
    e.clear()
  assert (n,series_count,miss)==(q['positions'],q['series'],q['missing_value_positions']);summary.append(dict(family=r['family'],positions=n,series=series_count,missing=miss,freq=dict(fr),first=min(dates),last=max(dates),sha256=r['sha256']))
 result=dict(archive_sha256='629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b',flows=summary,unique_native_keys=len(d),repeat_positions=repeat,equal_to_first=equal,conflicting_keys=len(conflict),examples=sample)
 args.out.write_bytes((json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode());print('ISTAT_NATIVE_AUDIT_PASS',len(d),repeat,equal,len(conflict))
