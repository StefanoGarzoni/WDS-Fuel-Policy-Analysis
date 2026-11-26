#!/usr/bin/env python3
"""Bounded legacy filename probes; candidates do not establish publication coverage."""
import argparse, datetime as dt, hashlib, json, time, zipfile
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
from urllib.error import HTTPError
MONTHS='gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split()
ABBR='gen feb mar apr mag giu lug ago set ott nov dic'.split()
BASE='https://unrae.it/files/'
def candidates(y,m):
    yy=str(y)[-2:]; a=ABBR[m-1]; n=MONTHS[m-1]
    return [BASE+x for x in (f'{a}{yy}_strut_merc.pdf',f'{n}{yy}_struttura_mercato.pdf',f'{n}{y}_struttura_mercato.pdf')]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path);p.add_argument('--self-test',action='store_true');a=p.parse_args()
    assert candidates(2011,4)[0]=='https://unrae.it/files/apr11_strut_merc.pdf'
    assert candidates(2012,12)[1]=='https://unrae.it/files/dicembre12_struttura_mercato.pdf'
    print('SELF_TEST_PASS',flush=True)
    if a.self_test:return
    if not a.out:p.error('--out required')
    root=a.out.resolve();root.mkdir(parents=True,exist_ok=False);(root/'pdf').mkdir()
    jobs=[(y,m) for y in range(2010,2013) for m in range(1,13) if (y,m)<(2012,12)]
    jobs.remove((2011,4));jobs.insert(0,(2011,4))
    manifest={'scope':'bounded filename probes, not exhaustive archive census','confirmed_seed':candidates(2011,4)[0],'attempts':[],'attachments':[]}
    for y,m in jobs:
        label=f'{y}-{m:02d}';found=False
        for url in candidates(y,m):
            rec={'month_hint':label,'url':url,'verified_seed':url==manifest['confirmed_seed']}
            time.sleep(1)
            try:
                with urlopen(Request(url,headers={'User-Agent':'WDS academic source acquisition/1.0'}),timeout=30) as r:
                    final=r.geturl()
                    if urlsplit(final).hostname not in ('unrae.it','www.unrae.it') or urlsplit(final).scheme!='https':raise ValueError('non-official redirect')
                    b=r.read()
                if not b.startswith(b'%PDF-') or b'%%EOF' not in b[-4096:]:raise ValueError('not complete PDF')
                h=sha(b);path='pdf/'+h+'.pdf';(root/path).write_bytes(b)
                rec.update(status='OK',final_url=final,sha256=h,bytes=len(b),path=path,retrieved_utc=dt.datetime.now(dt.timezone.utc).isoformat());manifest['attachments'].append(rec.copy());found=True
                print('PDF',label,len(b),h[:12],flush=True)
            except HTTPError as e:rec.update(status='FAILED',error=str(e))
            except Exception as e:rec.update(status='FAILED',error=str(e))
            manifest['attempts'].append(rec)
            if found:break
        if not found:print('NO_PDF',label,flush=True)
    manifest['summary']={'months_probed':len(jobs),'months_with_candidate_pdf':len(manifest['attachments']),'attempts':len(manifest['attempts']),'unique_pdfs':len(list((root/'pdf').glob('*.pdf')))}
    (root/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8');zpath=root.with_suffix('.zip')
    with zipfile.ZipFile(zpath,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for f in sorted(root.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(root))
    with zipfile.ZipFile(zpath) as z:
        if z.testzip() is not None:raise ValueError('CRC failure')
    with zpath.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    print('LEGACY_PROBE_RESULT',json.dumps(manifest['summary']),flush=True);print('ZIP',zpath,flush=True);print('SHA256',digest,flush=True)
if __name__=='__main__':main()
