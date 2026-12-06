#!/usr/bin/env python3
"""Retry Cat4 storage owner gate without changing the checkout or persistent DBs."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

COMMIT = '5b3f1da83b22efc350f274454503ca4f9270b047'
PREFIX = '01-data-collection/socioeconomic-demand/'
PINS = {
    'bench_cat4_storage.py': (PREFIX+'bench_cat4_storage.py','282ba9f412aea6a5f9a15f9aa12a8cf61459dbb3'),
    'storage_sample_qa.json': (PREFIX+'storage_sample_qa.json','462c1b1fc6f73b54de376e55b07c3eeea19dbf7d'),
    'compare_unrae_mase.py': (PREFIX+'compare_unrae_mase.py','73608a344deca29487504be47a3d632ab06307d3'),
    'unrae_mase_overlap_qa.json': (PREFIX+'unrae_mase_overlap_qa.json','f211c5873be22e18a07555f708c3055a377ffd4e'),
    'unrae_r6_cells.csv': ('01-data-collection/electric-mobility/italy-registrations/gap-recovery/recovery_20261130/r6/unrae_r6_cells.csv','e78839d8eec519ee8598225cf8a1b24f21e1c52f'),
}
MASE = 'WDS_MASE_PRIMARY_CANDIDATE_R4.zip'
ARCHIVES = {
    MASE: 'ee0ff0e7a109b1c9b71f9de84146fcc0dd39478a90b85f227ca07b0ee571a996',
    'WDS_CAT4_EUROSTAT_MACRO_20261205-160358_EVIDENCE.zip':'55843ef4d00d3be7fcb720bb1310bcef2b7675441900a55ba037956da0a74ff1',
    'WDS_CAT4_TRAFFIC_TOURISM_20261205-181234_EVIDENCE.zip':'629ec35ed9748573925e71a06dcbc61d7ca8768d6c02b8637bcd8e2e3148b04b',
    'WDS_CAT4_TRAFFIC_TOURISM_R2_20261206-094832_EVIDENCE.zip':'e256ab420da9ab89525ff8f47795e4f5a005259f45e1f2daca0738bbf29faee9',
}
IMAGE = 'mcr.microsoft.com/mssql/server:2022-latest'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def blob(data):
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def check_sql(actual, expected):
    require(actual['status']=='SQL_STORAGE_SAMPLE_PASS_NOT_CERTIFICATION','SQL status')
    require(set(actual['layouts'])==set(expected['layouts']),'SQL layout set')
    for name, exp in expected['layouts'].items():
        got = actual['layouts'][name]
        require(got['stored_rows']==exp['stored_rows'],'stored rows '+name)
        require(got['exact_readback']=={k:exp[k] for k in ('rows','sha256')},'readback '+name)
        require(got['reserved_pages']>=got['used_pages']>0,'page census '+name)
        require(set(got['queries'])==set(exp['workloads']),'query set '+name)
        for k, v in exp['workloads'].items():
            q = got['queries'][k]
            require(q['result']==v and len(q['seconds'])==4 and all(t>=0 for t in q['seconds']),'query parity '+name+'/'+k)


def main(repo, downloads):
    out = downloads / ('WDS_CAT4_STORAGE_GATE_R2_'+dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    out.mkdir()
    gates = {}
    def gate(name, action):
        try:
            action()
            gates[name]={'status':'PASS'}
        except Exception as e:
            gates[name]={'status':'FAIL','error':str(e)}
        print(name, json.dumps(gates[name]), flush=True)
        return gates[name]['status']=='PASS'
    def run(name, args):
        log = out / (name+'.log')
        with log.open('wb') as f:
            result = subprocess.run([str(x) for x in args],stdout=f,stderr=subprocess.STDOUT)
        print('\n'.join(log.read_text(encoding='utf-8',errors='replace').splitlines()[-12:]),flush=True)
        require(result.returncode==0,name+' exit '+str(result.returncode))
    def sources(work):
        for name,(path,sha) in PINS.items():
            data = subprocess.check_output(['git','-C',str(repo),'cat-file','blob',COMMIT+':'+path])
            require(blob(data)==sha,'blob '+name)
            if name.endswith('.py'):
                compile(data,name,'exec')
            (work/name).write_bytes(data)
    def archives(names):
        for name in names:
            p=downloads/name
            require(p.is_file(),'missing '+name)
            require(digest(p)==ARCHIVES[name],'archive SHA mismatch '+name)
    def docker_ready():
        run('docker_info',['docker','info','--format','{{.OSType}}'])
        require((out/'docker_info.log').read_text().strip()=='linux','Linux Docker required')
        run('docker_image',['docker','image','inspect',IMAGE,'--format','{{.Id}}'])
        import pyodbc
        require('ODBC Driver 18 for SQL Server' in pyodbc.drivers(),'ODBC Driver 18 missing')
    def blocked(name):
        gates[name]={'status':'BLOCKED','error':'prerequisite failed'}
    with tempfile.TemporaryDirectory(prefix='wds-cat4-gate-') as tmp:
        work=Path(tmp)
        source_ok=gate('sources',lambda:sources(work))
        storage_ok=gate('storage_inputs',lambda:archives(n for n in ARCHIVES if n!=MASE))
        mase_ok=gate('mase_input',lambda:archives([MASE]))
        docker_ok=gate('docker_preflight',docker_ready)
        if source_ok and storage_ok and docker_ok:
            gate('storage_sql',lambda:run('storage_sql',[sys.executable,'-B',work/'bench_cat4_storage.py','--downloads',downloads,'--out',out/'storage','--sql']))
            gate('sample_replay',lambda:require(read_json(out/'storage/storage_sample_qa.json')==read_json(work/'storage_sample_qa.json'),'sample QA differs'))
            gate('sql_report',lambda:check_sql(read_json(out/'storage/storage_sql_qa.json'),read_json(work/'storage_sample_qa.json')))
        else:
            for k in ('storage_sql','sample_replay','sql_report'):blocked(k)
        if source_ok and mase_ok:
            gate('unrae_mase',lambda:run('unrae_mase',[sys.executable,'-B',work/'compare_unrae_mase.py','--mase',downloads/MASE,'--unrae',work/'unrae_r6_cells.csv','--qa',work/'unrae_mase_overlap_qa.json']))
        else:blocked('unrae_mase')
    passed=all(v['status']=='PASS' for v in gates.values())
    status='CAT4_STORAGE_OWNER_GATE_PASS_REVIEW_PENDING' if passed else 'CAT4_STORAGE_OWNER_GATE_PARTIAL'
    report={'commit':COMMIT,'status':status,'gates':gates,'runner_sha256':digest(Path(__file__)),'outputs':[{'path':p.relative_to(out).as_posix(),'bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted(out.rglob('*')) if p.is_file()]}
    (out/'gate_report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    archive=out.with_name(out.name+'_EVIDENCE.zip')
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for p in sorted(out.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(out).as_posix())
    with zipfile.ZipFile(archive) as z:require(z.testzip() is None,'ZIP CRC')
    print(status,'\nEVIDENCE:',archive,'\nSHA256:',digest(archive),flush=True)
    return 0 if passed else 2


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,required=True)
    p.add_argument('--downloads',type=Path,required=True)
    a=p.parse_args()
    raise SystemExit(main(a.repo,a.downloads))
