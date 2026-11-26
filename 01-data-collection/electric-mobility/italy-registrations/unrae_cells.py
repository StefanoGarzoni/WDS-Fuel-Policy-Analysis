import json,re,collections,decimal,hashlib,csv
from pathlib import Path
D=decimal.Decimal
NUM=re.compile(r'^(?:[+-]?\d[\d.,]*|--?|–|—|#DIV/0!)$')
DASH={'-','--','–','—'}
COUNTS_5=(0,1);COUNTS_10=(0,1,3,4)

def require(ok,msg):
    if not ok:raise ValueError(msg)
def parse_num(token):
    if token is None or token in DASH or token=='#DIV/0!':return None
    require(re.fullmatch(r'[+-]?(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d+)?',token),'bad number: '+token)
    return D(token.replace('.','').replace(',','.'))
def extract(candidates):
    cells=[];stats=collections.Counter();checks=collections.Counter();exceptions=[];scopes=collections.Counter();comp=collections.Counter();labels=collections.Counter()
    for a in candidates:
        ls=[' '.join(w['text'] for w in l) for l in a['lines']];idx=next(i for i,l in enumerate(ls) if re.match(r'^(Diesel|Benzina)\s',l,re.I));n=5 if a['month_hint'].endswith('-01') else 10
        years=list(dict.fromkeys(re.findall(r'(?<!\d)20\d\d(?!\d)',' '.join(ls[:idx]))));require(len(years)==2 and years[0]==a['month_hint'][:4],'year header')
        comp[tuple(years)]+=1;scopes[a['scope_hint']]+=1
        anchor=[w['bbox'][2] for w in a['lines'][idx][-n:]];mind=min(y-x for x,y in zip(anchor,anchor[1:]));labelcut=anchor[0]-mind*.7;table=[]
        metrics=['monthly_count','monthly_count','monthly_change_pct','monthly_share_pct','monthly_share_pct'] if n==5 else ['monthly_count','monthly_count','monthly_change_pct','ytd_count','ytd_count','ytd_change_pct','monthly_share_pct','monthly_share_pct','ytd_share_pct','ytd_share_pct']
        year_order=[years[0],years[1],years[0],years[0],years[1]] if n==5 else [years[0],years[1],years[0],years[0],years[1],years[0],years[0],years[1],years[0],years[1]]
        parent=None
        for ri,l in enumerate(a['lines'][idx:],1):
            label=' '.join(w['text'] for w in l if w['bbox'][2]<labelcut);tokens=[w for w in l if w['bbox'][2]>=labelcut];require(label,'empty row label');require(all(NUM.fullmatch(w['text']) for w in tokens),'unknown token')
            v=[None]*n;boxes=[None]*n
            if len(tokens)==n:
                # Complete physical rows are mapped by left-to-right order. Geometry
                # guards against crossing columns; special centered errors/dashes remain verbatim.
                for j,w in enumerate(tokens):
                    require(abs(w['bbox'][2]-anchor[j])<mind*1.4 or (a['month_hint'] in ('2025-03','2025-04') and a['page']==1 and label=='Idrogeno (FCEV)' and j==5 and w['text']=='-'),'full row geometry mismatch '+str((a['month_hint'],a['page'],label,w,anchor,mind,j)));v[j]=w['text'];boxes[j]=w['bbox']
            else:
                for w in tokens:
                    x=w['bbox'][2];j=min(range(n),key=lambda k:abs(x-anchor[k]));require(abs(x-anchor[j])<mind*.49 and v[j] is None,'sparse row geometry ambiguous');v[j]=w['text'];boxes[j]=w['bbox']
            low=label.lower();labels[label]+=1
            if low.startswith('ibride elettriche plug-in'):parent='PHEV_REX';role='category'
            elif low.startswith('ibride elettriche (hev)'):parent='HEV';role='category'
            elif low.startswith('ibride:'):parent='HYBRID_UNSPECIFIED';role='category'
            elif 'benzina+elettrica' in low or 'diesel+elettrica' in low or 'benzina/gpl+elettrica' in low:
                require(parent is not None,'missing hybrid parent');role='fuel_subcategory'
            elif '"full" hybrid' in low or '"mild" hybrid' in low:require(parent=='HEV','wrong hybrid parent');role='technology_subcategory'
            elif low.startswith('totale ecv') or low.startswith('ibride elettriche totali'):parent=None;role='overlap_aggregate'
            elif low in ('totale','totale mercato'):parent=None;role='market_total'
            else:parent=None;role='category'
            nums=[parse_num(t) for t in v];table.append((label,role,nums));stats['rows']+=1
            for j,t in enumerate(v):
                kind='blank' if t is None else 'dash' if t in DASH else 'source_error' if t=='#DIV/0!' else 'numeric';stats[kind]+=1
                val=nums[j];require(val is None or not metrics[j].endswith('_count') or val==val.to_integral_value() and val>=0,'count format')
                key=[a['pdf_sha256'],a['page'],ri,j+1];cells.append({'cell_id':hashlib.sha256(json.dumps(key,separators=(',',':')).encode()).hexdigest(),'pdf_sha256':a['pdf_sha256'],'page':a['page'],'report_month_hint':a['month_hint'],'scope_hint':a['scope_hint'],'row':ri,'column':j+1,'label':label,'role':role,'parent':parent if role.endswith('subcategory') else None,'metric':metrics[j],'year':year_order[j],'comparison_year':years[1] if 'change' in metrics[j] else None,'original_token':t,'value':str(val) if val is not None else None,'cell_state':kind,'bbox':boxes[j]})
        total=table[-1];require(total[1]=='market_total','total row missing');countcols=COUNTS_5 if n==5 else COUNTS_10
        for j in countcols:
            totalval=total[2][j];main=[r for r in table if r[1]=='category'];non=[r[2][j] for r in main];
            if totalval is not None:
                checks['market_total_complete' if all(x is not None for x in non) else 'market_total_with_blank_or_dash']+=1
                diff=sum((x for x in non if x is not None),D(0))-totalval
                if diff:exceptions.append({'type':'market_total_residual','month':a['month_hint'],'pdf_sha256':a['pdf_sha256'],'page':a['page'],'column':j+1,'delta':str(diff)})
        for label,role,vals in table:
            for count,share in ([(0,3),(1,4)] if n==5 else [(0,6),(1,7),(3,8),(4,9)]):
                if vals[count] is None or vals[share] is None or not total[2][count]:continue
                checks['share']+=1;bound=D(5).scaleb(vals[share].as_tuple().exponent-1);delta=abs(vals[count]*100/total[2][count]-vals[share]);
                if delta>bound:exceptions.append({'type':'share_rounding','month':a['month_hint'],'pdf_sha256':a['pdf_sha256'],'page':a['page'],'label':label,'column':share+1,'delta':str(delta),'bound':str(bound)})
            for c,p,ch in ([(0,1,2)] if n==5 else [(0,1,2),(3,4,5)]):
                if vals[c] is None or vals[ch] is None or not vals[p]:continue
                checks['change_pct']+=1;bound=D(5).scaleb(vals[ch].as_tuple().exponent-1);delta=abs((vals[c]/vals[p]-1)*100-vals[ch]);
                if delta>bound:exceptions.append({'type':'change_rounding','month':a['month_hint'],'pdf_sha256':a['pdf_sha256'],'page':a['page'],'label':label,'column':ch+1,'delta':str(delta),'bound':str(bound)})
    require(len(cells)==len({c['cell_id'] for c in cells}),'duplicate cell id')
    return cells,{'stats':dict(stats),'checks':dict(checks),'exception_counts':dict(collections.Counter(e['type'] for e in exceptions)),'exceptions':exceptions,'scope_hints':dict(scopes),'comparison_year_pairs':{'/'.join(k):v for k,v in comp.items()}}
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--profile-dir',type=Path,required=True);base=ap.parse_args().profile_dir;candidates=[json.loads(l) for l in (base/'local_monthly_table_candidates.jsonl').open()];cells,qa=extract(candidates);print({k:v for k,v in qa.items() if k!='exceptions'});print(qa['exceptions'][:20]);(base/'monthly_cells_qa.json').write_text(json.dumps(qa,indent=2));
    with (base/'monthly_cells_candidate.jsonl').open('w',encoding='utf8') as f:
        for c in cells:f.write(json.dumps(c,ensure_ascii=False)+'\n')
