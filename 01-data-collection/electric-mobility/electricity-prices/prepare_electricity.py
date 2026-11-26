"""Frozen Eurostat source, full rectangular cell census, deterministic gzip CSV."""
import csv,gzip,hashlib,io,json,re,collections,decimal,datetime,pathlib
HERE=pathlib.Path(__file__).resolve().parent
RAW=HERE/'raw/nrg_pc_204_2026-11-26.tsv.gz'
SHA='ae6f67aaaeac9351f325baa363b2ea030641ee928a2aad0b9f726629630c0ec3'
SID='ELECTRIC_MOBILITY__ELECTRICITY_PRICES'
URL='https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/nrg_pc_204?format=TSV&compressed=true'
COLS=('source_id','source_snapshot_sha256','frequency','siec','consumption','unit','tax','currency','geo','period','period_start','original_cell','flag','value','source_row','source_column')
def require(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def parse():
 b=RAW.read_bytes(); require(sha(b)==SHA,'raw hash mismatch'); raw=gzip.decompress(b); lines=raw.decode('utf-8-sig').splitlines(); header=lines[0].split('\t'); require(header[0]=='freq,siec,nrg_cons,unit,tax,currency,geo\\TIME_PERIOD','header mismatch'); periods=[x.strip() for x in header[1:]];require(len(periods)==len(set(periods))==77 and periods==sorted(periods),'period keys');require(periods[0]=='1985-S1' and periods[-1]=='2026-S1','period coverage');keys=set();rows=[];flags=collections.Counter();geos=collections.Counter();negative=collections.Counter();bands=collections.Counter();counts=collections.Counter();dimensions=[set() for _ in range(7)]
 for i,line in enumerate(lines[1:],2):
  fields=line.split('\t'); require(len(fields)==78,'row width');key=tuple(fields[0].split(','));require(len(key)==7 and key not in keys,'series duplicate or dimensions');keys.add(key)
  for j,k in enumerate(key):dimensions[j].add(k)
  for j,(period,cell) in enumerate(zip(periods,fields[1:]),2):
   require(re.fullmatch(r'\d{4}-S[12]',period),'period format');require(re.fullmatch(r'(?:\:|-?\d+(?:\.\d{1,4})?)(?: [a-z]+)? *',cell) is not None,'cell format '+repr(cell));parts=cell.split();token=parts[0];flag=' '.join(parts[1:]);require(flag in ('','p','e','d'),'unknown flag');flags[flag]+=1;value=None if token==':' else decimal.Decimal(token);year=int(period[:4]);start=datetime.date(year,1 if period[-1]=='1' else 7,1)
   if value is None:counts['missing']+=1
   else:
    counts['numeric']+=1;geos[key[-1]]+=1;bands[key[2]]+=1
    if value<0:negative[key[-1]]+=1;counts['negative']+=1
    if value==0:counts['zero']+=1
   rows.append((SID,SHA,*key,period,start,cell,flag,value,i,j))
 require(len(keys)==3105 and len(rows)==239085 and counts['numeric']==83925 and counts['missing']==155160 and counts['negative']==102 and counts['zero']==0,'frozen census mismatch')
 report={'raw_sha256':SHA,'raw_bytes':len(b),'uncompressed_sha256':sha(raw),'series':len(keys),'cells':len(rows),'numeric':counts['numeric'],'missing':counts['missing'],'negative':counts['negative'],'zero':counts['zero'],'periods':periods,'dimension_codes':dict(zip(('freq','siec','nrg_cons','unit','tax','currency','geo'),[sorted(v) for v in dimensions])),'flags_all_cells':dict(sorted(flags.items())),'numeric_by_geo':dict(sorted(geos.items())),'negative_by_geo':dict(sorted(negative.items())),'numeric_by_band':dict(sorted(bands.items())),'source_url':URL,'snapshot_received_date':'2026-11-26','first_publication_times':'unknown','corrections':0}
 return rows,report

def export(rows,report):
 out=io.StringIO(newline=''); w=csv.writer(out,lineterminator='\n');w.writerow(COLS);w.writerows(rows);csv_bytes=out.getvalue().encode('utf8');buf=io.BytesIO()
 with gzip.GzipFile(fileobj=buf,mode='wb',filename='',mtime=0) as z:z.write(csv_bytes)
 data=buf.getvalue();report.update(csv_sha256=sha(csv_bytes),gzip_sha256=sha(data));return data,report

def main():
 rows,report=parse();data,report=export(rows,report);rows2,report2=parse();data2,report2=export(rows2,report2);require(data==data2 and report==report2,'non-deterministic replay');p=HERE/'processed';p.mkdir(exist_ok=True);(p/'electricity_prices_all.csv.gz').write_bytes(data);(p/'source_quality.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf8');print('SOURCE_QA_PASS',json.dumps({k:report[k] for k in ('series','cells','numeric','missing','negative','zero','csv_sha256','gzip_sha256')}))
if __name__=='__main__':main()
