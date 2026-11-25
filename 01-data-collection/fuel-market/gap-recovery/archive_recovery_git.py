#!/usr/bin/env python3
"""Archive the exact recovery ZIP in a separate, immutable Git branch (no LFS)."""
import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

REPO = 'StefanoGarzoni/WDS-Fuel-Policy-Analysis'
REMOTE = 'https://github.com/' + REPO + '.git'
BRANCH = 'archive/cif-med-gap-recovery-20261125'
NAME = 'WDS_CIF_MED_GAP_RECOVERY.zip'
SIZE = 228289667
SHA = '2013a6f03188f42d2a62b604a70cf8e4695ac36c90823f8656c90d7dd72c3375'
CHUNK = 32 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def git(*args, cwd=None, capture=False, check=True):
    return subprocess.run(['git', *args], cwd=cwd, check=check, text=True,
                          stdout=subprocess.PIPE if capture else None)


def split(src, root, size, digest, chunk=CHUNK):
    root.mkdir(parents=True, exist_ok=True)
    parts = []
    h = hashlib.sha256()
    total = 0
    with src.open('rb') as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            name = f'part-{len(parts)+1:03d}.bin'
            (root / name).write_bytes(b)
            parts.append(dict(name=name, bytes=len(b), sha256=hashlib.sha256(b).hexdigest()))
            h.update(b)
            total += len(b)
    require(total == size and h.hexdigest() == digest, 'Original archive size/SHA-256 mismatch')
    (root / 'manifest.json').write_text(json.dumps(dict(filename=NAME, bytes=size,
        sha256=digest, chunk_bytes=chunk, parts=parts), indent=2) + '\n', encoding='utf-8')


def verify(root, size, digest, chunk=CHUNK):
    m = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
    require((m['filename'], m['bytes'], m['sha256'], m['chunk_bytes']) == (NAME, size, digest, chunk), 'Manifest identity mismatch')
    count = (size + chunk - 1) // chunk
    require(len(m['parts']) == count, 'Wrong part count')
    require({p.name for p in root.glob('part-*.bin')} == {f'part-{i+1:03d}.bin' for i in range(count)}, 'Unexpected/missing part')
    h = hashlib.sha256()
    total = 0
    for i, p in enumerate(m['parts']):
        name = f'part-{i+1:03d}.bin'
        require(p['name'] == name, 'Wrong part order')
        b = (root / name).read_bytes()
        require(len(b) == p['bytes'] == min(chunk, size - total), 'Part size mismatch')
        require(hashlib.sha256(b).hexdigest() == p['sha256'], 'Part SHA-256 mismatch')
        h.update(b)
        total += len(b)
    require(total == size and h.hexdigest() == digest, 'Reassembled SHA-256 mismatch')
    return count


def remote_head(remote, branch):
    r = git('ls-remote', '--exit-code', '--heads', remote, 'refs/heads/' + branch, capture=True, check=False)
    if r.returncode == 2:
        return None
    require(r.returncode == 0, 'Remote branch lookup failed')
    lines = r.stdout.strip().splitlines()
    require(len(lines) == 1 and lines[0].split()[1] == 'refs/heads/' + branch, 'Unexpected remote ref')
    return lines[0].split()[0]


def archive(src, remote, branch, size, digest, identity, chunk=CHUNK):
    with tempfile.TemporaryDirectory(prefix='wds-gap-archive-') as tmp:
        tmp = Path(tmp)
        local = tmp / 'local'
        local.mkdir()
        split(src, local, size, digest, chunk)
        count = verify(local, size, digest, chunk)
        print(f'LOCAL_ARCHIVE_PASS: {count} parts, {size} bytes, {digest}', flush=True)
        head = remote_head(remote, branch)
        if head is None:
            git('init', '-b', 'archive', cwd=local)
            (local / '.gitattributes').write_text('*.bin -text -filter -diff -merge\n', encoding='ascii')
            git('-c', 'core.autocrlf=false', 'add', '.gitattributes', 'manifest.json', 'part-*.bin', cwd=local)
            git('-c', 'user.name='+identity[0], '-c', 'user.email='+identity[1], 'commit', '-m', 'archive: preserve exact CIF MED gap recovery ZIP', cwd=local)
            expected = git('rev-parse', 'HEAD', cwd=local, capture=True).stdout.strip()
            # No force: a concurrently created ref must not be overwritten.
            git('push', remote, 'HEAD:refs/heads/'+branch, cwd=local)
            head = remote_head(remote, branch)
            require(head == expected, 'Remote commit does not match pushed commit')
        else:
            print('Archive branch already exists; verifying without overwriting.', flush=True)
        # Fresh checkout from the remote, not the local files used for the push.
        fresh = tmp / 'fresh'
        git('clone', '--no-tags', '--single-branch', '--branch', branch, '--depth', '1', remote, str(fresh))
        fetched = git('rev-parse', 'HEAD', cwd=fresh, capture=True).stdout.strip()
        require(fetched == head and remote_head(remote, branch) == head, 'Remote commit changed during verification')
        require(verify(fresh, size, digest, chunk) == count, 'Remote verification failed')
        return dict(branch=branch, commit=head, archive_bytes=size, archive_sha256=digest,
                    parts=count, fresh_remote_checkout_verified=True, main_modified=False)


def self_test():
    # Local bare repo exercises the same git push/clone/checksum path without GitHub.
    with tempfile.TemporaryDirectory(prefix='wds-gap-test-') as tmp:
        t = Path(tmp)
        data = b'original ZIP test bytes\x00\xff' * 29
        src = t / NAME
        src.write_bytes(data)
        digest = hashlib.sha256(data).hexdigest()
        remote = t / 'remote.git'
        git('init', '--bare', str(remote))
        args = (src, remote.as_uri(), 'archive/test', len(data), digest, ('WDS test', 'test@example.invalid'), 100)
        a = archive(*args)
        b = archive(*args)
        require(a == b, 'Retry not idempotent')
        split(src, t / 'corrupt', len(data), digest, 100)
        (t / 'corrupt' / 'part-001.bin').write_bytes(b'bad')
        try:
            verify(t / 'corrupt', len(data), digest, 100)
        except RuntimeError:
            pass
        else:
            raise RuntimeError('Corruption not detected')
    print('SELF_TEST_PASS: local Git roundtrip, idempotent retry, corruption rejection')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive', type=Path, default=Path.home()/NAME)
    p.add_argument('--self-test', action='store_true')
    a = p.parse_args()
    if a.self_test:
        self_test()
        return
    user = json.loads(subprocess.check_output(['gh', 'api', 'user'], text=True, encoding='utf-8'))
    require(user['login'].lower() == REPO.split('/')[0].lower(), 'Unexpected GitHub login')
    identity = (user['login'], f"{user['id']}+{user['login']}@users.noreply.github.com")
    result = archive(a.archive, REMOTE, BRANCH, SIZE, SHA, identity)
    print('ARCHIVE_GIT_PASS ' + json.dumps(result, separators=(',', ':')), flush=True)


if __name__ == '__main__':
    main()
