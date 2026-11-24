#!/usr/bin/env python3
"""Download publicly linked CIF MED / theoretical margin reports for source QA.

No login, subscriptions, Actions, SQL, or publication of downloaded content.
The output is a private source-review handoff, not a licensed dataset or S09.
"""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import html.parser
import json
import re
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

MIMIT = 'https://osservaprezzi.mise.gov.it/garante-per-la-sorveglianza-dei-prezzi/monitoraggi-2/carburanti/'
INDEXES = {
    'mimit_monthly': MIMIT + 'approfondimenti-mensili-carburanti',
    'mimit_quarterly': MIMIT + 'relazione-trimestrale-carburanti',
}
EXTRA = {
    'figisc_monthly_2000_2024': (
        'https://www.figisc.it/blog/2024/06/23/andamento-greggio-raffinati-e-prezzi-italia-mase-dati-mensili-2000-2024/',
        'https://www.figisc.it/wp-content/plugins/download-attachments/includes/download.php?id=38684'),
    'figisc_annual_1996_2022': (
        'https://www.figisc.it/blog/2023/01/08/quotazioni-e-prezzi-italia-ministero-medie-annuali-1996-2022/',
        'https://www.figisc.it/wp-content/plugins/download-attachments/includes/download.php?id=36338'),
    'figisc_monthly_2011_2026': (
        'https://www.figisc.it/blog/2026/11/15/mercati-internazionali-prezzi-e-raffinazione-gennaio-2011-ottobre-2026/',
        'https://www.figisc.it/wp-content/uploads/2026/11/MERCATI-INTERNAZIONALI-2011-2026.pdf'),
    'figisc_annual_daily_graphs_2000_2024': (
        'https://www.figisc.it/blog/2024/08/13/fondamentali-di-mercato-prezzi-e-fattori-dati-01-01-2000-31-07-2024/',
        'https://www.figisc.it/wp-content/uploads/2024/08/DINAMICHE-FONDAMENTALI-MERCATO-E-PREZZI-BENZINA-E-GASOLIO-GEN_2000_LUG_2024.pdf'),
}
LEGAL = 'https://osservaprezzi.mise.gov.it/strumenti-per-l-utente/note-legali'
HOSTS = {'osservaprezzi.mise.gov.it', 'garanteprezzi.mise.gov.it', 'www.mimit.gov.it', 'mimit.gov.it',
         'www.figisc.it', 'figisc.it'}
MAX_BYTES = 100 * 1024**2
MIN_COUNTS = {'mimit_monthly': 32, 'mimit_quarterly': 24}  # observed Oct 2026 indexed coverage, not a cap


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')


def normalize_label(label):
    return ' '.join(unicodedata.normalize('NFKC', label).casefold().split())


def allowed(url):
    p = urllib.parse.urlsplit(url)
    return p.scheme == 'https' and p.hostname in HOSTS and not p.username and not p.password and p.port in (None, 443)


class AnchorParser(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.href, self.parts = [], None, []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.href = dict(attrs).get('href')
            self.parts = []

    def handle_data(self, data):
        if self.href is not None:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == 'a' and self.href is not None:
            self.links.append((self.href, ' '.join(''.join(self.parts).split())))
            self.href, self.parts = None, []


def discover(data, base, family):
    parser = AnchorParser()
    parser.feed(data.decode('utf-8-sig', errors='replace'))
    selected, excluded = {}, {}
    for href, label in parser.links:
        url = urllib.parse.urldefrag(urllib.parse.urljoin(base, href))[0]
        # The explicit document anchor matters: ignore navigation and unrelated PDFs.
        lab = normalize_label(label)
        if family == 'mimit_monthly':
            match = lab.startswith('approfondimento mensile carburanti')
            include = match
        elif family == 'mimit_quarterly':
            match = lab.startswith('relazione trimestrale periodo') or lab.startswith('tabelle e grafici periodo')
            include = lab.startswith('relazione trimestrale periodo') or ('generale' in lab and 'nord 1' in lab)
        else:
            raise ValueError('Unknown source family')
        if not match:
            continue
        if not allowed(url):
            raise ValueError(f'Unexpected document host for {label}: {url}')
        if not re.search(r'\.pdf(?:$|[?])', url, re.I):
            # Do not silently omit a new endpoint format; the actual response will be validated as PDF.
            pass
        (selected if include else excluded)[url] = label
    return selected, excluded


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl):
            raise ValueError('Redirect outside public source allowlist: ' + newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def validate(data, kind):
    if kind == 'pdf':
        if not data.startswith(b'%PDF-') or b'%%EOF' not in data[-8192:]:
            raise ValueError('Response is not a complete PDF (possible HTML/error page)')
    elif kind == 'html':
        if b'<html' not in data[:65536].lower() and b'<!doctype html' not in data[:65536].lower():
            raise ValueError('Response is not an HTML source index')
    else:
        raise ValueError('Unknown source file type')


def download(url, kind, retries=3):
    if not allowed(url):
        raise ValueError('URL outside allowlist: ' + url)
    opener = urllib.request.build_opener(SafeRedirect())
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'WDS-University-Research/1.0',
                                                       'Accept': 'application/pdf' if kind == 'pdf' else 'text/html',
                                                       'Accept-Encoding': 'identity'})
            with opener.open(req, timeout=90) as r:
                if not allowed(r.geturl()):
                    raise ValueError('Unexpected final URL')
                data = r.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    raise ValueError('Source document exceeds 100 MiB safety cap')
                expected = r.headers.get('Content-Length')
                if expected and int(expected) != len(data):
                    raise ValueError('Incomplete HTTP body')
                validate(data, kind)
                return data, {'requested_url': url, 'final_url': r.geturl(), 'http_status': r.status,
                              'content_type': r.headers.get('Content-Type'), 'last_modified': r.headers.get('Last-Modified'),
                              'retrieved_at_utc': now(), 'size_bytes': len(data), 'sha256': sha(data)}
        except (OSError, urllib.error.URLError, ValueError) as exc:
            if attempt + 1 == retries:
                raise
            print(f'  retry {attempt+1}/{retries-1}: {type(exc).__name__}: {exc}', flush=True)
            time.sleep(2 ** attempt)


def collect(root):
    root.mkdir(parents=True, exist_ok=False)
    records, errors, coverage = [], [], {}
    def capture(url, family, label, kind):
        ext = '.pdf' if kind == 'pdf' else '.html'
        path = Path('raw') / family / (sha(url.encode())[:24] + ext)
        print(f'GET {family}: {label}', flush=True)
        try:
            data, meta = download(url, kind)
            dest = root / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            records.append(dict(meta, family=family, link_label=label, relative_path=path.as_posix(), kind=kind))
            print(f'  OK {len(data):,} bytes {meta["sha256"][:16]}', flush=True)
            return data
        except Exception as e:
            errors.append({'family': family, 'url': url, 'label': label, 'kind': kind, 'error': str(e)})
            print(f'  FAILED: {e}', flush=True)
            return None
    for family, index in INDEXES.items():
        html_bytes = capture(index, family, 'public index snapshot', 'html')
        if html_bytes is None:
            continue
        try:
            selected, excluded = discover(html_bytes, records[-1]['final_url'], family)
        except Exception as e:
            errors.append({'family': family, 'url': index, 'error': str(e)})
            continue
        coverage[family] = {'selected': [{'url': u, 'label': l} for u, l in selected.items()],
                            'excluded_regional_only': [{'url': u, 'label': l} for u, l in excluded.items()]}
        if len(selected) < MIN_COUNTS[family]:
            errors.append({'family': family, 'url': index, 'error': f'Only {len(selected)} links discovered; earlier public index showed at least {MIN_COUNTS[family]}. Review missing links.'})
        for url, label in selected.items():
            capture(url, family, label, 'pdf')
    capture(LEGAL, 'mimit_legal', 'public legal notice', 'html')
    for family, (article, pdf) in EXTRA.items():
        capture(article, family, 'source article', 'html')
        capture(pdf, family, 'published historical analytical report', 'pdf')
    inventory = {'status': 'SOURCE_ACQUISITION_FOR_REVIEW_ONLY', 'created_at_utc': now(),
                 'files': records, 'discovered_links': coverage, 'errors': errors,
                 'scope': 'Publicly accessible reports, not a commercial assessment feed. Excluded quarterly regional-only supplements remain indexed. No S03/S09 certification or redistribution permission asserted.'}
    (root/'manifest.json').write_text(json.dumps(inventory, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    files = sorted(p for p in root.rglob('*') if p.is_file())
    (root/'SHA256SUMS.txt').write_text(''.join(f'{sha(p.read_bytes())}  {p.relative_to(root).as_posix()}\n' for p in files), encoding='utf-8')
    return inventory


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, default=Path.home()/'WDS_CIF_MED_SOURCE_HANDOFF.zip')
    args = p.parse_args()
    dest = args.out.resolve()
    if dest.exists():
        p.error('Output already exists; choose another --out or move the previous archive')
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='wds_cif_med_', dir=dest.parent) as tmp:
        root = Path(tmp)/'source_review'
        result = collect(root)
        temporary = dest.with_suffix(dest.suffix+'.partial')
        try:
            with zipfile.ZipFile(temporary, 'w', zipfile.ZIP_DEFLATED, allowZip64=True) as z:
                for f in sorted(root.rglob('*')):
                    if f.is_file():
                        z.write(f, f.relative_to(root).as_posix())
            with zipfile.ZipFile(temporary) as z:
                if z.testzip() is not None:
                    raise ValueError('Handoff ZIP integrity failure')
            temporary.replace(dest)
        finally:
            temporary.unlink(missing_ok=True)
    print(f'SOURCE HANDOFF: {dest}\nFiles: {len(result["files"])}; issues: {len(result["errors"])}', flush=True)
    if result['errors']:
        print('PARTIAL SOURCE HANDOFF: send ZIP for review; errors are preserved, not treated as successful downloads.', flush=True)
        return 2
    print('DOWNLOADS COMPLETE; source and licensing review, extraction and SQL certification still pending.', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
