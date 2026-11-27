#!/usr/bin/env python3
"""Physical-value readback of every final matrix position against the complete source stage."""
import argparse,collections,csv,gzip,hashlib,json,decimal,itertools
from pathlib import Path
from prepare_aci_full import js
from build_aci_sql_exports import source_value,raw_sha
from profile_recovered import require,file_sha

def valuekey(v):
 if v is None or v=='':return ['blank']
 if isinstance(v,str) and (not v.strip() or v.strip()=='-'):return ['text',v]
 try:
  n=decimal.Decimal(str(v))
  if n.is_finite() and n==n.to_integral_value():return ['integer',int(n)]
 except decimal.InvalidOperation:pass
 return ['text',str(v)]
def signature(values):return hashlib.sha256(js([valuekey(v) for v in values]).encode('utf8')).digest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--exports',type=Path,required=True);a=p.parse_args();out=a.exports;expected=collections.defaultdict(dict);intern={};stats=collections.Counter()
 with gzip.open(out/'aci_matrix_rows_final.csv.gz','rt',encoding='utf8',newline='') as f:
  for r in csv.DictReader(f):
   sid=r['sheet_id'];row=int(r['row_no']);hr=int(r['header_row']);vals=json.loads(r['measures_json']);ctx=json.loads(r['raw_context_json']);cols=tuple(v[0] for v in vals);cols=intern.setdefault(cols,cols)
   require(row not in expected[sid] and len(cols)==len(set(cols)),'duplicate matrix physical key');require(len(vals)==int(r['measure_count']),'matrix measure census')
   payload=js([hr,r['matrix_family'],ctx,vals,int(r['measure_count']),int(r['numeric_count']),int(r['residual']) if r['residual'] else None,int(r['partial_check'])]);require(raw_sha(payload)==r['row_sha256'],'matrix row payload hash mismatch')
   expected[sid][row]=(cols,signature([v[2] for v in vals]));stats.update(matrix_rows=1,matrix_cells=len(vals))
 print('MATRIX_HASHES_AND_KEYS_PASS',dict(stats),flush=True)
 with gzip.open(a.source/'aci_source_rows.csv.gz','rt',encoding='utf8',newline='') as f:
  for sid,group in itertools.groupby(csv.DictReader(f),key=lambda r:r['sheet_id']):
   probes=expected.pop(sid,None)
   if not probes:
    for r in group:pass
    continue
   for r in group:
    row=int(r['row_no']);probe=probes.pop(row,None)
    if probe is None:continue
    cols,digest=probe;src={c[0]:source_value(c) for c in json.loads(r['cells_json'])};got=signature([src.get(c) for c in cols]);require(got==digest,'physical readback mismatch '+str((sid,row,cols)));stats.update(matrix_rows_matched=1,matrix_cells_matched=len(cols))
   require(not probes,'matrix references omitted source row '+sid)
 require(not expected and stats['matrix_rows']==stats['matrix_rows_matched'] and stats['matrix_cells']==stats['matrix_cells_matched'],'matrix coverage')
 report={'checks':dict(stats),'source_export_sha256':file_sha(a.source/'aci_source_rows.csv.gz'),'matrix_export_sha256':file_sha(out/'aci_matrix_rows_final.csv.gz'),'scope':'numeric tokens, dash and whitespace compared by source coordinates; integer numeric representation normalized, original cell types remain in full source stage; not semantic harmonization'}
 (out/'matrix_physical_readback.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print('MATRIX_PHYSICAL_PASS',json.dumps(report),flush=True)
if __name__=='__main__':main()
