import sys,json
from pathlib import Path
from run_final_three_sql import new_data,typed,index,KEYS,req,SC,FC,DC,EC,UC,UM,NC,SF
p=Path(sys.argv[1]);n=new_data(p)
def spec(fields,defs):
 m=[]
 for k in fields:
  t,l,p,s,nullable=defs[k];m.append((k,t,l,p,s,nullable))
 return m
def s(t,l,n=False):return t,l*(2 if t.startswith('n') and l!=-1 else 1),0,0,n
def i(n=False,t='int'):return t,8 if t=='bigint' else 4,0,0,n
def dec(p,s,n=False):return 'decimal',17,p,s,n
def date(n=False,t='date'):return t,0,0,0,n
def bit(n=False):return 'bit',1,0,0,n
def ids():return {'source_id':s('varchar',64),'source_snapshot_sha256':s('char',64),'snapshot_sha256':s('char',64)}
def emb():return {**ids(),'source_row':i(),'area':s('nvarchar',100),'iso3':s('varchar',3),'area_type':s('varchar',32)}
e={**emb(),'source_date':date(),'frequency':s('varchar',16),'drivetrain':s('nvarchar',80),'is_aggregate':bit(),'continent':s('nvarchar',50),'ember_region':s('nvarchar',80),'period_start':date()}
for k in ('registrations','yoy_change','ytd_registrations','rolling3_registrations','rolling12_registrations'):e[k]=i(True,'bigint')
for k in ('yoy_pct','share_pct','ytd_share_pct','rolling3_share_pct','rolling12_share_pct'):e[k]=dec(19,2,True)
for k in ('eu_member','oecd_member','g20_member','g7_member','asean_member'):e[k]=bit(True)
f={**emb(),'latest_date':date(),'fleet_vehicles':i(False,'bigint'),**{k:dec(19,2) for k in ('electricity_gwh_year','oil_kboe_year','oil_value_musd_year','brent_usd_bbl')}}
ad={**ids(),'document_id':s('char',64),'archive_sha256':s('char',64),'archive_name':s('nvarchar',128),'object_path':s('nvarchar',500),'source_url':s('nvarchar',2000),'page_key':s('nvarchar',128),'page_sha256':s('varchar',64),'page_url':s('nvarchar',2000),'retrieved_utc':s('varchar',40),'family':s('nvarchar',128),'file_geography':s('nvarchar',128),'header_present':bit(),'data_rows':i(),'columns':i()}
a={**ids(),'document_id':s('char',64),'row_no':i(),'column_no':i(),'geography':s('nvarchar',128),'original_row_label':s('nvarchar',256),'period_label':s('nvarchar',128),'frequency':s('varchar',64),'metric':s('varchar',96),'unit':s('varchar',64),'regime':s('nvarchar',128),'original_header':s('nvarchar',256),'series_label':s('nvarchar',256),'original_value':s('nvarchar',256),'cell_state':s('varchar',32),'value':dec(20,4,True),'quality_flag':s('varchar',256)}
u={**ids(),'cell_id':s('char',64),'family':s('varchar',16),'page':i(),'table_key':s('varchar',64),'row_no':i(),'column_no':i(),'geo':s('char',2),'market_scope':s('varchar',40),'source_heading':s('nvarchar',255),'label':s('nvarchar',100),'role':s('varchar',32),'parent_label':s('nvarchar',100,True),'metric':s('varchar',64),'period_start':date(),'period_end':date(),'report_month':date(True),'report_year':i(),'comparison_year':i(True),'original_token':s('nvarchar',64,True),'cell_state':s('varchar',16),'value':dec(19,4,True),'bbox':s('varchar',128,True),'quality_flag':s('varchar',128,True)}
um={**ids(),'archive_sha256':s('char',64),'archive_name':s('nvarchar',128),'member_path':s('nvarchar',160),'url':s('nvarchar',1000),'published_date':date(True),'retrieved_at':s('varchar',40,True),'publication_date_status':s('varchar',40)}
nat={**ids(),'page':i(),'line_no':i(),'token_no':i(),'family':s('varchar',64),'original_token':s('nvarchar',128),'row_text':s('nvarchar',-1),'bbox':s('varchar',128)}
sf={**ids(),'raw_file_path':s('nvarchar',500),'retrieved_at':date(True,'datetime2'),'published_at':date(True,'datetime2')}
checks={}
for k,fields,defs in [('ember',SC,e),('impact',FC,f),('eafo_docs',DC,ad),('eafo',EC,a),('unrae_docs',UM,um),('unrae',UC,u),('native',NC,nat),('snap',SF,sf)]:
 r=typed(n[k],spec(fields,defs));index(r,KEYS[k],fields);checks[k]=len(r)
print('C3_LOCAL_TYPED_DOMAIN_PASS',json.dumps(checks,sort_keys=True));Path(sys.argv[2]).write_bytes((json.dumps({'status':'PASS','typed_candidate_rows':checks,'limitations':'Declared SQL types replicated locally; actual constraints evaluated on SQL Server by owner runner.'},indent=2,sort_keys=True)+'\n').encode('utf8'))
