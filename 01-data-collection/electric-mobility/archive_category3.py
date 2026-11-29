#!/usr/bin/env python3
"""Verify pinned category artifacts and preserve local copies without moving originals.
Read Git objects, never checkout, execute handoffs, upload data, or change Git/SQL.
"""
import argparse
import datetime as dt
import fnmatch
import hashlib
import json
import os
import shutil
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

PREFIX = '01-data-collection/electric-mobility/'
INVENTORY = PREFIX + 'archive_inventory.json'
BLOCK = 1024 * 1024


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(BLOCK), b''):
            h.update(b)
    return h.hexdigest()


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args])


def within(path, root):
    return path == root or root in path.parents


def safe_path(root, rel):
    p = (root / rel).resolve()
    if not within(p, root) or p == root:
        raise ValueError('Unsafe destination: ' + rel)
    return p


def preserve(src, dst, expected):
    if dst.exists():
        return 'ALREADY_VERIFIED' if dst.is_file() and digest(dst) == expected else 'DESTINATION_MISMATCH'
    dst.parent.mkdir(parents=True, exist_ok=True)
    created = False
    try:
        with dst.open('xb') as out:
            created = True
            with src.open('rb') as inp:
                shutil.copyfileobj(inp, out, BLOCK)
            out.flush()
            os.fsync(out.fileno())
        if digest(dst) != expected:
            raise ValueError('Copied bytes differ from expected SHA-256')
        return 'COPIED_VERIFIED'
    except Exception:
        if created:
            dst.unlink(missing_ok=True)
        raise


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', type=Path, required=True)
    p.add_argument('--vault', type=Path, required=True)
    p.add_argument('--search', type=Path, nargs='+', required=True)
    p.add_argument('--ref', default='origin/main')
    a = p.parse_args()
    repo, vault = a.repo.resolve(), a.vault.resolve()
    roots = [x.resolve() for x in a.search]
    if within(vault, repo) or any(within(vault, x) or within(x, vault) for x in roots):
        raise ValueError('Vault must be outside repository and search roots')
    if any(not x.is_dir() for x in roots):
        raise ValueError('One or more search directories do not exist')
    raw = git(repo, 'show', a.ref + ':' + INVENTORY)
    inv = json.loads(raw)
    base = inv['inventory_base_commit']
    git(repo, 'merge-base', '--is-ancestor', base, a.ref)
    vault.mkdir(parents=True, exist_ok=True)
    pinned = {}
    for entry in git(repo, 'ls-tree', '-r', '-z', base, '--', PREFIX).split(b'\0'):
        if entry:
            meta, name = entry.split(b'\t', 1)
            pinned[name.decode('utf-8')] = meta.decode().split()[2]
    wanted = {Path(e['name']).name.casefold() for d in inv['datasets'].values() for e in d['external']}
    patterns = [e['pattern'].casefold() for d in inv['datasets'].values() for e in d['external'] if 'pattern' in e]
    found = defaultdict(list)
    unclassified = set()
    errors = []
    tags = ('aci', 'eafo', 'ember', 'unrae', 'motus', 'eurostat', 'electricity', 'iea', 'mimit_charging')
    for root in roots:
        for folder, dirs, files in os.walk(root, followlinks=False, onerror=lambda e: errors.append(str(e))):
            dirs[:] = [n for n in dirs if not (Path(folder) / n).is_symlink() and n.casefold() not in ('.git', 'deps', '.venv', 'venv', 'node_modules', '__pycache__')]
            for n in files:
                key = n.casefold()
                f = Path(folder) / n
                if f.is_symlink():
                    continue
                if key in wanted or any(fnmatch.fnmatchcase(key, q) for q in patterns):
                    found[key].append(f)
                elif key.startswith('wds_') and key.endswith('.zip') and any(tag in key for tag in tags):
                    unclassified.add(n)
    result = {'inventory_base_commit': base, 'inventory_sha256': hashlib.sha256(raw).hexdigest(), 'datasets': {}, 'scan_errors': errors, 'unclassified_zip_names': sorted(unclassified), 'scope': 'Preservation only; no new SQL/replay/license certification; vault copy is not a second-device backup.'}
    cache = {}
    all_counts = Counter()
    external_counts = Counter()
    for slug, d in inv['datasets'].items():
        git_rows, external_rows, git_hashes = [], [], defaultdict(list)
        for g in d['git']:
            row = {'path': g['path'], 'blob': g['blob']}
            try:
                full = PREFIX + slug + '/' + g['path']
                if pinned.get(full) != g['blob']:
                    raise ValueError('Pinned path/blob mismatch')
                data = git(repo, 'cat-file', 'blob', g['blob'])
                sha = hashlib.sha256(data).hexdigest()
                blob = hashlib.sha1(('blob %d\0' % len(data)).encode() + data).hexdigest()
                if len(data) != g['bytes'] or blob != g['blob'] or ('sha256' in g and sha != g['sha256']):
                    raise ValueError('Git content hash or length mismatch')
                row.update(status='GIT_VERIFIED', sha256=sha, bytes=len(data))
                git_hashes[sha].append(g['path'])
            except Exception as exc:
                row.update(status='GIT_FAILED', error=str(exc))
            git_rows.append(row)
        for e in d['external']:
            want, name, kind = e['sha256'], e['name'], e['kind']
            bucket = 'raw' if kind == 'original' else 'processed' if kind == 'derived' else 'handoff'
            row = dict(e)
            try:
                if want in git_hashes:
                    row.update(status='GIT_VERIFIED', git_paths=git_hashes[want])
                else:
                    dst = safe_path(vault, slug + '/' + bucket + '/' + name)
                    row['vault_path'] = dst.relative_to(vault).as_posix()
                    if dst.exists():
                        row['status'] = 'ALREADY_VERIFIED' if dst.is_file() and digest(dst) == want else 'DESTINATION_MISMATCH'
                    else:
                        candidates = list(found.get(Path(name).name.casefold(), []))
                        if 'pattern' in e:
                            candidates += [f for k, paths in found.items() if fnmatch.fnmatchcase(k, e['pattern'].casefold()) for f in paths]
                        matched = None
                        checked = 0
                        for src in dict.fromkeys(candidates):
                            try:
                                if src not in cache:
                                    cache[src] = digest(src)
                                checked += 1
                                if cache[src] == want:
                                    matched = src
                                    break
                            except OSError as exc:
                                errors.append(str(exc))
                        if matched:
                            row.update(status=preserve(matched, dst, want), bytes=dst.stat().st_size, recovered_filename=matched.name)
                        else:
                            row.update(status='HASH_MISMATCH' if checked else 'NOT_FOUND', candidates_checked=checked)
            except Exception as exc:
                row.update(status='COPY_FAILED', error=str(exc))
            external_rows.append(row)
            external_counts[(kind, row['status'])] += 1
        counts = Counter(x['status'] for x in git_rows + external_rows)
        all_counts.update(counts)
        result['datasets'][slug] = {'counts': dict(counts), 'git': git_rows, 'external': external_rows, 'shared_inputs': d['shared_inputs']}
        print('DATASET', slug, json.dumps(dict(counts), sort_keys=True), flush=True)
        for x in external_rows:
            if x['status'] not in ('GIT_VERIFIED', 'ALREADY_VERIFIED', 'COPIED_VERIFIED'):
                print('OPEN', slug, x['kind'], x['name'], x['status'], flush=True)
    ok = {'GIT_VERIFIED', 'ALREADY_VERIFIED', 'COPIED_VERIFIED'}
    original_open = sum(v for (k, s), v in external_counts.items() if k == 'original' and s not in ok)
    derived_open = sum(v for (k, s), v in external_counts.items() if k == 'derived' and s not in ok)
    handoff_open = sum(v for (k, s), v in external_counts.items() if 'handoff' in k and s not in ok)
    summary = {'counts': dict(all_counts), 'original_open': original_open, 'derived_open': derived_open, 'handoff_open': handoff_open, 'git_failed': all_counts['GIT_FAILED'], 'scan_errors': len(errors), 'unclassified_zip_names': len(unclassified)}
    result['summary'] = summary
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    report = vault / ('archive_audit_' + stamp + '.json')
    with report.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
        f.write('\n')
    print('SUMMARY=' + json.dumps(summary, sort_keys=True))
    print('REPORT=' + str(report))
    print('REPORT_SHA256=' + digest(report))
    print('PRESERVATION_PASS' if not (original_open or derived_open or handoff_open or all_counts['GIT_FAILED'] or errors) else 'PRESERVATION_PARTIAL')


if __name__ == '__main__':
    main()
