"""Download four remaining official Credit & Mobility originals for review only."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit
from urllib.request import Request, urlopen
import zipfile
import fitz

HOSTS = ('unrae.it', 'www.unrae.it', 'gw173.unrae.it')
TARGETS = {
    6483: ('2023-11-09', 'Osservatorio Credit & Mobility - 202309 v1.8_654ba60253d9a.pdf'),
    6758: ('2024-06-17', 'Osservatorio Credit & Mobility - 202406_666fe65400b4c.pdf'),
    6956: ('2024-12-03', 'Osservatorio Credit & Mobility - 9 mesi 2024_687df483b8f62.pdf'),
    7253: ('2025-07-21', 'Osservatorio Credit  Mobility - 4 mesi 2025_687df69d817eb.pdf'),
}
LIMIT = 40 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode_url(url):
    p = urlsplit(url)
    require(p.scheme == 'https' and p.hostname in HOSTS and not p.username and not p.password and p.port in (None, 443), 'unexpected host')
    return urlunsplit((p.scheme, p.netloc, quote(p.path, safe='/%'), p.query, ''))


def fetch(url, article):
    url = encode_url(url)
    with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Referer': article}), timeout=30) as response:
        final = encode_url(response.geturl())
        data = response.read(LIMIT + 1)
        require(0 < len(data) <= LIMIT and data.startswith(b'%PDF-'), 'invalid PDF or size')
        return data, final, response.headers.get('Content-Type', '')


def review_pdf(data):
    with fitz.open(stream=data, filetype='pdf') as doc:
        require(not doc.needs_pass and 0 < len(doc) <= 300, 'invalid PDF page census')
        title = ' '.join(doc[i].get_text().strip() for i in range(min(3, len(doc))))[:800]
        cover = doc[0].get_pixmap(matrix=fitz.Matrix(.7, .7), alpha=False).tobytes('png')
        return len(doc), title, cover


def recover(out, downloader=fetch):
    out.mkdir(parents=True, exist_ok=False)
    records, errors, payload = [], [], {}
    for article_id, (date, name) in TARGETS.items():
        article = f'https://unrae.it/pubblicazioni/osservatorio-credit-mobility/{article_id}/osservatorio-credit-mobility'
        for host in HOSTS:
            raw = f'https://{host}/files/{name}'
            url = encode_url(raw)
            try:
                data, final, mime = downloader(url, article)
                pages, title, cover = review_pdf(data)
                digest = sha(data)
                pdf_path, cover_path = f'pdf/{digest}.pdf', f'cover/{digest}.png'
                payload[pdf_path], payload[cover_path] = data, cover
                records.append(dict(article_id=article_id, article_url=article, listed_publication_date_hint=date,
                    requested_url=url, final_url=final, retrieved_at=dt.datetime.now(dt.timezone.utc).isoformat(),
                    mime=mime, bytes=len(data), sha256=digest, pages=pages, title_excerpt=title,
                    member_path=pdf_path, cover_path=cover_path, cover_sha256=sha(cover)))
                break
            except Exception as exc:
                errors.append(dict(article_id=article_id, url=url, error=str(exc)[:300]))
    manifest = dict(scope='QUARANTINE_UNREVIEWED_ORIGINALS; not loaded or published', article_ids=list(TARGETS), records=records, errors=errors)
    body = (json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode('utf-8')
    (out / 'acquisition_manifest.json').write_bytes(body)
    archive = out / 'WDS_UNRAE_CREDIT_OTHER_EDITIONS_RETRY.zip'
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for name, data in sorted(payload.items()):
            z.writestr(name, data)
        z.writestr('acquisition_manifest.json', body)
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None, 'ZIP CRC')
        require(all(sha(z.read(x['member_path'])) == x['sha256'] and sha(z.read(x['cover_path'])) == x['cover_sha256'] for x in records), 'member hash')
    print('RETRY_COMPLETE', 'ARTICLES='+str(len(records)), 'PDF_IDENTITIES='+str(len({x['sha256'] for x in records})), 'FAILED_ATTEMPTS='+str(len(errors)), 'SHA256='+sha(archive.read_bytes()), str(archive))
    return manifest


def self_test():
    from tempfile import TemporaryDirectory
    from unittest.mock import patch
    for _, name in TARGETS.values():
        raw = 'https://unrae.it/files/' + name
        encoded = encode_url(raw)
        assert ' ' not in encoded and '&' not in encoded
        assert encode_url(encoded) == encoded
    for bad in ('http://unrae.it/a.pdf', 'https://evil.example/a.pdf'):
        try:
            encode_url(bad)
        except ValueError:
            pass
        else:
            raise AssertionError('unsafe URL accepted')
    with fitz.open() as doc:
        doc.new_page().insert_text((50, 50), 'Synthetic test only')
        data = doc.tobytes()
    def fake(url, article):
        assert ' ' not in url and '&' not in url
        if '/6956/' in article or urlsplit(url).hostname == HOSTS[0]:
            raise OSError('synthetic failure')
        return data, url, 'application/pdf'
    with TemporaryDirectory() as tmp:
        m = recover(Path(tmp)/'result', fake)
        assert len(m['records']) == 3 and len(m['errors']) == 6
        assert len({x['sha256'] for x in m['records']}) == 1
    print('RETRY_SELF_TEST_PASS')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path)
    p.add_argument('--self-test', action='store_true')
    args = p.parse_args()
    if args.self_test:
        self_test()
    else:
        require(args.out is not None, '--out required')
        recover(args.out)
