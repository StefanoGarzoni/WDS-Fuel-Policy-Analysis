#!/usr/bin/env python3
"""Inventory and physical cell profile of pinned historical ISTAT workbooks; not fact normalization."""
import argparse, collections, datetime, gzip, hashlib, io, json, zipfile
from pathlib import Path
ECON='66f1dc57fd9988c90fd2c2f34ff7da42a4429ca245223ae4452f8f90815f0b47'
TOUR='629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def jsonline(o):return json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n'
def value(v):
    if isinstance(v,float):return {'repr':repr(v),'binary64_hex':v.hex()}
    if isinstance(v,(datetime.date,datetime.time,datetime.timedelta)):return {'python_type':type(v).__name__,'text':str(v)}
    require(v is None or isinstance(v,(str,int,bool)),'unexpected cell value '+type(v).__name__);return v

def sources(path,pin,families):
    require(digest(path)==pin,'archive pin')
    with zipfile.ZipFile(path) as z:
        m=json.loads(z.read('manifest.json'));require(m['receipts']==json.loads(z.read('receipts.json')),'receipts');seen=set()
        for r in sorted(m['receipts'].values(),key=lambda x:x['url']):
            if r['status']!='OK' or r['family'] not in families or not r['path'].endswith('.zip') or r['sha256'] in seen:continue
            seen.add(r['sha256']);b=z.read(r['path']);require(len(b)==r['size_bytes'] and sha(b)==r['sha256'],'raw SHA')
            with zipfile.ZipFile(io.BytesIO(b)) as w:
                require(w.testzip() is None and len(w.namelist())==len(set(w.namelist())),'nested ZIP integrity')
                if 'xl/workbook.xml' in w.namelist():
                    yield r['family'],r['sha256'],r['url'].rsplit('/',1)[1],b
                else:
                    for n in sorted(w.namelist()):
                        if n.lower().endswith(('.xls','.xlsx')):yield r['family'],r['sha256'],n,w.read(n)

def xlsx(b,emit):
    import openpyxl
    x=openpyxl.load_workbook(io.BytesIO(b),read_only=False,data_only=False);y=openpyxl.load_workbook(io.BytesIO(b),read_only=False,data_only=True);out=[]
    try:
        require(x.sheetnames==y.sheetnames,'cached sheet identity')
        for s in x:
            counts=collections.Counter();require(s.max_row*s.max_column<=5_000_000,'sheet size cap')
            for row in s.iter_rows():
                for c in row:
                    if c.value is None:continue
                    k=c.data_type;counts[k]+=1;v=value(c.value)
                    q={'sheet':s.title,'row':c.row,'col':c.column,'type':k,'value':v,'number_format':c.number_format}
                    if k=='f':q['cached_value']=value(y[s.title].cell(c.row,c.column).value)
                    emit(q)
            out.append(dict(sheet=s.title,rows=s.max_row,cols=s.max_column,counts=dict(counts),merged_ranges=sorted(str(a) for a in s.merged_cells.ranges),state=s.sheet_state))
    finally:x.close();y.close()
    return out

def xls(b,emit):
    import xlrd
    require(b[:8]==bytes.fromhex('d0cf11e0a1b11ae1'),'BIFF8 OLE signature');w=xlrd.open_workbook(file_contents=b,formatting_info=True,on_demand=True);out=[]
    try:
        for s in w.sheets():
            counts=collections.Counter();require(s.nrows*s.ncols<=5_000_000,'sheet size cap')
            for r in range(s.nrows):
                for c in range(s.row_len(r)):
                    a=s.cell(r,c)
                    if a.ctype in (xlrd.XL_CELL_EMPTY,xlrd.XL_CELL_BLANK):continue
                    k=str(a.ctype);counts[k]+=1;xf=w.xf_list[s.cell_xf_index(r,c)];fmt=w.format_map[xf.format_key].format_str
                    emit(dict(sheet=s.name,row=r+1,col=c+1,type=k,value=value(a.value),number_format=fmt))
            out.append(dict(sheet=s.name,rows=s.nrows,cols=s.ncols,counts=dict(counts),merged_ranges=[list(a) for a in s.merged_cells],date_mode=w.datemode,formula_note='BIFF cached values only; formulas not reconstructed'))
    finally:w.release_resources()
    return out

def run(econ,tour,out,only=False):
    out.mkdir(parents=True,exist_ok=True);rows=list(sources(econ,ECON,{'accounts_1970_2010','labour_input_1970_2010'}))+list(sources(tour,TOUR,{'istat_2009','istat_2010','istat_history_2026'}));require(len(rows)==113 and len({(f,h,n) for f,h,n,b in rows})==113,'workbook inventory');summary=[];total=0;target=out/'historical_cells.jsonl.gz'
    with target.open('wb') as raw,gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as g,io.TextIOWrapper(g,encoding='utf-8',newline='\n') as t:
        for family,parent,name,b in rows:
            h=sha(b);ext=Path(name).suffix.lower();q=dict(family=family,parent_sha256=parent,member=name,workbook_sha256=h,bytes=len(b),format=ext)
            if only and ext=='.xls':q['status']='PENDING_XLRD';summary.append(q);continue
            count=0
            def emit(c):
                nonlocal count
                c.update(workbook_sha256=h,parent_sha256=parent,member=name);t.write(jsonline(c));count+=1
            q['sheets']=(xls if ext=='.xls' else xlsx)(b,emit);require(count==sum(sum(s['counts'].values()) for s in q['sheets']),'cell count');q.update(status='PROFILED',physical_nonempty_cells=count);summary.append(q);total+=count;print('WORKBOOK_PASS',family,name,len(q['sheets']),count,flush=True)
    q=dict(status='XLSX_SUBSET_PROFILED' if only else 'HISTORICAL_PHYSICAL_PROFILE_PASS_REVIEW_PENDING',workbooks=summary,workbook_count=len(rows),profiled=sum(x['status']=='PROFILED' for x in summary),physical_nonempty_cells=total,cells_sha256=digest(target));(out/'historical_profile.json').write_bytes((json.dumps(q,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode());print(q['status'],q['profiled'],'/',len(rows),total,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--economic',type=Path,required=True);p.add_argument('--tourism',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--xlsx-only',action='store_true');a=p.parse_args();run(a.economic,a.tourism,a.out,a.xlsx_only)
