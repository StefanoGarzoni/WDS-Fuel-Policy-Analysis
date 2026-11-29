"""Inventory the primary chart embedded in each acquired IEA HTML page.
Never execute chart JavaScript; retain native CSV tokens and chart options separately.
This is an acquisition/profile checkpoint, not an analytically harmonized dataset.
"""
import argparse
import csv
import hashlib
import io
import json
from html.parser import HTMLParser
from pathlib import Path
from zipfile import ZipFile


def sha(data):
    return hashlib.sha256(data).hexdigest()


class ChartParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.primary = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'm-chart-block' in a.get('class', '').split() and a.get('data-chart-listing') == '0':
            self.primary.append(a)


def profile(archive, output):
    output.mkdir(parents=True, exist_ok=True)
    charts = []
    with ZipFile(archive) as z:
        if z.testzip() is not None:
            raise ValueError('Archive CRC failure')
        manifest = json.loads(z.read('manifest.json'))
        objects = {r['path']: r for r in manifest['results'] if r['status'] == 'OK'}
        if len(objects) != sum(r['status'] == 'OK' for r in manifest['results']):
            raise ValueError('Repeated successful manifest path')
        for name, r in objects.items():
            data = z.read(name)
            if sha(data) != r['sha256'] or len(data) != r['bytes']:
                raise ValueError('Object mismatch: ' + name)
        for name, r in sorted(objects.items()):
            if not name.startswith('raw/chart_pages/'):
                continue
            p = ChartParser()
            p.feed(z.read(name).decode('utf-8'))
            if len(p.primary) != 1:
                raise ValueError('Expected one primary chart: ' + name)
            a = p.primary[0]
            slug = Path(name).stem
            chart_id = a['data-chart-identifier']
            native_csv = a.get('data-chart-csv', '')
            options = a.get('data-chart-chartoptions', '')
            delimiter = ';' if ';' in native_csv else ','
            rows = list(csv.reader(io.StringIO(native_csv), delimiter=delimiter))
            matrix = len(rows) > 1 and len(rows[0]) > 1
            config = json.loads(options.replace('\\"', '"')) if options.strip() else {}
            series = config.get('series', [])
            points = sum(len(s.get('data', [])) for s in series)
            if not matrix and not points:
                raise ValueError('No embedded data: ' + name)
            # Write decoded attributes unchanged, preserving both representations.
            dest = output / slug
            dest.mkdir(exist_ok=True)
            for key, value in [('native_csv.txt', native_csv), ('native_options.txt', options)]:
                (dest / key).write_bytes(value.encode('utf-8'))
            (dest / 'chart_attributes.json').write_bytes((json.dumps(a, ensure_ascii=False, sort_keys=True, indent=2)+'\n').encode())
            charts.append(dict(path=name, url=r['url'], html_sha256=r['sha256'], chart_id=chart_id,
                               embedded_csv_matrix=matrix, csv_sha256=sha(native_csv.encode()),
                               delimiter=delimiter, csv_rows=len(rows), csv_widths=sorted({len(x) for x in rows}),
                               csv_value_positions=sum(max(0,len(x)-1) for x in rows[1:]) if matrix else 0,
                               options_sha256=sha(options.encode()), options_series=len(series), options_points=points,
                               unit_label=a.get('data-chart-units',''), download_csv_flag=a.get('data-chart-downloadcsv',''),
                               chart_credit=a.get('data-chart-credit','')))
    result=dict(archive_sha256=sha(archive.read_bytes()), manifest_objects_verified=len(objects),
                primary_charts=len(charts), csv_matrices=sum(c['embedded_csv_matrix'] for c in charts),
                options_only=sum(not c['embedded_csv_matrix'] and c['options_points']>0 for c in charts),
                mixed_representations=sum(c['embedded_csv_matrix'] and c['options_points']>0 for c in charts),
                csv_value_positions=sum(c['csv_value_positions'] for c in charts),
                options_points=sum(c['options_points'] for c in charts), charts=charts,
                limitations='Native data inventory only; units, axes, categories, duplicate labels, ragged rows, projections and non-comparable source scopes require semantic QA.')
    (output/'chart_inventory.json').write_bytes((json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
    print(json.dumps({k:v for k,v in result.items() if k!='charts'},ensure_ascii=False))


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a=p.parse_args()
    profile(a.archive, a.output)
