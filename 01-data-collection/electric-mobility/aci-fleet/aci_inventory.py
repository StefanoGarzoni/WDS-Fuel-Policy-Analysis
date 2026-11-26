from aci_profile import members,sha
import zipfile,json,sys,collections
from pathlib import Path
p=sys.argv[1];out=Path(sys.argv[2]);records=[];failures=[]
with zipfile.ZipFile(p) as z:
 m=json.loads(z.read('manifest.json'))
 def walk(b,ext,chain,root):
  for n,data in members(b,ext):
   if not n:raise ValueError('empty member name')
   e=Path(n).suffix.lower();h=sha(data);records.append({'root':root,'chain':chain+[n],'sha256':h,'bytes':len(data),'extension':e})
   if e in ('.zip','.rar'):walk(data,e,chain+[n],root)
 for a in m['attachments']:
  ext=Path(a['path']).suffix
  if ext not in ('.zip','.rar'):continue
  try:walk(z.read(a['path']),ext,[],a['url'].split('/')[-1])
  except Exception as e:failures.append({'root':a['url'],'error':str(e)})
summary={'archive_members':len(records),'unique_member_sha256':len({r['sha256'] for r in records}),'formats':dict(collections.Counter(r['extension'] for r in records)),'failures':failures,'max_nested_depth':max(map(lambda r:len(r['chain']),records))}
out.write_text(json.dumps({'summary':summary,'records':records},ensure_ascii=False),encoding='utf8');print(summary)
