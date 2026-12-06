#!/usr/bin/env python3
"""Replay bounded UNRAE annual comparison against frozen MASE core monthly data."""
import argparse, collections, csv, hashlib, io, json, zipfile
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
MASE='ee0ff0e7a109b1c9b71f9de84146fcc0dd39478a90b85f227ca07b0ee571a996'
CORE='5bab254b36c5f50f153e8ccb9f55aa7309a66bcc118672431b1f0421119917c2'
UNRAE='e78839d8eec519ee8598225cf8a1b24f21e1c52f'
MAP={'Diesel':'diesel_motors','Benzina':'petrol_auto_total'}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def run(mase,unrae,qa):
    with mase.open('rb') as f:require(hashlib.file_digest(f,'sha256').hexdigest()==MASE,'MASE archive pin')
    with zipfile.ZipFile(mase) as z:b=z.read('core_monthly.csv')
    require(hashlib.sha256(b).hexdigest()==CORE,'core pin')
    x=collections.defaultdict(dict)
    for row in csv.DictReader(io.StringIO(b.decode('utf-8-sig'))):
        k=(row['product'],int(row['period'][:4]));month=int(row['period'][5:7]);require(month not in x[k],'duplicate month');x[k][month]=Decimal(row['value_thousand_tonnes'])
    require(len(x)==72 and all(set(v)==set(range(1,13)) for v in x.values()),'monthly coverage')
    sums={k:[int(sum(x[p,y].values())) for y in range(2002,2026)] for k,p in MAP.items()}
    require(all(sum(v.values())==int(sum(v.values())) for v in x.values()),'integer annual sums')
    b=unrae.read_bytes();require(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==UNRAE,'UNRAE blob pin')
    rows=list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'))));require(len(rows)==176,'UNRAE census');out=[];counts=collections.Counter()
    for a in rows:
        metric=a['metric']
        if not metric.startswith('fuel_consumption'):continue
        y=int(a['period_start'][:4]);require(a['period_start']==f'{y}-01-01' and a['period_end']==f'{y}-12-31' and a['geo']=='IT' and a['market_scope']=='book_fuel_consumption_as_reported' and a['cell_state']=='numeric','UNRAE scope');v=sums[a['label']][y-2002];base=ref=None
        if metric=='fuel_consumption_change_pct':
            ref=int(a['comparison_year']);base=sums[a['label']][ref-2002];require(base>0,'denominator');comp=str((Decimal(v-base)*100/Decimal(base)).quantize(Decimal('0.1'),rounding=ROUND_HALF_UP));kind='percentage'
        else:
            require(metric=='fuel_consumption_thousand_tonnes','metric');comp=str(v);kind='quantity'
        eq=Decimal(comp)==Decimal(a['value']);counts[kind+'_'+('equal' if eq else 'different')+('_1dp' if kind=='percentage' else '')]+=1
        out.append(dict(cell_id=a['cell_id'],source_snapshot_sha256=a['source_snapshot_sha256'],report_year=int(a['report_year']),year=y,product=a['label'],metric=metric,unrae_original_token=a['original_token'],unrae_value=a['value'],mase_annual_thousand_tonnes=v,mase_comparison_annual_thousand_tonnes=base,comparison_year=ref,mase_comparison_value=comp,equal=eq))
    require(len(out)==114 and len({r['cell_id'] for r in out})==114,'selected census')
    expected=json.loads(qa.read_text(encoding='utf-8'));require(out==expected['rows'] and dict(counts)==expected['counts'] and sums==expected['mase_annual_totals'],'exact report replay');print('UNRAE_MASE_REPLAY_PASS',dict(counts))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--mase',type=Path,required=True);p.add_argument('--unrae',type=Path,required=True);p.add_argument('--qa',type=Path,required=True);a=p.parse_args();run(a.mase,a.unrae,a.qa)
