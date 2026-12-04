#!/usr/bin/env python3
"""Offline contract tests; these do not emulate SQL Server or prove the real SQL gate."""
import datetime as dt,io,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import Mock,patch
import load_mase_r9 as l
import run_mase_r9_gate as g

class Contract(unittest.TestCase):
 def test_exact_hash_preserves_blanks_precision_unicode_and_order(self):
  a=('A ',None,'0.0000000000000000000000000000001','è',dt.date(2026,1,1));b=('B','',0)
  self.assertNotEqual(l.rowhash(a),l.rowhash(('A',*a[1:])))
  self.assertNotEqual(l.rowhash(a),l.rowhash(('A ','',*a[2:])))
  self.assertNotEqual(l.rowhash(a),l.rowhash((*a[:2],'0',*a[3:])))
  self.assertEqual(l.fingerprint([l.rowhash(a),l.rowhash(b)]),l.fingerprint([l.rowhash(b),l.rowhash(a)]))
  self.assertNotEqual(l.fingerprint([l.rowhash(a)]),l.fingerprint([l.rowhash(a),l.rowhash(a)]))
 def test_nullable_conversion(self):
  row=dict(sheet_index='',bbox='',original_token='',reference_start='2026-01-01',value_scale='31')
  self.assertEqual(l.typed(list(row),row),(None,None,'',dt.date(2026,1,1),31))
 def test_identity_validation(self):
  scope='family reference_start reference_end grain geo_level geo_code geo_name product_code product_label channel source_unit'.split();values=['test','2026-01-01','2026-01-31','month','country','IT','Italia','code','label','','T'];o=l.ident([l.SOURCE,*values]);v='0.0000000000000000000000000000001'
  r=dict(source_id=l.SOURCE,observation_key=o,fact_value_id=l.ident([o,'numeric',v]),**dict(zip(scope,values)),cell_state='numeric',value=v,value_scale='31');l.verify_row('facts.csv',r)
  with self.assertRaises(ValueError):l.verify_row('facts.csv',{**r,'value':'0'})
  with self.assertRaises(ValueError):l.verify_row('facts.csv',{**r,'value_scale':'0'})
  with self.assertRaises(ValueError):l.verify_row('facts.csv',{**r,'source_id':'OTHER'})
 def test_transaction_success(self):
  c=Mock();expected={'x':{'rows':1}}
  with patch.object(l,'insert_missing',return_value=0),patch.object(l,'readback',return_value=expected):
   r=l.load_once(c,{},expected)
  self.assertEqual(sum(r['inserted'].values()),0);c.commit.assert_called_once();c.rollback.assert_not_called()
 def test_transaction_readback_mismatch(self):
  c=Mock()
  with patch.object(l,'insert_missing',return_value=1),patch.object(l,'readback',return_value={'different':1}):
   with self.assertRaises(ValueError):l.load_once(c,{}, {'expected':1})
  c.commit.assert_not_called();c.rollback.assert_called_once()
 def test_transaction_insert_error(self):
  c=Mock()
  with patch.object(l,'insert_missing',side_effect=RuntimeError('test')):
   with self.assertRaises(RuntimeError):l.load_once(c,{}, {})
  c.commit.assert_not_called();c.rollback.assert_called_once()
 def test_stage_reuse_only_if_pinned(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);(p/'x').write_bytes(b'correct');pin=l.sha(b'correct')
   with patch.object(g,'run') as r:g.step('unused',p,[],{'x':pin});r.assert_not_called()
   (p/'x').write_bytes(b'wrong')
   with self.assertRaises(RuntimeError):g.step('unused',p,[],{'x':pin})
 def test_qa_crlf_cache_reuse(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);b=b'{\n  "rows": 42\n}\n';q=p/'legacy_qa.json';q.write_bytes(b.replace(b'\n',b'\r\n'));c=p/'data.csv';c.write_bytes(b'a,b\n1,2\n')
   with patch.object(g,'run') as r:g.step('unused',p,[],{'data.csv':l.sha(c.read_bytes()),'legacy_qa.json':l.sha(b)});r.assert_not_called()
   self.assertEqual(q.read_bytes(),b)
 def test_qa_crlf_fresh_replay(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'output';b=b'{\n  "rows": 42\n}\n'
   def generate(*args):p.mkdir();(p/'legacy_qa.json').write_bytes(b.replace(b'\n',b'\r\n'))
   with patch.object(g,'run',side_effect=generate):g.step('unused',p,[],{'legacy_qa.json':l.sha(b)})
   self.assertEqual((p/'legacy_qa.json').read_bytes(),b)
 def test_qa_tamper_and_csv_crlf_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);b=b'{\n  "rows": 42\n}\n';q=p/'legacy_qa.json'
   for bad in (b.replace(b'42',b'43').replace(b'\n',b'\r\n'),b.replace(b'\n',b'\r'),b+b' '):
    q.write_bytes(bad);self.assertFalse(g.verify_replay_file(q,l.sha(b)));self.assertEqual(q.read_bytes(),bad)
   c=p/'data.csv';c.write_bytes(b'a,b\r\n1,2\r\n');self.assertFalse(g.verify_replay_file(c,l.sha(b'a,b\n1,2\n')))
   self.assertFalse(g.verify_replay_file(p/'absent.json',l.sha(b)))
 def test_istat_invalid_pin(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'invalid.zip'
   with zipfile.ZipFile(p,'w') as z:z.writestr('manifest.json','{}')
   with self.assertRaises(ValueError):l.verify_istat(p)

if __name__=='__main__':unittest.main(verbosity=2)
