#!/usr/bin/env python3
"""Independent R16 source-input replay: exact PDF identity, native tokens and chart image metadata.
Does not execute the canonical normalization or reinterpret printed raster labels.
"""
import argparse,hashlib,json,re,zipfile
from pathlib import Path
import fitz
ARCHIVES={'WDS_UNRAE_CREDIT_MOBILITY_FULL_REVIEW.zip':'944735d0645be224908345097c4990e5ea16457382045c7c3a722ea2422585c8','WDS_UNRAE_CREDIT_OTHER_EDITIONS_RETRY.zip':'7669404b4100ef726eba1e6b869f763c1716dc6b97651bc5ffaf7b48f8011760','WDS_UNRAE_CREDIT_OTHER_EDITIONS_REVIEW.zip':'07b35511d6d23248d8a2d411085aec4c291e936379c2ee1c89a1e94e6e867f39'}
PAGES={'190684e2':(41,{10:47,11:51,12:55,14:63,15:67,20:87,24:101,25:105,27:113,32:133,39:160}), '576a88a7':(41,{10:50,11:54,12:58,14:66,15:70,20:92,24:106,25:110,27:118,32:141,39:167}), '5b4667d1':(41,{}),'99b7bf0e':(41,{10:50,11:54,12:58,14:66,15:70,20:90,24:104,25:108,27:116,32:136,39:162}), 'ad5e47f8':(36,{6:None,7:None,8:None,9:None,18:None,19:None,20:None}), 'fc3b0fe1':(41,{10:45,11:49,22:None,23:None})}
EXPECTED='b0b778ddc3dee3d57b4c77354385c7c3a4c34852cfb9a9dcdeaf1fa9c1a89f87'

def req(ok,msg):
 if not ok: raise ValueError(msg)

def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')).encode('utf-8')
def box(w):return [round(round(float(x),3)*1000) for x in w[:4]]

def run(paths):
 docs={};seen=set()
 for ap in paths:
  data=ap.read_bytes();h=sha(data);req(h in ARCHIVES.values() and h not in seen,'archive hash/census');seen.add(h)
  with zipfile.ZipFile(ap) as z:
   req(z.testzip() is None,'archive CRC');a=json.loads(z.read('acquisition_manifest.json'));rr=[a] if 'records' not in a else a['records']
   for r in rr:
    b=z.read(r['member_path']);digest=sha(b);req(digest==r['sha256'] and len(b)==r['bytes'],'source PDF identity');docs[digest]=b
 req(len(seen)==3 and {h[:8] for h in docs}==set(PAGES) and len(docs)==6,'source census')
 rows=[];nd=vd=nt=0
 for h,b in sorted(docs.items()):
  length,selected=PAGES[h[:8]]
  with fitz.open(stream=b,filetype='pdf') as d:
   req(len(d)==length,'page count')
   for p,xref in sorted(selected.items()):
    page=d[p-1]
    if xref is None:
     tokens=[[w[4],box(w),list(w[5:])] for w in page.get_text('words') if re.fullmatch(r'[+-]?\d+[.,]\d+%?',w[4])];rows.append([h,p,'native',tokens]);nd+=1;nt+=len(tokens)
    else:
     ims=[i for i in page.get_image_info(xrefs=True) if i['xref']!=17];req(len(ims)==1 and ims[0]['xref']==xref,'chart image census');i=ims[0];rows.append([h,p,'visual',[xref,i['digest'].hex(),i['width'],i['height'],box(i['bbox'])]]);vd+=1
 digest=sha(canon(rows));req(digest==EXPECTED,'source replay mismatch');req((len(rows),nd,vd)==(44,9,35),'chart count')
 return dict(source_pdf_count=len(docs),pages=sum(v[0] for v in PAGES.values()),native_pages=nd,raster_pages=vd,all_native_tokens_including_axis=nt,chart_input_sha256=digest,pymupdf=fitz.VersionBind)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('archives',nargs=3,type=Path);a=p.parse_args();r1=run(a.archives);r2=run(a.archives);req(r1==r2,'replay mismatch');print('R16_SOURCE_INPUT_REPLAY_PASS',json.dumps(r1,sort_keys=True),'replays=2')
