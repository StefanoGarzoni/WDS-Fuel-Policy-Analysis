#!/usr/bin/env python3
"""Verify the archived MIMIT mixed-origin original-source SQL handoff, without Actions.

Run from any directory. This is a read-only evidence check; it never deploys SQL,
creates GitHub jobs, or updates the lifecycle. With --check-github, independently
recheck historical run/job/artifact metadata through the authenticated gh CLI.
Artifact contents are the owner-supplied download; live metadata is not a fresh
byte download or new execution of the historical SQL jobs.
"""
from __future__ import annotations
import argparse
import collections
import gzip
import hashlib
import json
import re
import subprocess
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = 'StefanoGarzoni/WDS-Fuel-Policy-Analysis'
ZIP_SHA = '1ec230256d15123381eacbe9d56eecdb36036cdeeb766d3782aed4340be96ac1'
RUNS = {45190269813: '29e631b7fb63820a5ef831fa01636c431753fe4e',
        45203451590: '6b691eccf09754cc867f91ceb7b92ecca91e862c',
        45203594473: 'c36a0ebcbd402c62a93961a7328862a1e317df62',
        45210145501: '760d9b033044e591cd89fbbd789e8db6ce8009e5'}
LOCAL = {(2020, 4), (2025, 4), (2026, 1), (2026, 2), (2026, 3)}
UPSTREAM = {45185526933: '66e06040a866d4c07d50046e189250f75e7a6080',
            45186437500: '168eb171194635ec77e8707f2a0d1dcce084218b',
            45157622732: '8ab072322d9947dfe53a8870af110ff667d07666',
            45158443326: 'ed6b8adcb762a9258c5768979586e7e5d1b2803c'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def live(provenance):
    def get(suffix):
        return json.loads(subprocess.check_output(['gh', 'api', f'repos/{REPO}/{suffix}']))
    for run_id, pin in UPSTREAM.items():
        r = get(f'actions/runs/{run_id}')
        require(r['status'] == 'completed' and r['conclusion'] == 'success' and r['head_sha'] == pin, f'Upstream run {run_id}')
    for run_id, pin in RUNS.items():
        r = get(f'actions/runs/{run_id}')
        require(r['status'] == 'completed' and r['head_sha'] == pin, f'Historical run {run_id}')
        jobs = get(f'actions/runs/{run_id}/jobs?per_page=100')
        artifacts = get(f'actions/runs/{run_id}/artifacts?per_page=100')
        require(jobs['total_count'] <= 100 and artifacts['total_count'] <= 100, 'Pagination required')
        for item in (x for x in provenance if x.get('github_action_run_id') == run_id):
            y, q = item['year'], item['quarter']
            require(any(j['name'] == f'genuine-original-quarter-sql ({y}, {q})' and j['conclusion'] == 'success' for j in jobs['jobs']), f'No successful job {y}Q{q}')
            require(any(a['name'] == f'mimit-original-price-sql-{y}-Q{q}' and not a['expired'] and a['workflow_run']['head_sha'] == pin for a in artifacts['artifacts']), f'No live original artifact {y}Q{q}')


def verify(path, ledger, manifest=None, check_github=False, code_root=None):
    require(digest(path.read_bytes()) == ZIP_SHA, 'Archive SHA-256 mismatch')
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        require(len(names) == len(set(names)), 'Duplicate ZIP entries')
        sums = [line.split('  ', 1) for line in z.read('SHA256SUMS.txt').decode().splitlines()]
        require(len(sums) == 196 and len({n for _, n in sums}) == 196 and set(n for _, n in sums) == set(names) - {'SHA256SUMS.txt'}, 'Incomplete checksum manifest')
        for sha, name in sums:
            require(digest(z.read(name)) == sha, f'File SHA mismatch: {name}')
        j = lambda n: json.loads(z.read(n))
        s06, s08, p = j('s06_reconciliation.json'), j('s08_real_sql_reconciliation.json'), j('47_original_sql_provenance.json')
        require(s06 == ledger, 'S06 differs from independently committed original ledger')
        src = {(x['year'], x['quarter']): x for x in s06['full_original_source_quarter_evidence']}
        results = {(x['year'], x['quarter']): x for x in s08['complete_original_price_SQL_evidence']}
        provenance = p['quarters']
        require(len(src) == len(results) == len(provenance) == 47 and {(x['year'], x['quarter']) for x in provenance} == set(src) == set(results), 'Missing or duplicate quarter')
        assets = {(x['year'], x['quarter']): x for x in manifest['assets'] if x['kind'] == 'prezzi'} if manifest else None
        if assets is not None:
            require(len(assets) == 47 and len(manifest['assets']) == 94 and set(assets) == set(src), 'Original archive inventory mismatch')
        totals = collections.Counter()
        counts = collections.Counter()
        local_rows = 0
        for x in provenance:
            y, q = key = x['year'], x['quarter']; l = src[key]; e = results[key]
            stem = f'combined_sql/{y}_Q{q}/'; original = f's06/original-mimit-price-s06-{y}-Q{q}/{y}_Q{q}'
            qa, sql = j(stem+'source_qa.json'), j(stem+'sql_full_original_quarter.json')
            require(digest(z.read(stem+'source_qa.json')) == x['source_qa_sha256'] and digest(z.read(stem+'sql_full_original_quarter.json')) == x['sql_proof_sha256'], f'Quarter report SHA {key}')
            require(qa == j(original+'_s06.json'), f'Independent source QA mismatch {key}')
            ex = z.read(original+'_source_exceptions.jsonl.gz')
            require(digest(ex) == qa['source_exceptions_jsonl_gz_sha256'] == l['original_exception_ledger_sha256'] == sql['source_exception_ledger_sha256'], f'Exception ledger SHA {key}')
            c = qa['counts']; raw, good, bad, dup = c['original_source_rows'], c['normalized_source_rows'], c.get('source_rows_quarantined', 0), c.get('identical_duplicate_source_price_rows', 0)
            require(raw == good + bad + dup and (raw, good, bad, dup) == (l['original_source_rows'], l['S06_normalized_rows'], l['source_quarantined_rows'], l['source_exact_duplicate_rows']) and len(gzip.decompress(ex).splitlines()) == bad + dup, f'Row conservation {key}')
            require(qa['original_archive_sha256'] == sql['original_archive_sha256'] == l['source_original_sha256'] and qa['normalized_full_fuel_csv_sha256'] == sql['normalized_original_csv_sha256'] == l['source_derived_full_csv_sha256'], f'Source hash mismatch {key}')
            if assets is not None:
                require(assets[key]['sha256'] == l['source_original_sha256'] and assets[key]['name'] == qa['original_archive'] == sql['original_archive'] and assets[key]['github_url'] == sql['original_source_url'], f'Original source inventory {key}')
            require((sql['original_raw_price_rows'], sql['normalized_canonical_all_label_rows'], sql['source_exception_rows_kept_outside_SQL'], sql['identical_duplicate_source_rows']) == (raw,good,bad,dup), f'SQL source counts {key}')
            require(sql['SQL_first_load_rows_exactly_verified'] == sql['SQL_second_load_rows_exactly_verified'] == good and sql['SQL_second_load_inserts'] == 0, f'SQL replay mismatch {key}')
            require(all(sql[k] is True for k in ('real_SQL_every_original_record_field_compared','SQL_source_corruption_detected_and_rolled_back','SQL_server_2022_ephemeral_not_permanent_WDS')) and sql['historical_full_dataset_S09_claimed'] is False and qa['original_source_files_mutated'] is False, f'SQL proof flags {key}')
            days = sql['real_original_source_days_SQL_verified']
            require(days == c['valid_source_members'] and days > 0 and sum(sql['mapped_and_unmapped_label_row_counts'].values()) == good and sql['all_fuel_labels_source_preserved'] == qa['source_fuel_label_count'] == l['observed_original_fuel_labels'], f'Days/labels {key}')
            require(e['SQL_verified_canonical_rows'] == good and e['days_fully_SQL_verified'] == days and e['original_source_sha256'] == l['source_original_sha256'], f'S08 reconciliation {key}')
            if key in LOCAL:
                a = j(stem+'local_sql_execution.json')
                require(x['origin'] == 'local real SQL Server 2022' and 'github_action_run_id' not in x and digest(z.read(stem+'local_sql_execution.json')) == x['local_sql_execution_sha256'], f'Local attestation SHA {key}')
                require(a['SQL_server']['major_version'] == 16 and a['dataset_S09_claimed'] is False and a['source_qa_sha256'] == x['source_qa_sha256'] and a['SQL_proof_sha256'] == x['sql_proof_sha256'], f'Local attestation {key}')
                require(a['source_normalized_sha256'] == l['source_derived_full_csv_sha256'] and a['original_source_tar_sha256'] == l['source_original_sha256'] and a['source_exceptions_sha256'] == l['original_exception_ledger_sha256'] and a['all_original_rows_SQL_verified'] == good, f'Local source chain {key}')
                require(sql['SQL_original_source_day_mutation_rollbacks_verified'] == days and sql['SQL_daily_staging_rows_released_after_full_proof'] == good and sql['original_fuel_label_binary_SHA256_SQL_primary_key_verified'] is True, f'Local daily checks {key}')
                if code_root is not None:
                    for filename, field in [('verify_original_price_sql_quarter_daily_bounded.py','SQL_verifier_sha256'),('normalize_full_original_price_quarter.py','S06_normalizer_sha256')]:
                        body = (code_root/filename).read_bytes().replace(b'\r\n',b'\n')
                        require(a[field] in {digest(body),digest(body.replace(b'\n',b'\r\n'))}, f'Local code SHA {key}: {filename}')
                local_rows += good; counts['local'] += 1
            else:
                run_id = x['github_action_run_id']
                require(x['origin'] == 'GitHub successful actual SQL job' and run_id in RUNS and x['github_tested_code_commit'] == RUNS[run_id], f'GitHub run provenance {key}')
                counts[run_id] += 1
            totals.update(raw=raw, canonical=good, quarantined=bad, duplicates=dup, days=days)
        require(counts == {45190269813:36,45203451590:3,45203594473:2,45210145501:1,'local':5}, 'Incorrect proof provenance counts')
        require(totals == {'raw':385935353,'canonical':385935154,'quarantined':196,'duplicates':3,'days':4277} and local_rows == 42954402, 'Full source conservation mismatch')
        if check_github:
            live(provenance)
        return {'files_verified':196, 'quarters_verified':47, 'totals':dict(totals), 'local_rows':local_rows, 'live_github_metadata_checked':check_github, 'archive_sha256':ZIP_SHA}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive',type=Path,default=HERE/'processed/WDS_MIMIT_47_ORIGINAL_SQL_S08_HANDOFF.zip')
    p.add_argument('--check-github',action='store_true')
    a=p.parse_args()
    ledger=json.loads((HERE/'processed/2015_2026_all_fuel_original_price_s06_qa.json').read_text(encoding='utf-8'))
    manifest=json.loads((HERE/'manifest/github_release_assets.json').read_text(encoding='utf-8'))
    print(json.dumps(verify(a.archive,ledger,manifest,a.check_github,HERE),indent=2))


if __name__ == '__main__':
    main()
