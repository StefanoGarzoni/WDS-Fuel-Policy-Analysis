import io,zipfile,json,hashlib,re,ctypes as C,posixpath,xml.etree.ElementTree as E
from pathlib import Path
import xlrd
from profile_recovered import require

def members(b,ext):
 if ext=='.zip':
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   for n in z.infolist():
    if not n.is_dir():yield n.filename,z.read(n)
 elif ext=='.rar':
  L=C.CDLL('libarchive.so.13');P=C.c_void_p;I=C.c_int;S=C.c_char_p
  def bind(n,r,a):f=getattr(L,n);f.restype=r;f.argtypes=a;return f
  new=bind('archive_read_new',P,[]);filters=bind('archive_read_support_filter_all',I,[P]);formats=bind('archive_read_support_format_all',I,[P]);op=bind('archive_read_open_memory',I,[P,P,C.c_size_t]);nxt=bind('archive_read_next_header',I,[P,C.POINTER(P)]);name=bind('archive_entry_pathname',S,[P]);read=bind('archive_read_data',C.c_ssize_t,[P,P,C.c_size_t]);free=bind('archive_read_free',I,[P]);typ=bind('archive_entry_filetype',I,[P]);h=new();buf=C.create_string_buffer(b);filters(h);formats(h);require(op(h,buf,len(b))==0,'RAR open')
  try:
   while True:
    e=P();rc=nxt(h,C.byref(e))
    if rc==1:break
    require(rc==0,'RAR next')
    if typ(e)==0o040000:continue
    out=io.BytesIO();tmp=C.create_string_buffer(65536)
    while True:
     n=read(h,tmp,len(tmp))
     if n==0:break
     require(n>0,'RAR read');out.write(tmp.raw[:n])
    yield name(e).decode('utf8','replace'),out.getvalue()
  finally:free(h)
 else:yield '',b
NS='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
def colidx(s):
 n=0
 for c in s:n=n*26+ord(c)-64
 return n-1
def norm(s):return ' '.join(re.sub(r'^\d+\s+','',s.lower()).split())
def xlsx(b,select):
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  ss=[]
  if 'xl/sharedStrings.xml' in z.namelist():ss=[''.join(t.text or '' for t in si.iter(NS+'t')) for si in E.fromstring(z.read('xl/sharedStrings.xml'))]
  rel={e.attrib['Id']:e.attrib['Target'] for e in E.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
  for s in E.fromstring(z.read('xl/workbook.xml')).find(NS+'sheets'):
   name=s.attrib['name']
   if not select(name):continue
   t=rel[s.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']];path=t.lstrip('/') if t.startswith('/') else posixpath.normpath('xl/'+t)
   rows={}
   for row in E.fromstring(z.read(path)).iter(NS+'row'):
    ri=int(row.attrib['r']);cs={}
    for c in row.findall(NS+'c'):
     v=c.find(NS+'v');ty=c.attrib.get('t');val=v.text if v is not None else None
     if ty=='s' and val is not None:val=ss[int(val)]
     elif ty=='inlineStr':val=''.join(t.text or '' for t in c.iter(NS+'t'))
     elif ty in (None,'n') and val is not None:
      try:val=int(val)
      except ValueError:val=float(val)
     if val is not None:cs[colidx(re.match('[A-Z]+',c.attrib['r']).group())]=val
    if cs:rows[ri]=cs
   yield name,rows

def xls(b,select):
 w=xlrd.open_workbook(file_contents=b,on_demand=True)
 for name in w.sheet_names():
  if not select(name):continue
  s=w.sheet_by_name(name);rows={r+1:{c:v for c,v in enumerate(s.row_values(r)) if v!=''} for r in range(s.nrows)}
  yield name,rows
 w.release_resources()

def core(z):
 m=json.loads(z.read('manifest.json'))
 for a in m['attachments']:
  kinds={r['kind'] for r in a['references'] if r['family']=='autoritratto'}
  if not kinds&{'fleet','user_fleet'}:continue
  name=a['url'].split('/')[-1];year=int(re.search(r'20\d\d',name).group());basis='user' if 'user_fleet' in kinds else 'owner';matches=[]
  for n,b in members(z.read(a['path']),Path(a['path']).suffix):
   f=Path(n).name.lower();e=Path(n).suffix.lower()
   if e in ('.xls','.xlsx') and ('parco' in f and not any(x in f for x in ('copert','fts','vendite'))):matches.append((n,b,e))
  require(len(matches)==1,'core workbook count '+name+str([x[0] for x in matches]));n,b,e=matches[0];yield year,basis,a,n,b,e
if __name__=='__main__':
 import sys
 with zipfile.ZipFile(sys.argv[1]) as z:
  for y,basis,a,n,b,e in core(z):
   for name,rows in (xls if e=='.xls' else xlsx)(b,lambda n:norm(n) in ('categoria alimentazione','alimentazione categoria','provincia categoria')):
    print(y,basis,name,'headers',list(rows.items())[:4], 'last',list(rows.items())[-3:],flush=True)
