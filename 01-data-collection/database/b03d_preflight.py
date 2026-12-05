"""B03D additive-scope raw Git audit and recoverable pre-migration checkpoint."""
import hashlib, json, re, shutil, subprocess, tempfile, uuid
from pathlib import Path, PurePosixPath

PREFIX='01-data-collection/policies-and-incentives/'
TREE='f9a53044fe1c40833b131e7e2f3fa17b74667fd7'
FILES=1284
BYTES=619388384
PRIOR_SHA='707550aa17acefe03552f41f0c9b98125ac5730272247731457df86d63764fee'
GIB=1024**3

def req(ok,msg):
    if not ok: raise ValueError(msg)

def git(repo,*args):
    return subprocess.check_output(['git','-C',str(repo),*args])

def audit_tree(repo,ref,prefix,tree,nfiles,nbytes):
    req(git(repo,'rev-parse','--verify',ref+':'+prefix.rstrip('/')).decode().strip()==tree,'policy tree identity')
    entries=[]
    for item in git(repo,'ls-tree','-r','-z',ref,'--',prefix).split(b'\0'):
        if not item: continue
        meta,path=item.split(b'\t',1);mode,kind,blob=meta.decode('ascii').split();path=path.decode('utf-8')
        req(mode in ('100644','100755') and kind=='blob' and path.startswith(prefix) and re.fullmatch(r'[0-9a-f]{40}',blob),'unexpected policy tree entry')
        entries.append((path,blob))
    req(len(entries)==len(dict(entries))==nfiles,'policy tree file count')
    hashes={};blobs=sorted({b for _,b in entries})
    with tempfile.TemporaryFile() as requests,tempfile.TemporaryFile() as errors:
        requests.write(('\n'.join(blobs)+'\n').encode('ascii'));requests.seek(0)
        proc=subprocess.Popen(['git','-C',str(repo),'cat-file','--batch'],stdin=requests,stdout=subprocess.PIPE,stderr=errors)
        try:
            for i,blob in enumerate(blobs,1):
                fields=proc.stdout.readline().decode('ascii').strip().split();req(len(fields)==3 and fields[:2]==[blob,'blob'],'missing or incorrect Git blob '+blob)
                size=int(fields[2]);req(size>=0,'invalid blob size');remaining=size
                h1=hashlib.sha1(b'blob '+str(size).encode()+b'\0');h2=hashlib.sha256();head=b''
                while remaining:
                    chunk=proc.stdout.read(min(1024**2,remaining));req(bool(chunk),'truncated Git blob '+blob)
                    if len(head)<128:head=(head+chunk)[:128]
                    h1.update(chunk);h2.update(chunk);remaining-=len(chunk)
                req(proc.stdout.read(1)==b'\n' and h1.hexdigest()==blob,'Git object integrity '+blob)
                req(not head.startswith(b'version https://git-lfs.github.com/spec/v1'),'unmaterialized Git LFS pointer '+blob)
                hashes[blob]=(size,h2.hexdigest())
                if i%100==0:print('B03D_POLICY_GIT_PROGRESS',i,len(blobs),flush=True)
            req(proc.stdout.read(1)==b'' and proc.wait(timeout=60)==0,'Git batch stream failed')
        finally:
            if proc.poll() is None:proc.kill();proc.wait()
            proc.stdout.close()
    result={p:{'blob':b,'bytes':hashes[b][0],'sha256':hashes[b][1]} for p,b in entries}
    req(sum(x['bytes'] for x in result.values())==nbytes,'policy tree byte count')
    return result

def snapshot_refs(loaders,files,prefix=PREFIX):
    refs=[]
    for path,sql in loaders:
        slug=path.split('/')[0]
        expected='POLICIES_AND_INCENTIVES__'+slug.upper().replace('-','_')
        if '/gap-recovery/' in path and slug!='ecobonus-bookings':expected+='_GAP_RECOVERY'
        for line in sql.splitlines():
            if not re.search(r'INSERT (?:INTO )?wds\.source_snapshots\b',line,re.I):continue
            m=re.search(r"VALUES\s*\(\s*(N?'[^']*'|@\w+)\s*,\s*N?'([a-f0-9]{64})'\s*,\s*N?'((?:''|[^'])+)'",line,re.I)
            req(m is not None,'unrecognized snapshot INSERT '+path)
            sid,digest,raw=m.groups();raw=raw.replace("''", "'")
            if sid.startswith('@'):
                req(sid=='@s' and re.search(r"DECLARE @s varchar\(64\)\s*=\s*'"+re.escape(expected)+"'",sql,re.I),'unexpected source variable '+path);sid=expected
            else:sid=sid.lstrip('N').strip("'")
            req(sid==expected,'unexpected source identity '+path)
            full=raw if raw.startswith(prefix) else prefix+slug+'/'+raw
            req(full.startswith(prefix) and not any(x in ('.','..') for x in PurePosixPath(full).parts),'unsafe snapshot path')
            req(full in files and files[full]['sha256']==digest,'raw snapshot byte hash mismatch: '+full)
            refs.append({'source_id':sid,'snapshot_sha256':digest,'raw_file_path':raw,'git_path':full,'blob':files[full]['blob']})
    req(len(refs)==len({(r['source_id'],r['snapshot_sha256']) for r in refs}),'duplicate SQL snapshot identity')
    return refs

def audit_policy(a,repo,ref,ga,loaders,out):
    req(shutil.disk_usage(repo).free>=20*GIB,'less than 20 GiB host free before policy audit')
    files=audit_tree(repo,ref,PREFIX,TREE,FILES,BYTES)
    old={x['path']:x for x in ga['files'] if x['path'].startswith(PREFIX)}
    same=[p for p in files if p in old and files[p]['blob']==old[p]['blob']]
    changed=[p for p in files if p in old and files[p]['blob']!=old[p]['blob']]
    new=[p for p in files if p not in old]
    req(len(old)==845 and len(same)==813 and len(changed)==32 and len(new)==439 and set(old)<=set(files),'policy delta census')
    req(all(files[p]['sha256']==old[p]['sha256'] and files[p]['bytes']==old[p]['bytes'] for p in same),'B01 unchanged object mismatch')
    a.put(out/'policy_git_audit.json',{'tree':TREE,'files':files,'bytes':BYTES,'unchanged_b01':len(same),'changed_paths':changed,'new_paths':new,'removed':0})
    refs=snapshot_refs(loaders,files)
    req(len(refs)==268 and len({r['git_path'] for r in refs})==258,'policy snapshot reference census')
    a.put(out/'policy_snapshot_preflight.json',{'references':refs,'all_original_hashes_exact':True})
    print('B03D_POLICY_ORIGINALS_PASS',len(files),BYTES,len(refs),'snapshot references',flush=True)
    return refs

def verify_sql_snapshots(c,refs):
    want={(r['source_id'],r['snapshot_sha256'],r['raw_file_path']) for r in refs}
    rows=[tuple(r) for r in c.execute("SELECT source_id,snapshot_sha256,raw_file_path FROM wds.source_snapshots WHERE source_id LIKE 'POLICIES[_]AND[_]INCENTIVES[_][_]%' ").fetchall()]
    req(len(rows)==len(want) and set(rows)==want,'loaded policy snapshot lineage differs from verified originals')
    return len(rows)

def checkpoint(a,c,st,cache,out,drain):
    db=st['database'];cid=st['container_id'];req(re.fullmatch(r'WDS_build_[0-9a-f]{16}',db) is not None,'unsafe checkpoint database')
    req(c.execute('SELECT DB_NAME()').fetchone()[0]==db,'checkpoint database mismatch')
    allocated=int(c.execute('SELECT SUM(CONVERT(bigint,size))*8192 FROM sys.database_files').fetchone()[0])
    host_free=shutil.disk_usage(cache).free
    df=a.cmd('docker','exec',cid,'df','-Pk','/var/opt/mssql').decode('utf-8').strip().splitlines()[-1].split()
    docker_free=int(df[3])*1024
    req(host_free>=max(20*GIB,2*allocated+5*GIB) and docker_free>=allocated+5*GIB,'insufficient checkpoint space')
    name='wds_b03c_checkpoint_'+uuid.uuid4().hex+'.bak';inside='/var/opt/mssql/data/'+name
    dest=Path(cache)/'checkpoints'/name;dest.parent.mkdir(exist_ok=True)
    req(not dest.exists(),'checkpoint path collision');a.cmd('docker','exec',cid,'test','!','-e',inside)
    drain(c,"BACKUP DATABASE ["+db+"] TO DISK=N'"+inside+"' WITH COPY_ONLY, CHECKSUM, COMPRESSION, STATS=10;")
    drain(c,"RESTORE VERIFYONLY FROM DISK=N'"+inside+"' WITH CHECKSUM;")
    row=c.execute("SELECT TOP (1) s.type,s.is_copy_only,s.has_backup_checksums,s.is_damaged,s.backup_size,s.compressed_backup_size,s.backup_finish_date FROM msdb.dbo.backupset s JOIN msdb.dbo.backupmediafamily m ON s.media_set_id=m.media_set_id WHERE s.database_name=? AND m.physical_device_name=? ORDER BY s.backup_set_id DESC",db,inside).fetchone()
    req(row is not None and tuple(row[:4])==('D',True,True,False) and row[6] is not None,'backup history/checksum mismatch')
    digest=a.cmd('docker','exec',cid,'sha256sum',inside).decode('ascii').split()[0];size=int(a.cmd('docker','exec',cid,'stat','-c','%s',inside).decode().strip())
    req(re.fullmatch(r'[0-9a-f]{64}',digest) and size>0,'checkpoint file metadata')
    a.cmd('docker','cp',cid+':'+inside,str(dest))
    with dest.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
    req(dest.stat().st_size==size and actual==digest,'checkpoint host copy hash mismatch')
    proof={'status':'PASS','database':db,'container_id':cid,'inside':inside,'host_copy':str(dest),'bytes':size,'sha256':digest,'copy_only':True,'backup_checksums':True,'verifyonly_pass':True,'actual_restore_tested':False,'backup_size':int(row[4]),'compressed_backup_size':int(row[5]),'backup_finish_date':str(row[6]),'host_free_before':host_free,'docker_free_before':docker_free,'b03c_evidence_sha256':PRIOR_SHA}
    a.put(dest.with_suffix('.json'),proof);a.put(out/'b03c_checkpoint.json',proof)
    print('B03D_CHECKPOINT_PASS',size,digest,flush=True)
    return proof


def self_test():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);subprocess.run(['git','init','-q',str(p)],check=True)
        d=p/'policy/demo/raw';d.mkdir(parents=True);raw=b'original\r\n\x00data';(d/'source.bin').write_bytes(raw);(d/'copy.bin').write_bytes(raw)
        (p/'.gitattributes').write_text('* -text\n',encoding='ascii');git(p,'add','--all');git(p,'-c','user.name=fixture','-c','user.email=fixture@example.invalid','-c','commit.gpgsign=false','commit','-qm','fixture')
        tree=git(p,'rev-parse','HEAD:policy').decode().strip();files=audit_tree(p,'HEAD','policy/',tree,2,2*len(raw));req(len(files)==2,'fixture duplicate blob')
        h=hashlib.sha256(raw).hexdigest();sql="INSERT wds.source_snapshots VALUES('POLICIES_AND_INCENTIVES__DEMO','"+h+"',N'raw/source.bin','2026-01-01');"
        refs=snapshot_refs([('demo/load.sql',sql)],files,'policy/');req(len(refs)==1 and refs[0]['git_path']=='policy/demo/raw/source.bin','fixture snapshot path')
        for fn in (lambda:audit_tree(p,'HEAD','policy/','0'*40,2,2*len(raw)),lambda:snapshot_refs([('demo/load.sql',sql.replace(h,'0'*64))],files,'policy/'),lambda:snapshot_refs([('demo/load.sql',sql.replace('source.bin','missing.bin'))],files,'policy/')):
            try:fn()
            except ValueError:pass
            else:raise AssertionError('policy negative fixture accepted')
    print('B03D_PREFLIGHT_SELF_TEST_PASS',flush=True)

if __name__=='__main__':self_test()
