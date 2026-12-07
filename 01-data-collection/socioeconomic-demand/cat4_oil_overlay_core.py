"""Exact per-series fingerprints for the frozen and candidate oil vintages."""
import collections, gzip, hashlib, io, re
from decimal import Decimal
from functools import lru_cache

SOURCE='FUEL_MARKET__OIL_IMPORTS_STOCKS'
DIM={'nrg_stk_oilm':b'freq,stk_flow,siec,unit,geo','nrg_ti_oilm':b'freq,siec,partner,unit,geo'}
TOKEN=re.compile(rb'(:|[+-]?\d+(?:\.\d+)?)(?:\s+([^\s]+))?\Z')

def req(ok,msg):
    if not ok:raise ValueError(msg)

def axis(f,code):
    h=f.readline().rstrip(b'\r\n').split(b'\t');req(h[0]==DIM[code]+b'\\TIME_PERIOD','oil axis DSD')
    months=[x.strip() for x in h[1:]]
    req(months and len(months)==len(set(months)) and all(re.fullmatch(rb'\d{4}-(0[1-9]|1[0-2])',x) for x in months),'oil axis periods')
    return months

def native_rows(f,months):
    for ordinal,line in enumerate(f,2):
        key,sep,cells=line.rstrip(b'\r\n').partition(b'\t')
        req(sep and cells.count(b'\t')==len(months)-1,'oil matrix width')
        yield key,ordinal,cells

@lru_cache(maxsize=131072)
def token(raw):
    m=TOKEN.fullmatch(raw.strip());req(m is not None,'oil token')
    text,flag=m[1],m[2] or b''
    if text==b':':return None
    req(flag in (b'',b'p'),'oil numeric flag')
    d=Decimal(text.decode('ascii'));req(d.is_finite() and abs(d)<10**24,'oil magnitude')
    fixed=format(d if d else Decimal(0),'.6f');req(Decimal(fixed)==d,'oil decimal precision')
    return text,flag,fixed.encode('ascii')

def dimensions(code,key):
    parts=key.split(b',');req(len(parts)==5 and parts[0]==b'M' and parts[3]==b'THS_T' and all(parts),'oil key')
    _,a,b,unit,geo=parts;flow,product,partner=(a,b,b'') if code=='nrg_stk_oilm' else (b'',a,b)
    dims=(geo,product,unit,flow,partner)
    req(all(x.isascii() and b'|' not in x and b'\n' not in x for x in dims),'oil dimension encoding')
    return dims

def fingerprint(code,key,old_no,new_no,old_cells,new_cells,months,delta):
    """All raw tokens compared; every changed coordinate must consume one exact delta row."""
    dims=dimensions(code,key);suffix=b'|'+b'|'.join(dims);old_lines=[];new_lines=[];counts=collections.Counter();k=key.decode('ascii')
    for month,o,n in zip(months,old_cells,new_cells,strict=True):
        old=token(o);new=token(n);period=month+b'-01'
        changed=o!=n
        if changed:
            r=delta.pop((k,period.decode('ascii')),None)
            req(r is not None,'unregistered raw change '+k+' '+period.decode())
            req(r['old_raw_cell'].encode()==o and r['new_raw_cell'].encode()==n and int(r['old_tsv_row'])==old_no and int(r['new_tsv_row'])==new_no,'delta coordinate mismatch')
            kind='missing_to_numeric' if old is None else 'numeric_value_change'
            req(new is not None and (old is None or Decimal(old[0].decode())!=Decimal(new[0].decode())) and r['change_kind']==kind and b'2026-07'<=month<=b'2026-10','delta transition mismatch')
            counts[kind]+=1
        else:counts['identical_raw_cell']+=1
        if old is not None:
            old_lines.append(b'|'.join((period,*old,str(old_no).encode(),b'O'))+suffix)
        if new is not None:
            new_lines.append(b'|'.join((period,*new,str(new_no if changed else old_no).encode(),b'N' if changed else b'O'))+suffix)
    def result(lines):return (k,len(lines),hashlib.sha256(b'\n'.join(lines)).hexdigest()) if lines else None
    counts.update({'old_numeric':len(old_lines),'new_numeric':len(new_lines),'positions':len(months)})
    return result(old_lines),result(new_lines),counts

def selftest():
    months=[b'2025-12',b'2026-07',b'2026-08',b'2026-09'];key=b'M,S,P,THS_T,IT'
    old=[b'0 ',b': ',b'1.2 p',b': '];new=[b'0 ',b'0.0',b'-2 p',b': ']
    def record(a,b,kind):return {'old_raw_cell':a.decode(),'new_raw_cell':b.decode(),'old_tsv_row':'2','new_tsv_row':'8','change_kind':kind}
    delta={(key.decode(),'2026-07-01'):record(old[1],new[1],'missing_to_numeric'),(key.decode(),'2026-08-01'):record(old[2],new[2],'numeric_value_change')}
    a,b,c=fingerprint('nrg_stk_oilm',key,2,8,old,new,months,dict(delta))
    assert a[1]==2 and b[1]==3 and c['identical_raw_cell']==2 and c['missing_to_numeric']==c['numeric_value_change']==1
    expected=b'2025-12-01|0||0.000000|2|O|IT|P|THS_T|S|\n2026-07-01|0.0||0.000000|8|N|IT|P|THS_T|S|\n2026-08-01|-2|p|-2.000000|8|N|IT|P|THS_T|S|'
    assert hashlib.sha256(expected).hexdigest()==b[2]
    for d,changed in [({},new),(delta,[*new[:-1],b'0'])]:
        try:fingerprint('nrg_stk_oilm',key,2,8,old,changed,months,dict(d))
        except ValueError:pass
        else:raise AssertionError('unregistered delta accepted')
    assert token(b'-0.0')==(b'-0.0',b'',b'0.000000')
    z=io.BytesIO(b'freq,stk_flow,siec,unit,geo\\TIME_PERIOD\t2026-07 \t2026-08\n'+key+b'\t0\t: \n');m=axis(z,'nrg_stk_oilm');assert list(native_rows(z,m))==[(key,2,b'0\t: ')]
    print('OIL_OVERLAY_CORE_FIXTURES_PASS',flush=True)

if __name__=='__main__':selftest()
