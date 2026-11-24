import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from collect_cif_med_sources import allowed, discover, validate, collect, sha, INDEXES, EXTRA, LEGAL

BASE = INDEXES['mimit_monthly']
PDF = b'%PDF-1.4\nsynthetic fixture only\n%%EOF\n'

class SourceCollectorTests(unittest.TestCase):
    def test_monthly_link_nested_markup_deduplication(self):
        html = b'''<html><a href="/report.pdf"><span>Approfondimento mensile carburanti</span> - gennaio 2024</a><a href="/report.pdf">Approfondimento mensile carburanti - gennaio 2024</a><a href="/nav">Approfondimenti mensili carburanti</a></html>'''
        selected, excluded = discover(html, BASE, 'mimit_monthly')
        self.assertEqual(len(selected), 1)
        self.assertFalse(excluded)

    def test_quarterly_general_selected_regional_excluded(self):
        html = b'''<html><a href="/main.pdf">Relazione trimestrale periodo gennaio - marzo 2026</a><a href="/general.pdf">Tabelle e grafici periodo gennaio - marzo 2026 Generale e Nord 1</a><a href="/north.pdf">Tabelle e grafici periodo gennaio - marzo 2026 Nord 2</a></html>'''
        selected, excluded = discover(html, BASE, 'mimit_quarterly')
        self.assertEqual((len(selected),len(excluded)),(2,1))

    def test_non_public_host_rejected(self):
        self.assertFalse(allowed('https://osservaprezzi.mise.gov.it.example.com/file.pdf'))
        self.assertFalse(allowed('https://u:p@www.figisc.it/file.pdf'))
        with self.assertRaises(ValueError):
            discover(b'<a href="https://example.com/a.pdf">Approfondimento mensile carburanti</a>',BASE,'mimit_monthly')

    def test_invalid_pdf_rejected(self):
        validate(PDF,'pdf')
        for invalid in (b'<html>error</html>', b'%PDF-1.7\ntruncated'):
            with self.assertRaises(ValueError): validate(invalid,'pdf')

    def test_partial_source_handoff_has_hashes_and_explicit_errors(self):
        def fake(url, kind):
            if url==INDEXES['mimit_monthly']:
                data=b'<html><a href="/a.pdf">Approfondimento mensile carburanti - gennaio 2024</a></html>'
            elif url==INDEXES['mimit_quarterly']:
                raise OSError('simulated inaccessible index')
            else:
                data=PDF if kind=='pdf' else b'<html>synthetic</html>'
            return data, {'requested_url':url,'final_url':url,'sha256':sha(data),'size_bytes':len(data)}
        with tempfile.TemporaryDirectory() as td, patch('collect_cif_med_sources.download',side_effect=fake):
            root=Path(td)/'review'
            r=collect(root)
            self.assertTrue(r['errors'])
            self.assertEqual(r['status'],'SOURCE_ACQUISITION_FOR_REVIEW_ONLY')
            for line in (root/'SHA256SUMS.txt').read_text().splitlines():
                h, path=line.split('  ',1)
                self.assertEqual(h,sha((root/path).read_bytes()))

if __name__=='__main__': unittest.main()
