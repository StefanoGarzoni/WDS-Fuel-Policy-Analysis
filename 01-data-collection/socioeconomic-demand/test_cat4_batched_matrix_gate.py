#!/usr/bin/env python3
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
import cat4_split_matrix_gate as m
import cat4_batched_matrix_gate as b


class BatchTests(unittest.TestCase):
    def test_partition_and_sqlite_reassembly(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);path=root/'native.gz'
            h={'code':'nama_10r_2hhinc','dimensions':['freq','geo'],'axis_native':['2020 ','2021 ','2022 '],'axis_name':'TIME_PERIOD','archive_sha256':'55843ef4d00d3be7fcb720bb1310bcef2b7675441900a55ba037956da0a74ff1','data_sha256':'b'*64,'metadata_sha256':'c'*64,'metadata_archive_sha256':'d'*64}
            rows=[[2,'A,IT',[[2,': '],[1,'0 p']]],[3,'A,DE',[[1,'1.1 '],[2,': u']]],[4,'A,FR',[[3,'-2.0 ']]],[5,'A,ES',[[1,'1.1234567890123'],[2,': ']]]]
            raw=b.header_bytes(h)+''.join(key+'\t'+'\t'.join(v for n,v in rs for _ in range(n))+'\n' for _,key,rs in rows).encode()
            qa={**h,'axis_columns':3,'series':4,'counts':{'numeric':6,'missing':6},'runs':{'missing':3},'matrix_sha256':hashlib.sha256(raw).hexdigest()}
            with gzip.open(path,'wt',encoding='utf-8') as f:
                for x in [h,*rows]:f.write(json.dumps(x)+'\n')
            header,plan=b.partition(path,qa,root/'parts',limit=6)
            self.assertEqual([(x['first_row'],x['last_row']) for x in plan],[(2,3),(4,5)])
            hashes=[hashlib.sha256(b.header_bytes(header)),hashlib.sha256(b.header_bytes(header))]
            for p in plan:
                c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON')
                try:
                    for stmt in m.ddl(False):c.execute(stmt)
                    loaded=m.load(c,p['path'],p['qa'],1,False,first_row=p['first_row'])
                    for sha in hashes:self.assertEqual(loaded,m.verify(c,p['path'],p['qa'],1,first_row=p['first_row'],whole_sha=sha)['counts'])
                    self.assertEqual(c.execute('SELECT MIN(row_id), MAX(row_id) FROM series').fetchone(),(p['first_row'],p['last_row']))
                finally:c.close()
            self.assertTrue(all(x.hexdigest()==qa['matrix_sha256'] for x in hashes))
            with self.assertRaises(ValueError):b.partition(path,{**qa,'matrix_sha256':'0'*64},root/'bad',limit=6)
            with self.assertRaises(ValueError):b.partition(path,qa,root/'small',limit=2)


if __name__=='__main__':unittest.main(verbosity=2)
