"""Source-native arithmetic and vintage reconciliation; no repairs."""
import collections,csv,json,argparse
from pathlib import Path
from decimal import Decimal as D
from normalize_iea import req,js

def run(path):
 rows=list(csv.DictReader((path/'iea_observations.csv').open(encoding='utf8',newline='')))
 def key(r):return (r['region'],r['year'])
 m=collections.defaultdict(dict)
 for r in rows:
  if r['format']=='PDF':m[(r['edition'],r['section'])][key(r)]=r
 checks=[]
 for ed,triples in [('2016',[('6','7','8')]),('2020',[('A.1','A.2','A.3'),('A.4','A.5','A.6'),('A.7','A.8','A.9'),('A.13','A.14','A.15')])]:
  for total,a,b in triples:
   ts,aa,bb=[m[(ed,t)] for t in (total,a,b)]
   for k in sorted(ts.keys()&aa.keys()&bb.keys()):
    rr=[t[k] for t in (ts,aa,bb)]
    if not all(r['value'] for r in rr):continue
    vv=[D(r['value']) for r in rr];res=vv[0]-vv[1]-vv[2];tol=sum(D('0.5')*D(10)**x.as_tuple().exponent for x in vv)
    checks.append(dict(edition=ed,table=total,region=k[0],year=int(k[1]),values=[r['original_value'] for r in rr],residual=str(res),display_rounding_tolerance=str(tol),outside_rounding=abs(res)>tol))
 # Like-for-like overlap, preserving source vintages and excluding aggregate labels.
 pairs=[]
 for a,b in [('6','A.1'),('7','A.2'),('8','A.3'),('9','A.5'),('10','A.6'),('11','A.7'),('12','A.14'),('13','A.15')]:
  aa,bb=m[('2016',a)],m[('2020',b)]
  for k in sorted(aa.keys()&bb.keys()):
   if k[0].startswith(('Total','Others')) or not aa[k]['value'] or not bb[k]['value']:continue
   u,v=aa[k],bb[k];d=D(v['value'])-D(u['value']);pairs.append(dict(region=k[0],year=int(k[1]),table_2016=a,table_2020=b,value_2016=u['original_value'],value_2020=v['original_value'],difference=str(d)))
 # Exact source-share bounds; don't equate aggregate rows or unlike charging classes.
 share_out=[{k:r[k] for k in ('format','edition','locator','region','year','parameter','value')} for r in rows if r['unit']=='percent' and r['value'] and D(r['value'])>100]
 modern={tuple(r[k] for k in ('region','year','parameter','mode','powertrain','unit')):r for r in rows if r['format']=='XLSX' and r['category']=='Historical'}
 italy=[]
 for y in ('2024','2025'):
  sales=modern[('Italy',y,'EV sales','Cars','BEV','Vehicles')];stock=modern[('Italy',y,'EV stock','Cars','BEV','Vehicles')];parts=[modern[('Italy',y,'EV charging points','EVSE',p,'charging points')] for p in ('Publicly available slow','Publicly available fast','Publicly available ultra-fast')];italy.append(dict(year=int(y),bev_sales=sales['value'],bev_stock=stock['value'],charging_class_sum=str(sum(D(r['value']) for r in parts)),charging_sum_is_derived=True))
 out={'legacy_additive_checks':len(checks),'legacy_additive_residuals':sum(D(r['residual'])!=0 for r in checks),'legacy_additive_outside_rounding':sum(r['outside_rounding'] for r in checks),'legacy_additive_details':checks,'cross_vintage_country_pairs':len(pairs),'cross_vintage_nonidentical':sum(D(r['difference'])!=0 for r in pairs),'cross_vintage_details':pairs,'shares_over_100':share_out,'italy_2024_2025':italy,'notes':'Cross-vintage differences are not corrections; legacy rounding tolerance uses half of the last printed decimal place for each component. Legacy charging thresholds differ from 2026; do not equate. No inferred publication dates.'}
 js(path/'analytical_quality.json',out);print('IEA_QA_PASS',len(checks),out['legacy_additive_outside_rounding'],len(pairs),out['cross_vintage_nonidentical'],len(share_out));return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('directory',type=Path);run(p.parse_args().directory)
