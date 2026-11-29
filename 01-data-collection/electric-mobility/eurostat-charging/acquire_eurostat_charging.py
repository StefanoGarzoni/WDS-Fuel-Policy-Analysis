"""WDS Eurostat charging acquisition. Python 3.11+, standard library only."""
import argparse
import csv
import datetime as dt
import gzip
import hashlib
import io
import json
import pathlib
import time
import urllib.request
import zipfile

ROOT = 'https://ec.europa.eu/eurostat'
CODES = ('road_if_rchev', 'road_if_rchevpow')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def validate_json(data):
    obj = json.loads(data, parse_float=str)
    dims, sizes = obj['id'], obj['size']
    if obj.get('class') != 'dataset' or len(dims) != len(sizes) or not {'geo','time','unit','freq'}.issubset(dims):
        raise ValueError('Not the expected JSON-stat dataset')
    if any(not isinstance(n, int) or n <= 0 for n in sizes):
        raise ValueError('Invalid dimension sizes')
    import math
    count = math.prod(sizes)
    for field in ('value', 'status'):
        if field not in obj:
            if field == 'value': raise ValueError('Missing value field')
            continue
        v = obj[field]
        if isinstance(v, dict):
            if any(not k.isdecimal() or int(k) >= count for k in v): raise ValueError('Out-of-range observation index')
        elif isinstance(v, list):
            if len(v) != count: raise ValueError('Invalid dense vector size')
        elif field != 'status' or not isinstance(v, str):
            raise ValueError('Unexpected observation representation')
    years = list(obj['dimension']['time']['category']['index'])
    values = obj['value']
    return {'dimensions': dims, 'sizes': sizes, 'years': years, 'positions': count,
            'numeric_entries': sum(v is not None for v in (values.values() if isinstance(values,dict) else values)),
            'updated': obj.get('updated')}

def validate_tsv(data):
    if data[:2] == b'\x1f\x8b': data = gzip.decompress(data)
    rows = csv.reader(io.StringIO(data.decode('utf-8-sig')), delimiter='\t')
    header = next(rows)
    if len(header) < 2 or '\\TIME_PERIOD' not in header[0].upper() and '\\TIME' not in header[0].upper():
        raise ValueError('Not Eurostat TSV')
    n = 0
    keys = set()
    for row in rows:
        if len(row) != len(header) or row[0] in keys: raise ValueError('Malformed/duplicate TSV series')
        keys.add(row[0]); n += 1
    if not n: raise ValueError('Empty TSV')
    return {'series': n, 'time_columns': [x.strip() for x in header[1:]]}

def validate_html(data):
    sample = data[:10000].lower()
    if b'<html' not in sample and b'<!doctype html' not in sample:
        raise ValueError('Expected HTML page')
    return {}

def get(url, validator):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent':'WDS Academic Data Collection/1.0','Accept-Encoding':'identity','Accept':'*/*'})
            with urllib.request.urlopen(req, timeout=90) as res:
                data = res.read(50_000_001)
                if len(data)>50_000_000: raise ValueError('Response too large')
                info = {'url':url,'final_url':res.geturl(),'http_status':res.status,
                        'retrieved_utc':dt.datetime.now(dt.timezone.utc).isoformat(),
                        'content_type':res.headers.get('Content-Type'),'content_encoding':res.headers.get('Content-Encoding'),
                        'last_modified':res.headers.get('Last-Modified'),'etag':res.headers.get('ETag'),
                        'bytes':len(data),'sha256':sha(data)}
            decoded = gzip.decompress(data) if data[:2]==b'\x1f\x8b' else data
            info['preflight'] = validator(decoded)
            return data, info
        except Exception as exc:
            print(f'  attempt {attempt+1}/3: {exc}', flush=True)
            if attempt<2: time.sleep(2**attempt)
    raise RuntimeError(f'Acquisition failed: {url}')

def main():
    p=argparse.ArgumentParser(); p.add_argument('--output-dir', type=pathlib.Path, default=pathlib.Path.home()/'Downloads'); args=p.parse_args()
    args.output_dir.mkdir(parents=True,exist_ok=True)
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d_%H%M%S_%f')
    out=args.output_dir/f'WDS_EUROSTAT_CHARGING_{stamp}.zip'
    jobs=[]
    for code in CODES:
        jobs.extend([(f'raw/{code}.json', f'{ROOT}/api/dissemination/statistics/1.0/data/{code}?lang=EN', validate_json, True),
                     (f'raw/{code}.tsv', f'{ROOT}/api/dissemination/sdmx/2.1/data/{code.upper()}?format=TSV&returnData=ALL&lang=en', validate_tsv, True)])
    jobs.extend([('metadata/road_if_esms.html',f'{ROOT}/cache/metadata/en/road_if_esms.htm',validate_html,True),
                 ('metadata/copyright.html',f'{ROOT}/help/copyright-notice',validate_html,False)])
    records=[]; failures=[]
    with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,url,validator,required in jobs:
            print(f'DOWNLOAD {name}',flush=True)
            try:
                data, info=get(url,validator)
                info.update({'path':name,'required':required})
                z.writestr(name,data); records.append(info)
                print(f'  OK {len(data)} bytes {info["sha256"]} {info["preflight"]}',flush=True)
            except Exception as exc:
                failures.append({'path':name,'url':url,'required':required,'error':str(exc)})
                print(f'  FAILED {name}: {exc}',flush=True)
        z.writestr('manifest.json',json.dumps({'scope':list(CODES),'unfiltered':True,'records':records,'failures':failures},indent=2,ensure_ascii=False)+'\n')
        z.write(pathlib.Path(__file__),'acquire_eurostat_charging.py')
    with zipfile.ZipFile(out) as z:
        if z.testzip() is not None: raise RuntimeError('ZIP CRC failure')
        for record in records:
            if sha(z.read(record['path']))!=record['sha256']: raise RuntimeError('ZIP SHA mismatch')
    print(f'ARCHIVE={out}\nSHA256={sha(out.read_bytes())}\nACQUIRED={len(records)}/{len(jobs)}',flush=True)
    if any(f['required'] for f in failures):
        print('ACQUISITION_PARTIAL: preserve and return archive'); return 2
    print('ACQUISITION_PASS: source files only; S04-S09 pending'); return 0

if __name__=='__main__':
    raise SystemExit(main())
