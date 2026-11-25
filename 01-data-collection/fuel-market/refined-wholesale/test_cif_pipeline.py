"""Contract tests and optional real-source regression; no SQL claim."""
import csv, gzip, io, json, os, tempfile, unittest
from decimal import Decimal
from pathlib import Path
from run_cif_sql_local import preflight, expected_views, EXPORTS, ARCHIVE_SHA, SHA

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
ARCHIVE=Path(os.environ.get('WDS_CIF_ARCHIVE',str(Path.home()/'WDS_CIF_MED_SOURCE_HANDOFF.zip')))

class ContractTests(unittest.TestCase):
    def test_reject_changed_archive(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/'bad.zip';f.write_bytes(b'not an original archive')
            with self.assertRaisesRegex(ValueError,'SHA mismatch'):preflight(ROOT,f)
    def test_agreement_is_not_first_wins(self):
        base=dict(source_id='FUEL_MARKET__REFINED_WHOLESALE',series='example',product='petrol',market='Mediterranean',service='not_specified',frequency='M',period_start='2024-01-01',period_end='2024-01-31',unit='EUR/L',dataset='wholesale',value=Decimal('.55'))
        g,j=expected_views([base,dict(base,value=Decimal('.56'))]);self.assertEqual(len(g),1);self.assertEqual(next(iter(g))[-4:],(2,Decimal('.55'),Decimal('.56'),None));self.assertFalse(j)
    def test_same_report_join_does_not_cross_vintages(self):
        q=dict(source_id='FUEL_MARKET__REFINED_WHOLESALE',series='MIMIT_MONTHLY_CIF_MED',product='petrol',market='Mediterranean',service='not_specified',frequency='M',period_start='2024-01-01',period_end='2024-01-31',unit='EUR/L',dataset='wholesale',value=Decimal('.55'),observation_id='q',source_snapshot_sha256='a')
        m=dict(q,source_id='FUEL_MARKET__RETAIL_MARGINS',series='MIMIT_MONTHLY_THEORETICAL_MARGIN',dataset='margin',observation_id='m',value=Decimal('.20'),market='IT')
        self.assertEqual(len(expected_views([q,m])[1]),1)
        self.assertEqual(len(expected_views([q,dict(m,source_snapshot_sha256='b')])[1]),0)
        self.assertEqual(len(expected_views([q,dict(m,series='MIMIT_QUARTERLY_THEORETICAL_MARGIN')])[1]),0)
    def test_duplicate_component_is_rejected(self):
        q=dict(source_id='FUEL_MARKET__REFINED_WHOLESALE',series='MIMIT_MONTHLY_CIF_MED',product='petrol',market='Mediterranean',service='not_specified',frequency='M',period_start='2024-01-01',period_end='2024-01-31',unit='EUR/L',dataset='wholesale',value=Decimal('.55'),observation_id='q',source_snapshot_sha256='a')
        with self.assertRaisesRegex(ValueError,'Ambiguous'):expected_views([q,dict(q,observation_id='q2')])
    @unittest.skipUnless(ARCHIVE.is_file(),'Original archive not available')
    def test_real_archive_and_exports(self):
        rows,originals,hashes=preflight(ROOT,ARCHIVE);g,j=expected_views(rows)
        self.assertEqual(len(rows),3875);self.assertEqual(len(originals),38);self.assertEqual(len(g),2080);self.assertEqual(len(j),1042)
        self.assertEqual(SHA(ARCHIVE.read_bytes()),ARCHIVE_SHA)
        self.assertEqual({k:(v['rows'],v['csv_sha256']) for k,v in hashes.items()},EXPORTS)
        for r in rows:
            if r['frequency']=='PARTIAL_Y':self.assertEqual(str(r['period_end']),'2024-07-31')
        self.assertEqual({r['period_start'].isoformat() for r in rows if r['series'].startswith('MIMIT')},{f'{y}-{m:02d}-01' for y in range(2022,2027) for m in range(1,13) if (y,m)<=(2026,10)})
if __name__=='__main__':unittest.main()
