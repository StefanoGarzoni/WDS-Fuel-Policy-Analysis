#!/usr/bin/env python3
"""Frozen legacy archive, exact geometric cells, year-order aware."""
import argparse,collections,json,re,zipfile,hashlib
from pathlib import Path
import fitz
from profile_unrae import grouped_lines,text_line,file_hash
from unrae_cells import parse_num,NUM,DASH,require,D
SHA='0d4387846b6626b156b13946c4c2a2015ddd6f6e479c2a00bc2e9d47f1c33ca1'
MONTHS='gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split()
ABBR='gen feb mar apr mag giu lug ago set ott nov dic'.split()
def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();require(file_hash(a.archive)==SHA,'archive hash');a.out.mkdir(parents=True,exist_ok=True)
 stats=collections.Counter();checks=collections.Counter();issues=[];cells=[];reports=[];observed=set()
 with zipfile.ZipFile(a.archive) as z:
  require(z.testzip() is None,'CRC');m=json.loads(z.read('manifest.json'));require(len(m['attachments'])==14,'census');require(len(m['attempts'])==83,'attempt count')
  for r in m['attachments']:
   b=z.read(r['path']);sh=r['sha256'];require(hashlib.sha256(b).hexdigest()==sh and len(b)==r['bytes'],'member mismatch');month=r['month_hint'];year=int(month[:4]);mon=int(month[-2:]);d=fitz.open(stream=b,filetype='pdf');require(len(d)==1,'legacy page count');pg=d[0];lines=grouped_lines(pg);ls=list(map(text_line,lines));heading=ls[1];require(MONTHS[mon-1].upper()+' '+str(year) in heading,'printed report month mismatch');start=next(i for i,t in enumerate(ls) if t.lower().startswith('per alimentazione'));end=next(i for i in range(start+1,len(ls)) if re.match(r'^totale\s+\d',ls[i],re.I));header=ls[start];years=list(dict.fromkeys(map(int,re.findall(r'(?<!\d)20\d\d(?!\d)',header))));require(set(years)=={year,year-1},'header years');cur=years.index(year);prior=1-cur;require(re.search(ABBR[mon-1]+r'\s+'+str(year),header,re.I),'header month');metrics=['monthly_count','monthly_count','monthly_change_pct','ytd_count','ytd_count','ytd_change_pct','monthly_share_pct','monthly_share_pct','ytd_share_pct','ytd_share_pct'];ys=[*years,year,*years,year,*years,*years];rows=[]
   for ri,line in enumerate(lines[start+1:end+1],1):
    require(len(line)==11 and all(NUM.fullmatch(w['text']) for w in line[1:]),'legacy row width '+str((month,line)));label=line[0]['text'];vals=[parse_num(w['text']) for w in line[1:]];rows.append((label,vals));stats['rows']+=1
    for j,w in enumerate(line[1:]):
     token=w['text'];val=vals[j];state='dash' if token in DASH else 'source_error' if token=='#DIV/0!' else 'numeric';stats[state]+=1;require(val is None or not metrics[j].endswith('_count') or val>=0 and val==val.to_integral_value(),'count');cells.append({'cell_id':hashlib.sha256(json.dumps([sh,1,ri,j+1],separators=(',',':')).encode()).hexdigest(),'pdf_sha256':sh,'page':1,'report_month_hint':month,'scope_hint':'legacy_printed_market','row':ri,'column':j+1,'label':label,'role':'market_total' if label.lower()=='totale' else 'category','parent':None,'metric':metrics[j],'year':str(ys[j]),'comparison_year':str(year-1) if 'change' in metrics[j] else None,'original_token':token,'value':str(val) if val is not None else None,'cell_state':state,'bbox':w['bbox']})
   total=rows[-1][1];require(rows[-1][0].lower()=='totale','market total');
   for j in (0,1,3,4):
    vals=[v[j] for _,v in rows[:-1]];checks['market_total_complete' if all(v is not None for v in vals) else 'market_total_partial']+=1;delta=sum(v for v in vals if v is not None)-total[j]
    if delta:issues.append({'type':'market_total_residual','month':month,'pdf_sha256':sh,'column':j+1,'delta':str(delta)})
   for label,v in rows:
    for c,s in ((0,6),(1,7),(3,8),(4,9)):
     if v[c] is None or v[s] is None or not total[c]:continue
     checks['share']+=1;delta=abs(v[c]*100/total[c]-v[s]);bound=D(5).scaleb(v[s].as_tuple().exponent-1)
     if delta>bound:issues.append({'type':'share_rounding','month':month,'pdf_sha256':sh,'label':label,'column':s+1,'delta':str(delta),'bound':str(bound)})
    for offset,ch in ((0,2),(3,5)):
     c=cur+offset;pr=prior+offset
     if v[c] is None or v[ch] is None or not v[pr]:continue
     checks['change_pct']+=1;delta=abs((v[c]/v[pr]-1)*100-v[ch]);bound=D(5).scaleb(v[ch].as_tuple().exponent-1)
     if delta>bound:issues.append({'type':'change_rounding','month':month,'pdf_sha256':sh,'label':label,'column':ch+1,'delta':str(delta),'bound':str(bound)})
   observed.update(f'{y}-{mon:02d}' for y in years);reports.append({'month':month,'sha256':sh,'printed_heading':heading,'year_order':years,'url':r['url'],'rows':len(rows)})
 require(len({c['cell_id'] for c in cells})==len(cells),'duplicates');qa={'archive_sha256':SHA,'reports':reports,'stats':dict(stats),'checks':dict(checks),'exception_counts':dict(collections.Counter(x['type'] for x in issues)),'exceptions':issues,'observed_months_current_and_comparison':sorted(observed),'missing_publication_hints':sorted({x['month_hint'] for x in m['attempts']}-{x['month'] for x in reports})};(a.out/'legacy_cells_qa.json').write_text(json.dumps(qa,indent=2)+'\n');(a.out/'legacy_cells_candidate.jsonl').write_text(''.join(json.dumps(c,ensure_ascii=False)+'\n' for c in cells),encoding='utf8');print('LEGACY_PROFILE',len(cells),stats,checks,qa['exception_counts'],len(observed),len(qa['missing_publication_hints']));print('TOTAL ISSUES',[x for x in issues if x['type']=='market_total_residual'])
if __name__=='__main__':main()
