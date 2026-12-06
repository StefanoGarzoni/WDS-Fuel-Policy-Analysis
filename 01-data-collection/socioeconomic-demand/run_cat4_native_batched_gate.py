#!/usr/bin/env python3
"""Low-disk owner gate: full native coverage, sequential bounded SQL batches."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

PINS = {
    'prepare_eurostat_native.py':'be256a9125d62d79e58672755b70bffa77923d8f',
    'eurostat_native_matrix_qa.json':'3ff2a8e779a3dd3b7b76fb95f4670c4590ea7e5e',
    'cat4_split_matrix_gate.py':'2349dfab9f4635c69fa50b74109906d2e177cfdb',
    'cat4_batched_matrix_gate.py':'400415d5839213ffe725217d5306e27d5a8c11c6',
    'test_cat4_batched_matrix_gate.py':'51812e19b28c2090c6ea24c114c35fda04fccce2',
    'test_cat4_split_matrix_gate.py':'68308037152b41e5c84b30d5a48e9859b902dc93',
}
ARCHIVES = {
    'macro':('WDS_CAT4_EUROSTAT_MACRO_20261205-160358_EVIDENCE.zip','55843ef4d00d3be7fcb720bb1310bcef2b7675441900a55ba037956da0a74ff1'),
    'traffic':('WDS_CAT4_TRAFFIC_TOURISM_20261205-181234_EVIDENCE.zip','629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b'),
    'delta':('WDS_CAT4_TRAFFIC_TOURISM_R2_20261206-094832_EVIDENCE.zip','e256ab420da9ab89525ff8f47795e4f5a005259f45e1f2daca0738bbf29faee9'),
}


def require(ok,msg):
    if not ok:raise ValueError(msg)


def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def read_json(p):return json.loads(p.read_text(encoding='utf-8'))


def validate_cache(native, frozen):
    actual=read_json(native/'matrix_qa.json')
    require(actual['status']==frozen['status'] and actual['positions']==frozen['positions'] and actual['runs']==frozen['runs'],'matrix QA census')
    expected={f['code']:f for f in frozen['flows']};got={f['code']:f for f in actual['flows']}
    require(set(expected)==set(got) and len(actual['flows'])==len(expected),'flow set')
    for code,ex in expected.items():
        g=got[code];p=native/(code+'.jsonl.gz')
        require({k:v for k,v in g.items() if k not in ('output_bytes','output_sha256')}=={k:v for k,v in ex.items() if k not in ('output_bytes','output_sha256')},'semantic QA '+code)
        require(p.is_file() and p.stat().st_size==g['output_bytes'] and digest(p)==g['output_sha256'],'cached export pin '+code)


def main(repo,downloads,cache):
    out=downloads/('WDS_CAT4_NATIVE_BATCHED_'+dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f'));out.mkdir()
    status='CAT4_NATIVE_BATCHED_PARTIAL';gates={};error=None
    def run(name,args):
        with (out/(name+'.log')).open('wb') as log:
            with subprocess.Popen([str(x) for x in args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT) as proc:
                for line in proc.stdout:
                    log.write(line);log.flush();print(line.decode('utf-8',errors='replace').rstrip(),flush=True)
                code=proc.wait()
        gates[name]={'exit_code':code,'status':'PASS' if code==0 else 'FAIL'}
        require(code==0,name+' exit '+str(code))
    try:
        cache.mkdir(parents=True,exist_ok=True)
        require(shutil.disk_usage(cache).free>=16*1024**3 and shutil.disk_usage(out).free>=16*1024**3,'16 GiB free required on cache and output volumes')
        for name,(file,sha) in ARCHIVES.items():
            require((downloads/file).is_file() and digest(downloads/file)==sha,'original archive '+name)
        gates['archives']={'status':'PASS'};print('ARCHIVES_PASS',flush=True)
        with tempfile.TemporaryDirectory(prefix='wds-cat4-native-') as tmp:
            work=Path(tmp)
            for name,sha in PINS.items():
                b=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',sha]);require(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==sha,'source blob '+name)
                if name.endswith('.py'):compile(b,name,'exec')
                (work/name).write_bytes(b)
            gates['sources']={'status':'PASS'}
            frozen=read_json(work/'eurostat_native_matrix_qa.json')
            run('fixture',[sys.executable,'-B',work/'test_cat4_split_matrix_gate.py'])
            run('batch_fixture',[sys.executable,'-B',work/'test_cat4_batched_matrix_gate.py'])
            run('docker_preflight',['docker','info','--format','{{.OSType}}'])
            require((out/'docker_preflight.log').read_text().strip()=='linux','Linux Docker required')
            native=cache/('eurostat-native-'+PINS['eurostat_native_matrix_qa.json'][:12])
            if native.exists():
                validate_cache(native,frozen);gates['native']={'status':'PASS','cache':'REUSED'};print('NATIVE_CACHE_REUSED',flush=True)
            else:
                stage=Path(tempfile.mkdtemp(prefix='eurostat-stage-',dir=cache));args=[sys.executable,'-B',work/'prepare_eurostat_native.py']
                for name,(file,sha) in ARCHIVES.items():args.extend(['--'+name,downloads/file])
                args.extend(['--out',stage]);run('normalization',args);validate_cache(stage,frozen);stage.rename(native);gates['native']={'status':'PASS','cache':'CREATED'}
            shutil.copyfile(native/'matrix_qa.json',out/'matrix_qa.json')
            run('split_sql',[sys.executable,'-B',work/'cat4_batched_matrix_gate.py','--native',native,'--frozen-qa',work/'eurostat_native_matrix_qa.json','--out',out/'split_sql_qa.json','--scratch',cache])
            q=read_json(out/'split_sql_qa.json');require(q['status']=='CAT4_BATCHED_FULL_NATIVE_SQL_PASS_NOT_CERTIFICATION' and len(q['flows'])==11,'full SQL status')
            status='CAT4_NATIVE_BATCHED_OWNER_PASS_REVIEW_PENDING'
    except Exception as e:
        error=str(e);print('GATE_ERROR',error,flush=True)
    report={'status':status,'error':error,'gates':gates,'source_pins':PINS,'runner_sha256':digest(Path(__file__)),'outputs':[{'path':p.name,'bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted(out.iterdir()) if p.is_file()]}
    (out/'gate_report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8');zpath=out.with_name(out.name+'_EVIDENCE.zip')
    with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for p in sorted(out.iterdir()):
            if p.is_file():z.write(p,p.name)
    with zipfile.ZipFile(zpath) as z:require(z.testzip() is None,'ZIP CRC')
    print(status,'\nEVIDENCE:',zpath,'\nSHA256:',digest(zpath),flush=True)
    return 0 if status.endswith('PASS_REVIEW_PENDING') else 2


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('repo','downloads','cache'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();raise SystemExit(main(a.repo,a.downloads,a.cache))
