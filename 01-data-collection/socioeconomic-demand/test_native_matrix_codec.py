#!/usr/bin/env python3
import prepare_eurostat_native as p
x=[': ',': ',': @C','0 ','0 ','0 p',' 0 ','1.00','1.0','1.0']
assert p.unpack(p.pack(x),len(x))==x
for r,n in [([[0,'0']],1),([[2,'0']],1),([[1,'0']],2),([[True,'0']],1),([[1,None]],1),([[-1,'0']],1)]:
    try:p.unpack(r,n)
    except ValueError:pass
    else:raise AssertionError(r)
print('MATRIX_FIXTURES_7_PASS')
