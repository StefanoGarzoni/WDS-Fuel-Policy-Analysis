#!/usr/bin/env python3
"""Immutable archive verification and geometric monthly table profiling, not a certified extraction."""
import argparse, collections, csv, hashlib, json, re, zipfile
from pathlib import Path
import fitz
HASHES=('d20d4cb0ffca45762469e94d1a59987786a86c9c564138273e0ae1e2b44ed21f','bfd40abe2be8b8118d98fb11f902680a731cd67e55b4c7791ccb67eacae7820a','3ea06cb934a6eb51250063d4c3fe5643e369c9840611022548388f5d51f57b27')
EMBER='3b118fc2f7c5c9016057d7a7d8b80378c2fc43cbf4ef13a87a4e1b77bf0dcad2'
NAMES={'Battery electric':r'Elettriche \(BEV\)','Plug-in hybrid':r'Ibride elettriche plug-in \(PHEV\+REx\)','Electric vehicle (BEV+PHEV)':r'Totale ECV \(BEV\+PHEV\+REx\)','All drivetrains':r'Totale mercato'}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(b):return hashlib.sha256(b).hexdigest()
def file_hash(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def grouped_lines(pg):
    words=[]
    for x0,y0,x1,y1,t,*_ in pg.get_text('words'):
        r=fitz.Rect(x0,y0,x1,y1)*pg.rotation_matrix
        words.append((r,t))
    groups=[]
    for r,t in sorted(words,key=lambda w:((w[0].y0+w[0].y1)/2,w[0].x0)):
        y=(r.y0+r.y1)/2
        if groups and abs(y-groups[-1][0])<max(.8,r.height*.33):groups[-1][1].append((r,t))
        else:groups.append((y,[(r,t)]))
    return [[{'bbox':[round(v,3) for v in r],'text':t} for r,t in sorted(g,key=lambda w:w[0].x0)] for _,g in groups]
def text_line(line):return ' '.join(w['text'] for w in line)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,required=True);ap.add_argument('--recovery',type=Path,required=True);ap.add_argument('--final',type=Path,required=True);ap.add_argument('--ember',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    require(file_hash(args.ember)==EMBER,'Ember hash mismatch')
    er=collections.defaultdict(dict)
    with args.ember.open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            if r['Area']=='Italy' and r['Date'].startswith('2026-'):er[r['Date'][:7]][r['Drivetrain']]=r
    pdfs={};months=collections.defaultdict(set);manifest_checks=[];pages=0;zs=[]
    for p,h in zip((args.base,args.recovery,args.final),HASHES):
        require(file_hash(p)==h,'archive hash mismatch: '+str(p));z=zipfile.ZipFile(p);zs.append(z);require(z.testzip() is None,'ZIP CRC failure');m=json.loads(z.read('manifest.json'));arts={a['id']:a for a in m.get('articles',[]) if 'id' in a};refs=0
        for a in m.get('indexes',[])+m.get('articles',[])+m['attachments']:
            if 'sha256' not in a:continue
            b=pdfs[a['sha256']][0].read(pdfs[a['sha256']][1]) if a.get('storage')=='base' else z.read(a['path']);require(len(b)==a['bytes'] and digest(b)==a['sha256'],'manifest reference mismatch');refs+=1
        for a in m['attachments']:
            if 'sha256' not in a:continue
            sh=a['sha256'];labels={x for x in a.get('labels',[]) if re.fullmatch(r'20\d\d-\d\d',x)};labels|={arts[i]['month_hint'] for i in a.get('article_ids',[]) if i in arts and arts[i].get('month_hint') and arts[i].get('kind')=='monthly_structure'}
            if sh not in pdfs:
                require(a.get('storage')!='base','missing base PDF');pdfs[sh]=(z,a['path']);
                with fitz.open(stream=z.read(a['path']),filetype='pdf') as d:pages+=len(d)
            for label in labels:months[label].add(sh)
        manifest_checks.append({'archive_sha256':h,'references':refs,'zip_members':len(z.namelist())})
    expected={f'{y}-{m:02}' for y in range(2012,2027) for m in range(1,13) if (2012,12)<=(y,m)<=(2026,10)}
    require(set(months)==expected,'monthly title hints mismatch')
    found=set();scopes=collections.Counter();rotations=collections.Counter();comparisons=[];sums=collections.Counter();candidates=[];issues=[];table_pages=0
    for month in sorted(months):
        for sh in sorted(months[month]):
            z,member=pdfs[sh]
            with fitz.open(stream=z.read(member),filetype='pdf') as d:
                for pg in d:
                    txt=pg.get_text();headings=[l for b in pg.get_text('dict')['blocks'] for l in b.get('lines',[]) if re.fullmatch(r'per\s+alimentazione',''.join(s['text'] for s in l['spans']).strip(),re.I)]
                    if not headings:continue
                    table_pages+=1;found.add(month);scope='ex_rental' if re.search(r'AL NETTO DEL NOLEGGIO',txt,re.I) else 'whole_or_unresolved';scopes[scope]+=1;rotations[str(pg.rotation)]+=1
                    lines=grouped_lines(pg);start=[i for i,l in enumerate(lines) if re.search(r'per\s+alimentazione',text_line(l),re.I)]
                    end=next((i for i in range(start[0]+1,len(lines)) if re.match(r'^totale(?:\s+mercato)?\s+[\d.]',text_line(lines[i]),re.I)),None) if len(start)==1 else None
                    if end is None:issues.append({'month':month,'pdf_sha256':sh,'page':pg.number+1,'issue':'table boundary requires review'})
                    else:candidates.append({'month_hint':month,'pdf_sha256':sh,'page':pg.number+1,'scope_hint':scope,'rotation':pg.rotation,'lines':lines[start[0]:end+1]})
                    if not month.startswith('2026') or scope=='ex_rental':continue
                    t=pg.get_text(sort=True);i=t.lower().index('per alimentazione');j=t.lower().find('per segmento',i);s=t[i:j if j>=0 else i+10000];values={}
                    for name,pattern in NAMES.items():
                        matches=re.findall(r'^\s*'+pattern+r'\s+(\S+[^\n]*)',s,re.I|re.M);require(len(matches)==1,'2026 row ambiguity');v=matches[0].split();require(len(v)==(5 if month.endswith('-01') else 10),'2026 row width');current=int(v[0].replace('.',''));ytd=current if month.endswith('-01') else int(v[3].replace('.',''));e=er[month][name];sums[name]+=current;require(current==int(e['Registrations']) and sums[name]==int(e['Year-to-date registrations']),'Ember comparison mismatch');values[name]={'month':current,'ytd_unrae':ytd,'ytd_ember':int(e['Year-to-date registrations']),'delta':int(e['Year-to-date registrations'])-ytd}
                    comparisons.append({'month':month,'pdf_sha256':sh,'page':pg.number+1,'values':values})
    require(found==expected and len(comparisons)==10,'table or comparison coverage mismatch')
    require(len(pdfs)==207 and pages==3701 and table_pages==276,'frozen corpus census mismatch')
    args.out.mkdir(parents=True,exist_ok=False)
    report={'stage':'S03 document acquisition verified; S04 table profiling only','archive_checks':manifest_checks,'unique_pdfs':len(pdfs),'pdf_pages':pages,'monthly_hints':len(found),'monthly_table_pages':table_pages,'scope_hints':dict(scopes),'page_rotation':dict(rotations),'candidate_table_boundaries':len(candidates),'boundary_review':issues,'ember_2026_monthly_matches':len(comparisons)*4,'ember_sha256':EMBER,'annual_extraction_verified':False,'normalized_cells_verified':False}
    (args.out/'profile.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf8');(args.out/'ember_2026_comparison.json').write_text(json.dumps(comparisons,indent=2,sort_keys=True)+'\n',encoding='utf8')
    with (args.out/'local_monthly_table_candidates.jsonl').open('w',encoding='utf8') as f:
        for c in candidates:f.write(json.dumps(c,ensure_ascii=False)+'\n')
    for z in zs:z.close()
    print('UNRAE_PROFILE_PASS',json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
