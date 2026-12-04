#!/usr/bin/env python3
"""Pinned January–October 2026 SISEN preliminary workbooks; bilingual lineage, no duplicate translation facts."""
import argparse,calendar,collections,csv,datetime as dt,hashlib,io,json,re,zipfile
from decimal import Decimal
from pathlib import Path
PIN='abc0e4b2b5c6f1e7b984385ab1c8d5b0373e899042f99540c4e6ac60efbb7b3d'
PRIMARY='ee0ff0e7a109b1c9b71f9de84146fcc0dd39478a90b85f227ca07b0ee571a996'
BASE='592180ed57d29d61080f99513378ebb86c2eba46b6844152db8395520bfb5059'
SOURCE='SOCIOECONOMIC_DEMAND__FUEL_CONSUMPTION'
MONTHS='gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split()
EN='january february march april may june july august september october november december'.split()
NROWS=[6,7,8,10,11,13,15,16,17,19,20,21,22,24,26,27,28,30,31,32,34,36,38,40,41,42,43,45,48,50,51,52,54,56,58,60]
LROWS=[10,12,13,14,15,16,18,20,22,24,26,28,30,32,34,36,38,39,42,44,46,47,50,53]
SCOPE='family reference_start reference_end grain geo_level geo_code geo_name product_code product_label channel source_unit'.split()
FACT=['source_id','observation_key','fact_value_id']+SCOPE+['cell_state','value','value_scale']
EVI='source_id fact_value_id snapshot_sha256 locator_kind sheet_index sheet_name row_no column_no page bbox revision evidence_role original_token unit_basis quality_flag'.split()
CORE='source_id month product family fact_value_id unit conversion_multiplier series_role'.split()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ident(x):return sha(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode('utf-8'))
def clean(x):return ' '.join(str(x).split())
def num(x):
    assert type(x) in (float,int),repr(x)
    t=Decimal(str(float(x)));assert t.is_finite();return format(t.normalize(),'f') if t else '0'
def write(p,fields,rows):
    with p.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def xlrd_rows(b):
    import xlrd
    w=xlrd.open_workbook(file_contents=b,on_demand=True)
    try:
        for i,s in enumerate(w.sheets(),1):
            yield i,s.name,{j+1:{k+1:c.value for k,c in enumerate(s.row(j)) if c.ctype not in (0,6)} for j in range(s.nrows)}
    finally:w.release_resources()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--delta',type=Path,required=True);ap.add_argument('--primary',type=Path,required=True);ap.add_argument('--originals',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    run(a,xlrd_rows)
def run(a,reader):
    assert digest(a.delta)==PIN and digest(a.primary)==PRIMARY and digest(a.originals)==BASE
    a.out.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(a.originals) as z:
        base=json.loads(z.read('manifest.json'));old=base['receipts'];assert len(old)==715
    with zipfile.ZipFile(a.primary) as z:
        c={(r['period'],r['product']):Decimal(r['value_thousand_tonnes']) for r in csv.DictReader(io.TextIOWrapper(z.open('core_monthly.csv'),encoding='utf-8'))}
    facts=[];evidence=[];core=[];snaps=[];comp=[];physical=set();keys=set();pct=0;blank_pct=0;monthly={};ytd=[];seen_month=set();sums=[]
    with zipfile.ZipFile(a.delta) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
        m=json.loads(z.read('manifest.json'));assert m['baseline_sha256']==BASE and not m['errors'] and len(m['indexes'])==10
        for x in m['indexes']:assert sha(z.read(x['path']))==x['sha256']
        rr=m['receipts'];assert collections.Counter(r['status'] for r in rr.values())=={'NEW_OBJECT':10,'UNCHANGED':6}
        for u,r in rr.items():
            if r['status']=='UNCHANGED':assert r['sha256']==r['previous_sha256']==old[u]['sha256'] and r['size_bytes']==old[u]['size_bytes'] and r['path'] is None
        for u,r in sorted(rr.items()):
            if r['status']!='NEW_OBJECT':continue
            h=r['sha256'];b=z.read(r['path']);assert sha(b)==h and len(b)==r['size_bytes'] and h not in base['objects'] and u not in old
            x=[x for x in m['occurrences'] if x['url']==u];assert len(x)==1 and x[0]['family']=='consumption'
            mo=int(re.fullmatch(r'Consumi_Petrolio_2026_(\d\d)\.xls',x[0]['label'])[1]);assert mo not in seen_month;seen_month.add(mo)
            ss=list(reader(b));assert [s[1] for s in ss]==['Italiano','English','Lubrificanti','Lubricants'];it,en,lu,le=[s[2] for s in ss];mn=MONTHS[mo-1];eng=EN[mo-1]
            assert '000/tonn' in it[1][1] and 'Thousands of tons' in en[1][1] and clean(it[3][3]).lower()==mn and clean(en[3][3]).lower()==eng
            assert clean(it[3][6]).lower()=='gennaio - '+mn and clean(en[3][6]).lower()=='january - '+eng
            assert all(int(s[4][k])==y for s in (it,en) for k,y in ((3,2026),(4,2025),(6,2026),(7,2025)))
            assert lu[7][1]=='tonnellate' and le[7][1]=='Tons' and clean(lu[7][2]).lower()==mn+' 2026' and clean(lu[7][5]).lower()==mn+' 2025' and clean(le[7][2]).lower()==eng+' 2026' and clean(le[7][5]).lower()==eng+' 2025'
            assert [lu[8][k] for k in range(2,8)]==['RETE','EXTRA-RETE','TOTALE']*2 and [le[8][k] for k in range(2,8)]==['RETAIL','WHOLESALE','TOTAL']*2
            t=dt.datetime.fromisoformat(r['retrieved_at_utc']).astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
            snaps.append(dict(source_id=SOURCE,snapshot_sha256=h,raw_file_path='release:cat4-mase-r8-delta-20261204/WDS_CAT4_MASE_R7_GAPS_20261204-113740_EVIDENCE.zip!'+r['path'],retrieved_at=t,published_at=''))
            for i,aa,bb,rows,cols in [(1,it,en,NROWS,range(3,9)),(3,lu,le,LROWS,range(2,9))]:
                assert {j for j,row in aa.items() if j>=(6 if i==1 else 10) and (i==3 or j<=60) and any(type(row.get(k)) in (int,float) for k in cols)}==set(rows)
                for j in rows:
                    label=' | '.join(clean(aa[j][k]) for k in ((1,2) if i==1 else (1,)) if aa[j].get(k))
                    if i==3 and j in (50,53):label=clean(aa[j-1][1])+' | '+label
                    assert label
                    for k in cols:
                        v=aa[j].get(k);v2=bb[j].get(k);percent=(k in (5,8)) if i==1 else k==8
                        if percent:
                            if v is None or v=='':assert i==1 and j==48 and v2 in (None,'');blank_pct+=2
                            else:assert num(v)==num(v2);pct+=2
                            continue
                        v=num(v);assert v==num(v2)
                        if i==1:y=2026 if k in (3,6) else 2025;grain='month' if k in (3,4) else 'ytd';channel='';fam='preliminary_consumption';unit='THS_T'
                        else:y=2026 if k<=4 else 2025;grain='month';channel=lu[8][k];fam='preliminary_lubricants';unit='T'
                        start=f'{y}-{mo if grain=="month" else 1:02}-01';end=f'{y}-{mo:02}-{calendar.monthrange(y,mo)[1]:02}';scope=[fam,start,end,grain,'country','IT','Italia',f'row{j}',label,channel,unit];o=ident([SOURCE,*scope]);fid=ident([o,'numeric',v]);assert o not in keys;keys.add(o)
                        facts.append(dict(source_id=SOURCE,observation_key=o,fact_value_id=fid,**dict(zip(SCOPE,scope)),cell_state='numeric',value=v,value_scale=max(0,-Decimal(v).as_tuple().exponent)))
                        for si,sh in [(i,aa),(i+1,bb)]:
                            pk=(h,si,j,k);assert pk not in physical;physical.add(pk);evidence.append(dict(source_id=SOURCE,fact_value_id=fid,snapshot_sha256=h,locator_kind='spreadsheet',sheet_index=si,sheet_name=ss[si-1][1],row_no=j,column_no=k,page='',bbox='',revision='preliminary' if y==2026 else 'unspecified',evidence_role=('current_year' if y==2026 else 'prior_year_comparison')+('_translation' if si==i+1 else ''),original_token=str(float(sh[j][k])),unit_basis='native_header',quality_flag='source_estimated' if '#' in label else ''))
                        if i==1 and j in (6,15,31):
                            prod={6:'petrol_auto_total',15:'diesel_motors',31:'lpg_autotrazione'}[j]
                            if grain=='month':
                                monthly[y,mo,prod]=Decimal(v)
                                if y==2025:comp.append(dict(month=start,product=prod,preliminary_comparison=v,annual_definitive=str(c[start,prod]),delta=str(Decimal(v)-c[start,prod])))
                                else:core.append(dict(source_id=SOURCE,month=start,product=prod,family=fam,fact_value_id=fid,unit=unit,conversion_multiplier=1000,series_role='preliminary_monthly_workbook'))
                            else:ytd.append((y,mo,prod,Decimal(v)))
    assert seen_month==set(range(1,11)) and len(facts)==2880 and len(evidence)==5760 and len(core)==30 and len(comp)==30 and pct==1880 and blank_pct==40
    for y,mo,prod,v in ytd:
        delta=v-sum(monthly[y,m,prod] for m in range(1,mo+1));sums.append(dict(year=y,month=mo,product=prod,printed_ytd=str(v),sum_of_reported_months=str(v-delta),delta=str(delta)))
    tables={'facts.csv':(FACT,facts),'evidence.csv':(EVI,evidence),'core_map.csv':(CORE,core),'snapshots.csv':(list(snaps[0]),snaps),'comparison_2025.csv':(list(comp[0]),comp),'ytd_diagnostics.csv':(list(sums[0]),sums)}
    for name,(fields,rows) in tables.items():write(a.out/name,fields,rows)
    qa=dict(delta_sha256=PIN,originals_sha256=BASE,primary_sha256=PRIMARY,new_objects=len(snaps),facts=len(facts),evidence=len(evidence),translation_equal=len(evidence)//2,derived_percentage_positions_excluded=pct,blank_percentage_positions_excluded=blank_pct,core_rows=len(core),comparison_2025_rows=len(comp),comparison_2025_exact=sum(Decimal(r['delta'])==0 for r in comp),ytd_checks=len(sums),ytd_exact=sum(Decimal(r['delta'])==0 for r in sums),exports={name:digest(a.out/name) for name in tables})
    (a.out/'qa.json').write_text(json.dumps(qa,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps(qa,sort_keys=True))
if __name__=='__main__':main()
