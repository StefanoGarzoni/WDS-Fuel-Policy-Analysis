import argparse, sys, types, pathlib, json, collections, datetime as dt, hashlib, copy, tempfile, csv
from decimal import Decimal as D
from pathlib import Path
# Offline test of R8-specific preflight only. Prior facts not reconstructed in this environment.
root=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument("--data",type=Path,required=True);data=ap.parse_args().data.resolve()
m=types.ModuleType('run_unrae_r7_sql');m.HERE=root;m.DDL=[root/'001_provenance.sql'];m.SID='ELECTRIC_MOBILITY__ITALY_REGISTRATIONS';m.req=lambda ok,msg: None if ok else (_ for _ in ()).throw(ValueError(msg));m.digest=lambda p: hashlib.sha256(p.read_bytes()).hexdigest();m.d_hash=m.digest;m.csv=csv;m.collections=collections;m.json=json;m.dt=dt;m.D=D;m.Path=Path;m.preflight_r7=lambda p:None
sys.modules[m.__name__]=m
import run_unrae_r8_sql as t
rows=t.read_eu(data);qa=json.loads((data/'unrae_r8_qa.json').read_text());snaps={r['source_snapshot_sha256'] for r in rows}
t.validate_eu(rows,qa,snaps,set());print('R8_FIXTURE_PREFLIGHT_PASS',len(rows))
neg=[]
def check(name,mutate):
 r=copy.deepcopy(rows);q=copy.deepcopy(qa);s=set(snaps);i=set();mutate(r,q,s,i)
 try:t.validate_eu(r,q,s,i)
 except (ValueError,TypeError,KeyError,AttributeError):neg.append(name)
 else:raise AssertionError(name+' accepted')
check('duplicate physical cell',lambda r,q,s,i:r.__setitem__(1,r[0].copy()))
check('foreign geography',lambda r,q,s,i:r[0].update(geo='ZZ'))
check('wrong source',lambda r,q,s,i:r[0].update(source_id='other'))
check('aggregate country',lambda r,q,s,i:next(x for x in r if x['area_kind']=='four_major_markets_ex_it').update(geo='IT'))
check('overbound share',lambda r,q,s,i:next(x for x in r if x['metric']=='new_car_bev_share_pct').update(value=D(101)))
check('missing snapshot',lambda r,q,s,i:s.remove(r[0]['source_snapshot_sha256']))
check('domestic ID collision',lambda r,q,s,i:i.add(r[0]['cell_id']))
check('wrong comparison year',lambda r,q,s,i:next(x for x in r if x['metric']=='new_car_co2_yoy_pct').update(comparison_year=None))
check('changed token',lambda r,q,s,i:r[0].update(original_token='999'))
check('changed QA',lambda r,q,s,i:q.update(positions=254))
for file in t.EXPECTED_EU:
 with tempfile.TemporaryDirectory() as d:
  d=Path(d)
  for x in t.EXPECTED_EU:(d/x).write_bytes((data/x).read_bytes()+(b' ' if x==file else b''))
  try:t.read_eu(d)
  except ValueError:neg.append('hash '+file)
  else:raise AssertionError('hash accepted')
print('R8_NEGATIVE_PREFLIGHT_PASS',len(neg),neg)
print('R8_GROUPS',len({(r['area_kind'],r['geo'],r['metric']) for r in rows}));print('R8_CHECKS',len(qa['checks']),sum(x['pass'] for x in qa['checks']))
