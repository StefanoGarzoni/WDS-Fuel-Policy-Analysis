#!/usr/bin/env python3
"""Local fixture coverage of split matrix candidate; no SQL Server claims."""
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
import cat4_split_matrix_gate as m


class MatrixTests(unittest.TestCase):
    def test_exact_decimal(self):
        expected = {' 0.0000 p ':'0', '1e-13':None, '1e26':None,
                    '1.2345678901230':'1.234567890123',
                    '99999999999999999999999999.123456789012':'99999999999999999999999999.123456789012',
                    '-2.0':'-2', '1e-12':'0.000000000001'}
        for token,value in expected.items():
            with self.subTest(token=token):
                self.assertEqual(m.classify(token),(True,token.encode(),value))
        self.assertEqual(m.classify(': u'),(False,b': u',None))

    def test_invalid_runs(self):
        for runs,width in [([[0,':']],0),([[True,':']],1),([[2,':']],1),([[1,':']],2),([[1,':'],[1,':']],2),([[1,'oops']],1)]:
            with self.subTest(runs=runs),self.assertRaises(ValueError):
                m.pieces(1,2,runs,width)

    def test_roundtrip_and_negative(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data.jsonl.gz'
            h={'code':'nama_10r_2hhinc','dimensions':['freq','geo'],'axis_native':['2020 ','2021 ','2022 ','2023 ','2024 '],'axis_name':'TIME_PERIOD','archive_sha256':'55843ef4d00d3be7fcb720bb1310bcef2b7675441900a55ba037956da0a74ff1','data_sha256':'b'*64,'metadata_sha256':'c'*64,'metadata_archive_sha256':'d'*64}
            rows=[[2,'A,IT',[[2,': '],[1,'0 p'],[1,'1.1234567890123'],[1,'5 ']]],[3,'A,DE',[[1,'1.1 '],[2,': u'],[2,'-2.0 ']]]]
            raw='freq,geo\\TIME_PERIOD\t'+'\t'.join(h['axis_native'])+'\n'+''.join(key+'\t'+'\t'.join(v for n,v in rs for _ in range(n))+'\n' for _,key,rs in rows)
            qa={**h,'axis_columns':5,'series':2,'counts':{'numeric':6,'missing':4},'runs':{'missing':2},'matrix_sha256':hashlib.sha256(raw.encode()).hexdigest()}
            with gzip.open(p,'wt',encoding='utf-8') as f:
                for x in [h,*rows]:f.write(json.dumps(x)+'\n')
            c=sqlite3.connect(':memory:')
            try:
                c.execute('PRAGMA foreign_keys=ON')
                for sql in m.ddl(False):c.execute(sql)
                a=m.load(c,p,qa,1,False);b=m.verify(c,p,qa,1)
                self.assertEqual(a,b['counts']);self.assertEqual(b,m.verify(c,p,qa,1))
                self.assertEqual(a,{'series':2,'numeric':6,'missing':4,'missing_runs':2,'unprojectable':1,'study_numeric':6})
                self.assertEqual(c.execute('SELECT COUNT(*) FROM numeric_direct').fetchone()[0],6)
                for sql in ["UPDATE numeric_cell SET projected='1' WHERE fid=1 AND row_id=2 AND pos=3", "UPDATE missing_run SET last_pos=3 WHERE fid=1 AND row_id=2", "UPDATE numeric_cell SET raw_token=X'39' WHERE fid=1 AND row_id=2 AND pos=3"]:
                    with self.subTest(sql=sql):
                        c.execute(sql)
                        with self.assertRaises(ValueError):m.verify(c,p,qa,1)
                        c.rollback()
                self.assertEqual(b,m.verify(c,p,qa,1))
                with self.assertRaises(ValueError):m.load(c,p,qa,1,False)
            finally:c.close()


if __name__=='__main__':unittest.main(verbosity=2)
