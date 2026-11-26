#!/usr/bin/env python3
"""Independent physical-token cross-check using PDF word coordinates, not derived counts."""
import argparse,collections,json,hashlib,zipfile
from pathlib import Path
import fitz
from profile_unrae import file_hash,HASHES
from legacy_profile import SHA
from unrae_cells import require,parse_num

def main():
 p=argparse.ArgumentParser();p.add_argument('--archives',nargs=4,type=Path,required=True);p.add_argument('--profile-dir',type=Path,required=True);a=p.parse_args();zs=[];pdfs={}
 for path,h in zip(a.archives,(*HASHES,SHA)):
  require(file_hash(path)==h,'archive hash');z=zipfile.ZipFile(path);zs.append(z);m=json.loads(z.read('manifest.json'))
  for r in m['attachments']:
   if r.get('sha256') and r.get('storage')!='base' and r['sha256'] not in pdfs:pdfs[r['sha256']]=(z,r['path'])
 groups=collections.defaultdict(list);counts=collections.Counter();ids=set()
 for kind,path in [('indexed',a.profile_dir/'indexed/monthly_cells_candidate.jsonl'),('legacy',a.profile_dir/'legacy_cells_candidate.jsonl'),('annual',a.profile_dir/'indexed/annual_cells_candidate.jsonl'),('historical',a.profile_dir/'historical_cells_candidate.jsonl')]:
  for l in path.open(encoding='utf8'):
   c=json.loads(l);require(c['cell_id'] not in ids,'cell id duplicate');ids.add(c['cell_id']);counts[kind]+=1;groups[(c['pdf_sha256'],c['page'])].append((kind,c))
 checked=collections.Counter();used=set();pdf_set=set()
 for (sh,page),rr in groups.items():
  z,member=pdfs[sh];b=z.read(member);require(hashlib.sha256(b).hexdigest()==sh,'PDF hash');pdf_set.add(sh)
  with fitz.open(stream=b,filetype='pdf') as d:
   pg=d[page-1];words=collections.Counter((t,tuple(round(v,3) for v in fitz.Rect(x0,y0,x1,y1)*pg.rotation_matrix)) for x0,y0,x1,y1,t,*_ in pg.get_text('words'))
   for kind,c in rr:
    key=(c['original_token'],tuple(c['bbox'])) if c['bbox'] is not None else None;state=c['cell_state']
    if key is None:require(state=='blank' and c['original_token'] is None and c['value'] is None,'blank mismatch');checked['blank_positions']+=1;continue
    require(words[key]==1,'physical token mismatch '+str((kind,c)));loc=(sh,page,key[1]);require(loc not in used,'reused physical token '+str(loc));used.add(loc);val=parse_num(c['original_token']);require((str(val) if val is not None else None)==c['value'],'value mismatch');checked[state]+=1
 require(sum(checked.values())==len(ids),'cell accounting');report={'cells':len(ids),'by_family':dict(counts),'checks':dict(checked),'unique_pdf_snapshots_used':len(pdf_set),'distinct_pdf_pages':len(groups),'physical_word_reuse':0,'nonblank_token_matches':len(used),'scope':'token and coordinate equality, not proof of all-table completeness or semantic label harmonization'};(a.profile_dir/'physical_cell_review.json').write_text(json.dumps(report,indent=2)+'\n');print('PHYSICAL_CELL_PASS',json.dumps(report))
 for z in zs:z.close()
if __name__=='__main__':main()
