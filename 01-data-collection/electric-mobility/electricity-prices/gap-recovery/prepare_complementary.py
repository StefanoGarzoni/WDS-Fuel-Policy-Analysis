"""Frozen Eurostat complementary sources: exact rectangular cells, no imputation."""
import argparse, csv, gzip, hashlib, io, json, re, zipfile
from collections import Counter
from decimal import Decimal
from pathlib import Path

PACKAGE='13f15cce7628eb8a912730055a0d7bd684fd3a9765501834d06d5b1a78ec063d'
SPECS={
 'nrg_pc_205':('cf234afbcd75af473ddca034fa6397e55a43a7e9510c633901195f7b69ce2ee7','freq,siec,nrg_cons,unit,tax,currency,geo',3729,77,95895,191238,0,534),
 'nrg_pc_204_c':('2aad16511efad1b82fb56e6e055683e5c575bc8178816dbde20a9643fc563ade','freq,nrg_cons,nrg_prc,currency,geo',12704,9,65486,48850,1479,27103),
 'nrg_pc_205_c':('df096b6c6c1b16291599298633bd11761a0270e9b2d5c26fa7a9e87690dad24b','freq,nrg_prc,nrg_cons,currency,geo',17046,9,78997,74417,755,31389),
}
FLAGS={'','e','p','d','n','u','@C'}
def req(ok,msg):
 if not ok: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def parse(code,b):
 pin,header,ns,np,nn,nm,neg,zero=SPECS[code];req(sha(b)==pin,'source hash '+code)
 raw=gzip.decompress(b);lines=raw.decode('utf-8-sig').splitlines();h=lines[0].split('\t');req(h[0]==header+'\\TIME_PERIOD','dimensions '+code)
 dims=header.split(',');periods=[x.strip() for x in h[1:]];req(len(periods)==len(set(periods))==np and periods==sorted(periods),'periods')
 counts=Counter();flags=Counter();keys=set();o=io.StringIO(newline='');w=csv.writer(o,lineterminator='\n');w.writerow(['dataset_code','source_snapshot_sha256',*dims,'period','original_cell','flag','value','source_row','source_column'])
 for i,l in enumerate(lines[1:],2):
  k,*cells=l.split('\t');d=k.split(',');req(k not in keys and len(d)==len(dims) and len(cells)==np,'series shape');keys.add(k)
  for j,(t,c) in enumerate(zip(periods,cells),2):
   req(re.fullmatch(r'\d{4}-S[12]' if code=='nrg_pc_205' else r'\d{4}',t) is not None,'period')
   v,*f=c.split();flag=' '.join(f);req(flag in FLAGS and re.fullmatch(r':|-?\d+(?:\.\d{1,4})?',v) is not None,'cell syntax');flags[flag]+=1
   if v==':':counts['missing']+=1;value=''
   else:
    n=Decimal(v);req(abs(n)<10**15,'decimal domain');counts['numeric']+=1;counts['negative']+=n<0;counts['zero']+=n==0;value=v
   w.writerow([code,pin,*d,t,c,flag,value,i,j])
 req((len(keys),counts['numeric'],counts['missing'],counts['negative'],counts['zero'])==(ns,nn,nm,neg,zero),'frozen census '+code)
 data=o.getvalue().encode('utf-8');buf=io.BytesIO()
 with gzip.GzipFile(fileobj=buf,mode='wb',mtime=0,filename='') as gz:gz.write(data)
 return buf.getvalue(),dict(series=ns,periods=periods,cells=ns*np,numeric=nn,missing=nm,negative=neg,zero=zero,flags=dict(sorted(flags.items())),source_sha256=pin,source_decoded_sha256=sha(raw),csv_sha256=sha(data))
def build(package,out):
 req(sha(package.read_bytes())==PACKAGE,'package pin');out.mkdir(parents=True,exist_ok=False);qa={}
 with zipfile.ZipFile(package) as z:
  req(z.testzip() is None,'ZIP CRC');manifest=json.loads(z.read('manifest.json'));records={r['label']:r for r in manifest['requests']};req(len(records)==7,'request census')
  for r in records.values():
   if 'path' in r:
    b=z.read(r['path']);req(len(b)==r['bytes'] and sha(b)==r['sha256'],'object hash')
  for code,(pin,*_) in SPECS.items():
   r=records[code];req(r['sha256']==pin and r['status']=='retrieved','manifest source');b=z.read(r['path']);data,report=parse(code,b);(out/(code+'.csv.gz')).write_bytes(data);qa[code]=report
 (out/'complementary_qa.json').write_bytes((json.dumps(qa,sort_keys=True,indent=2)+'\n').encode());return qa
def main():
 p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();q=build(a.package,a.out);print('ELECTRICITY_COMPLEMENTARY_NORMALIZATION_PASS',json.dumps({k:{'cells':v['cells'],'numeric':v['numeric'],'csv_sha256':v['csv_sha256']} for k,v in q.items()},sort_keys=True))
if __name__=='__main__':main()
