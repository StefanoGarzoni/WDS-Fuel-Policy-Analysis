#!/usr/bin/env python3
import io,tempfile,zipfile
from pathlib import Path
import prepare_istat_native as p
REF=['IT1','D','1.0'];FLOW='F'
DSD=b'<Structure><DataStructure agencyID="IT1" id="D" version="1.0"><Dimension id="FREQ"><Ref agencyID="IT1" id="CL" version="1.0" class="Codelist"/></Dimension></DataStructure><Codelist agencyID="IT1" id="CL" version="1.0"><Code id="A"/></Codelist></Structure>'
def xml(v='0',flag='p',period='2020',freq='A',duplicate=False,extra=''):
    obs=f'<Obs><ObsDimension id="TIME_PERIOD" value="{period}"/>'+('' if v is None else f'<ObsValue value="{v}"/>')+f'<Attributes><Value id="OBS_STATUS" value="{flag}"/></Attributes></Obs>'
    return (f'<GenericData><Header><Ref agencyID="IT1" id="F" version="1.0"/></Header><DataSet><Series><SeriesKey><Value id="FREQ" value="{freq}"/></SeriesKey>{obs}{obs if duplicate else ""}{extra}</Series></DataSet></GenericData>').encode()
def reject(f):
    try:f()
    except (ValueError,KeyError):return
    raise AssertionError('invalid input accepted')
def rec(raw,path,profile):return dict(path=path,sha256=p.sha(raw),size_bytes=len(raw),profile=profile)
def run_group(a,b):
    # Distinct physical responses with same semantic payload (second adds trailing XML whitespace).
    prof=dict(observations=1,missing_value_positions=int(b'<ObsValue' not in a),series=1)
    profb=dict(observations=1,missing_value_positions=int(b'<ObsValue' not in b or b'<ObsValue value=""' in b),series=1)
    b+=b'\n';buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:
        z.writestr('a',a);z.writestr('b',b);z.writestr('d',DSD)
    with tempfile.TemporaryDirectory() as t,zipfile.ZipFile(buf) as z:
        meta=rec(DSD,'d',{});return p.group('tourism',[(FLOW,rec(a,'a',prof),z,meta,z,REF),(FLOW,rec(b,'b',profb),z,meta,z,REF)],Path(t))
book=p.codebook(DSD,REF);assert list(p.read_series(xml(),FLOW,book))[0][2][0][1]=='0'
q=run_group(xml(),xml());assert q['repeated']==1 and q['unique']=={'numeric':1}
q=run_group(xml(None),xml(None));assert q['repeated']==1 and q['unique']=={'missing':1}
for a,b in [(xml(),xml('1')),(xml(),xml(flag='b')),(xml(None),xml(''))]:reject(lambda:run_group(a,b))
for raw in [xml(duplicate=True),xml(freq='M'),xml(period='2020-01'),xml('bad'),xml(extra='<Unknown/>')]:reject(lambda:list(p.read_series(raw,FLOW,book)))
print('ISTAT_NATIVE_FIXTURES_11_PASS')
