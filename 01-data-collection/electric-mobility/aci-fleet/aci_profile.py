import ctypes as C,zipfile,hashlib,json,io,os,tempfile,xml.etree.ElementTree as E,posixpath,sys
from pathlib import Path
P=C.c_void_p;I=C.c_int;S=C.c_char_p;U=C.c_uint;H=C.c_ushort
L=C.CDLL('libarchive.so.13');X=C.CDLL('libfreexl.so.1')
def bind(lib,n,r,a):f=getattr(lib,n);f.restype=r;f.argtypes=a;return f
def ck(n):
 if n!=0:raise ValueError(n)
new=bind(L,'archive_read_new',P,[]);filters=bind(L,'archive_read_support_filter_all',I,[P]);formats=bind(L,'archive_read_support_format_all',I,[P]);op=bind(L,'archive_read_open_memory',I,[P,P,C.c_size_t]);nxt=bind(L,'archive_read_next_header',I,[P,C.POINTER(P)]);name=bind(L,'archive_entry_pathname',S,[P]);read=bind(L,'archive_read_data',C.c_ssize_t,[P,P,C.c_size_t]);free=bind(L,'archive_read_free',I,[P]);err=bind(L,'archive_error_string',S,[P]);typ=bind(L,'archive_entry_filetype',I,[P])
def members(b,ext):
 if ext=='.zip':
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   assert z.testzip() is None
   for n in z.infolist():
    if not n.is_dir():yield n.filename,z.read(n)
 elif ext=='.rar':
  h=new();buf=C.create_string_buffer(b);filters(h);formats(h);ck(op(h,buf,len(b)))
  try:
   while True:
    e=P();rc=nxt(h,C.byref(e))
    if rc==1:break
    if rc!=0:raise ValueError((rc,err(h)))
    if typ(e)==0o040000:continue
    out=io.BytesIO();tmp=C.create_string_buffer(65536)
    while True:
     n=read(h,tmp,len(tmp))
     if n==0:break
     if n<0:raise ValueError((n,err(h)))
     out.write(tmp.raw[:n])
    yield name(e).decode('utf8','replace'),out.getvalue()
  finally:free(h)
 else:yield '',b
class VU(C.Union):_fields_=[('i',I),('d',C.c_double),('s',S)]
class V(C.Structure):_fields_=[('t',C.c_ubyte),('v',VU)]
xopen=bind(X,'freexl_open',I,[S,C.POINTER(P)]);xclose=bind(X,'freexl_close',I,[P]);info=bind(X,'freexl_get_info',I,[P,H,C.POINTER(U)]);sn=bind(X,'freexl_get_worksheet_name',I,[P,H,C.POINTER(S)]);sel=bind(X,'freexl_select_active_worksheet',I,[P,H]);dim=bind(X,'freexl_worksheet_dimensions',I,[P,C.POINTER(U),C.POINTER(H)]);cell=bind(X,'freexl_get_cell_value',I,[P,U,H,C.POINTER(V)])
def xls(b):
 with tempfile.NamedTemporaryFile(suffix='.xls') as f:
  f.write(b);f.flush();h=P()
  try:
   ck(xopen(os.fsencode(f.name),C.byref(h)));n=U();ck(info(h,32010,C.byref(n)))
   for i in range(n.value):
    nm=S();ck(sn(h,i,C.byref(nm)));ck(sel(h,i));r=U();c=H();ck(dim(h,C.byref(r),C.byref(c)));rows=[]
    for y in range(min(r.value,10)):
     row=[]
     for j in range(min(c.value,24)):
      v=V();rc=cell(h,y,j,C.byref(v));val=None
      if rc==0:
       if v.t==102:val=v.v.i
       elif v.t==103:val=v.v.d
       elif 104<=v.t<=108:val=v.v.s.decode('utf8','replace') if v.v.s else None
      if val is not None:row.append([j+1,val])
     if row:rows.append([y+1,row])
    yield {'sheet':nm.value.decode('utf8','replace'),'rows':r.value,'cols':c.value,'sample':rows}
  finally:
   if h:xclose(h)
NS='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
def xlsx(b):
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  ss=[]
  if 'xl/sharedStrings.xml' in z.namelist():ss=[''.join(t.text or '' for t in si.iter(NS+'t')) for si in E.fromstring(z.read('xl/sharedStrings.xml'))]
  rel={e.attrib['Id']:e.attrib['Target'] for e in E.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
  for s in E.fromstring(z.read('xl/workbook.xml')).find(NS+'sheets'):
   t=rel[s.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']];path=t.lstrip('/') if t.startswith('/') else posixpath.normpath('xl/'+t)
   if 'worksheets/' not in path:continue
   with z.open(path) as f:
    d=None;rows=[]
    for ev,e in E.iterparse(f,events=('end',)):
     if e.tag==NS+'dimension':d=e.attrib.get('ref')
     if e.tag==NS+'row':
      i=int(e.attrib['r'])
      if i>10:break
      cs=[]
      for c in e.findall(NS+'c'):
       v=c.find(NS+'v');ty=c.attrib.get('t');val=v.text if v is not None else None
       if ty=='s' and val is not None:val=ss[int(val)]
       if ty=='inlineStr':val=''.join(t.text or '' for t in c.iter(NS+'t'))
       if val is not None:cs.append([c.attrib['r'],val])
      if cs:rows.append([i,cs[:24]])
    yield {'sheet':s.attrib['name'],'dimension':d,'sample':rows}
def sha(b):return hashlib.sha256(b).hexdigest()
if __name__=='__main__':
 records=[];errors=[];cache={}
 with zipfile.ZipFile(sys.argv[1]) as z:
  for a in json.loads(z.read('manifest.json'))['attachments']:
   kinds={r['kind'] for r in a['references']};ext=Path(a['path']).suffix
   if not kinds&{'fleet','user_fleet','autoritratto_bundle','annuario_bundle'}:continue
   filename=a['url'].split('/')[-1];print('PROFILE',filename,flush=True)
   try:
    for n,b in members(z.read(a['path']),ext):
     sh=sha(b);suffix=Path(n).suffix.lower() if n else ext;rec={'source_filename':filename,'archive_sha256':a['sha256'],'member':n,'sha256':sh,'bytes':len(b),'extension':suffix,'kinds':sorted(kinds)}
     if suffix in {'.xls','.xlsx'}:
      if sh not in cache:
       try:cache[sh]=list((xls if suffix=='.xls' else xlsx)(b))
       except Exception as e:cache[sh]={'error':str(e)}
      if isinstance(cache[sh],list):rec['sheets']=cache[sh]
      else:rec.update(cache[sh])
     elif suffix=='.ods':
      with zipfile.ZipFile(io.BytesIO(b)) as q:
       assert q.testzip() is None
       ns='{urn:oasis:names:tc:opendocument:xmlns:table:1.0}'
       with q.open('content.xml') as f:rec['sheet_names']=[e.attrib[ns+'name'] for ev,e in E.iterparse(f,events=('start',)) if e.tag==ns+'table' and ns+'name' in e.attrib]
     records.append(rec)
   except Exception as e:errors.append({'source':filename,'error':str(e)});print('ERROR',errors[-1],flush=True)
   Path(sys.argv[2]).write_text(json.dumps({'records':records,'errors':errors},ensure_ascii=False),encoding='utf8')
 print('DONE',len(records),len(cache),len(errors))
