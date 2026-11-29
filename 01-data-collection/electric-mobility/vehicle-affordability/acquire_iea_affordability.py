#!/usr/bin/env python3
"""Acquire public IEA affordability companion sources; preserve native bytes.
Python 3.11 stdlib; optional Selenium --browser uses the site's CSV control.
No login automation, guessed private endpoint or synthetic data.
"""
import argparse,csv,datetime as dt,hashlib,html,io,json,re,tempfile,time,urllib.request,urllib.error,urllib.parse,zipfile
from pathlib import Path
from html.parser import HTMLParser
from concurrent.futures import ThreadPoolExecutor
BASE='https://www.iea.org'
CHART='/data-and-statistics/charts/'
CHARTS=[
 'battery-electric-car-price-premium-compared-to-internal-combustion-engine-cars-2018-2023',
 'average-battery-size-and-price-index-2018100-of-battery-electric-cars-2018-2023',
 'price-gap-between-the-sales-weighted-average-price-of-conventional-and-electric-cars-in-selected-countries-before-subsidy-by-size-in-2018-and-2022',
 'price-distribution-of-electric-cars-compared-to-overall-car-market-in-the-european-union-2021-2022',
 'share-of-battery-electric-car-sales-that-are-more-or-less-expensive-than-conventional-equivalents-in-selected-markets-2021-2024',
 'battery-electric-car-price-and-battery-system-price-changes-in-selected-countries-2023-2024',
 'average-battery-pack-price-per-watt-hour-index-by-region-2020-2025',
 'average-battery-pack-price-per-watt-hour-index-by-battery-chemistry-2020-2025',
 'price-of-selected-battery-materials-and-lithium-ion-batteries-2015-2024',
 'price-of-selected-battery-metals-and-lithium-ion-battery-packs-2015-2025',
 'consumer-and-government-spending-on-electric-cars-2015-2020',
 'electric-car-models-available-globally-and-average-range-2015-2020-2',
 'electric-car-models-available-by-region-2020',
]
PAGES={
 '2021_market':'/reports/global-ev-outlook-2021/trends-and-developments-in-electric-vehicle-markets',
 '2022_market':'/reports/global-ev-outlook-2022/trends-in-electric-light-duty-vehicles',
 '2024_cars':'/reports/global-ev-outlook-2024/trends-in-electric-cars',
 '2025_affordability':'/reports/global-ev-outlook-2025/trends-in-electric-car-affordability',
 '2025_batteries':'/reports/global-ev-outlook-2025/electric-vehicle-batteries',
 '2026_cars':'/reports/global-ev-outlook-2026/trends-in-electric-cars',
 '2026_batteries':'/reports/global-ev-outlook-2026/electric-vehicle-batteries',
 '2026_charging':'/reports/global-ev-outlook-2026/electric-vehicle-charging-chap-6-and-10',
 '2024_commentary':'/commentaries/cheaper-electric-cars-the-key-to-unlocking-mass-market-adoption',
 '2026_battery_history':'/commentaries/the-rise-of-lithium-ion-batteries',
 '2026_market_update':'/reports/electric-car-markets-in-a-time-of-uncertainty',
 'terms':'/terms',
}
PDFS={
 'GEVO_2021.pdf':'/files/ed5f4484-f556-4110-8c5c-4ede8bcba637/GlobalEVOutlook2021.pdf',
 'GEVO_2022.pdf':'/files/ad8fb04c-4f75-42fc-973a-6e54c8a4449a/GlobalElectricVehicleOutlook2022.pdf',
 'GEVO_2025.pdf':'/files/7ea38b60-3033-42a6-9589-71134f4229f4/GlobalEVOutlook2025.pdf',
 'GEVO_2026.pdf':'/files/857aa690-2a43-453f-9f12-147cc8f0a1dd/GlobalEVOutlook2026.pdf',
}
MATCH=re.compile(r'price|affordab|cost|payback|resale|ownership|spending|car-model|battery-size|battery-pack|battery-cell|lithium-ion-batter',re.I)
MAX=100_000_000

def sha(b):return hashlib.sha256(b).hexdigest()
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
class Links(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.links=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='a' and a.get('href'): self.links.append(a['href'])
  for k,v in attrs:
   if k.startswith('data-') and v and (v.startswith('https://') or v.startswith('/')) and re.search(r'\.csv(?:\?|$)',v,re.I):self.links.append(v)
def links(b,url):
 p=Links();p.feed(b.decode('utf-8','replace'));return sorted({urllib.parse.urljoin(url,x) for x in p.links})
def official(u):
 p=urllib.parse.urlsplit(u);return p.scheme=='https' and (p.hostname=='iea.org' or (p.hostname or '').endswith('.iea.org') or p.hostname=='iea.blob.core.windows.net')
def charts_from(b,u):
 out=set()
 for x in links(b,u):
  p=urllib.parse.urlsplit(x)
  if official(x) and p.path.startswith(CHART) and MATCH.search(p.path[len(CHART):]):out.add(BASE+p.path.rstrip('/'))
 return sorted(out)
def validate(b,kind):
 if kind=='pdf':
  if not b.startswith(b'%PDF-') or b'%%EOF' not in b[-8192:]:raise ValueError('Not a complete PDF')
 elif kind=='html':
  if b'<html' not in b[:16384].lower() and b'<!doctype html' not in b[:16384].lower():raise ValueError('Not HTML')
 elif kind=='csv':
  t=b.decode('utf-8-sig');
  if t.lstrip().startswith(('<','{','[')):raise ValueError('Not CSV')
  rows=list(csv.reader(io.StringIO(t,newline='')))
  if len(rows)<2 or max(map(len,rows))<2:raise ValueError('Empty or non-tabular CSV')
  return {'physical_rows':len(rows),'first_row':rows[0]}
 return {}
def fetch(job):
 name,u,kind=job;rec={'path':name,'url':u,'kind':kind,'retrieved_utc':now()}
 try:
  with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (compatible; WDS academic data acquisition)','Accept':{'html':'text/html,*/*','pdf':'application/pdf,*/*','csv':'text/csv,*/*'}[kind]}),timeout=30) as r:
   b=r.read(MAX+1);rec.update(http_status=r.status,final_url=r.geturl(),content_type=r.headers.get('Content-Type'))
  if len(b)>MAX:raise ValueError('Response too large')
  rec.update(validate(b,kind),status='OK',bytes=len(b),sha256=sha(b));return rec,b
 except urllib.error.HTTPError as e:
  b=e.read(100000);rec.update(status='HTTP_ERROR',http_status=e.code,error=str(e));return rec,b
 except Exception as e:rec.update(status='FAILED',error=str(e));return rec,b''
def browser_csv(pages,folder):
 """Use only the provider's visible Download chart data CSV control."""
 try:
  from selenium import webdriver
  from selenium.webdriver.common.by import By
  from selenium.webdriver.support.ui import WebDriverWait
 except ImportError:return [],{'status':'SELENIUM_NOT_INSTALLED'}
 results=[];driver=None
 try:
  opts=webdriver.ChromeOptions();opts.add_argument('--headless=new');opts.add_argument('--window-size=1600,1000');opts.add_experimental_option('prefs',{'download.default_directory':str(folder.resolve()),'download.prompt_for_download':False,'download.directory_upgrade':True,'safebrowsing.enabled':True});driver=webdriver.Chrome(options=opts);driver.set_page_load_timeout(40)
  for u in pages:
   slug=urllib.parse.urlsplit(u).path.split('/')[-1];rec={'path':'raw/charts/'+slug+'.csv','url':u,'kind':'csv','method':'provider_browser_download','retrieved_utc':now()};b=b''
   try:
    before=set(folder.iterdir());driver.get(u)
    def control(d):
     for el in d.find_elements(By.XPATH,"//*[self::a or self::button or @role='button']"):
      s=' '.join([el.text or '',el.get_attribute('aria-label') or '',el.get_attribute('title') or '']).lower()
      if 'download' in s and 'csv' in s and el.is_displayed() and el.is_enabled():return el
     return False
    el=WebDriverWait(driver,12).until(control);driver.execute_script('arguments[0].scrollIntoView({block:"center"})',el);el.click()
    end=time.monotonic()+15;new=[]
    while time.monotonic()<end:
     new=[x for x in set(folder.iterdir())-before if x.is_file() and x.suffix.lower()=='.csv'];partial=[x for x in set(folder.iterdir())-before if x.suffix.lower() in ('.crdownload','.tmp','.part')]
     if len(new)==1 and not partial:break
     time.sleep(.25)
    if len(new)!=1 or partial:raise ValueError('No unique completed CSV download')
    b=new[0].read_bytes();rec.update(validate(b,'csv'),status='OK',bytes=len(b),sha256=sha(b),downloaded_filename=new[0].name)
   except Exception as e:rec.update(status='FAILED',error=str(e)[:500]);b=b''
   results.append((rec,b));print('BROWSER',slug,rec['status'],flush=True)
  return results,{'status':'COMPLETED'}
 except Exception as e:return results,{'status':'FAILED','error':str(e)[:500]}
 finally:
  if driver is not None:driver.quit()
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=Path.home()/'Downloads');p.add_argument('--browser',action='store_true',help='Optional Selenium Chrome CSV download');p.add_argument('--self-test',action='store_true');a=p.parse_args()
 if a.self_test:
  assert charts_from(b'<a href="/data-and-statistics/charts/battery-price-2020">x</a><a href="https://fake.iea.org.example.com/data-and-statistics/charts/price">bad</a>',BASE)==[BASE+CHART+'battery-price-2020'];assert validate(b'year,price\n2020,123\n','csv')['physical_rows']==2
  try:validate(b'<html>bad</html>','csv');raise AssertionError('bad accepted')
  except ValueError:pass
  print('SELF_TEST_PASS');return
 a.output.mkdir(parents=True,exist_ok=True);out=a.output/('WDS_IEA_AFFORDABILITY_'+dt.datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.zip');results=[];all_charts={BASE+CHART+x for x in CHARTS};chart_results={};csv_ok=set()
 with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
  def save(rec,b):
   results.append(rec)
   if rec['status']=='OK':z.writestr(rec['path'],b)
   elif b:
    name='errors/'+str(len(results)).zfill(4)+'.bin';z.writestr(name,b);rec.update(error_body_path=name,error_body_sha256=sha(b))
   print(rec['status'],rec['path'],rec.get('http_status',''),flush=True)
  with ThreadPoolExecutor(max_workers=3) as ex:
   for rec,b in ex.map(fetch,[(f'metadata/{n}.html',BASE+u,'html') for n,u in PAGES.items()]+[(f'raw/reports/{n}',BASE+u,'pdf') for n,u in PDFS.items()]):
    save(rec,b)
    if rec['status']=='OK' and rec['kind']=='html' and not rec['path'].endswith('/terms.html'):all_charts.update(charts_from(b,rec['url']))
   # Bound discovery, prioritize verified seed URLs. Record all discovered URLs.
   seeds=[BASE+CHART+x for x in CHARTS];selected=seeds+sorted(all_charts-set(seeds))[:65]
   for rec,b in ex.map(fetch,[('raw/chart_pages/'+u.rsplit('/',1)[-1]+'.html',u,'html') for u in selected]):
    save(rec,b);chart_results[rec['url']]=rec['status']
    if rec['status']!='OK':continue
    direct=[u for u in links(b,rec['url']) if official(u) and urllib.parse.urlsplit(u).path.lower().endswith('.csv')]
    for i,u in enumerate(direct[:4]):
     name='raw/chart_links/'+rec['url'].rsplit('/',1)[-1]+f'_{i+1}.csv';rr,bb=fetch((name,u,'csv'));rr['chart_page']=rec['url'];save(rr,bb)
     if rr['status']=='OK':csv_ok.add(rec['url'])
  pending=[u for u in selected if u not in csv_ok];browser_state={'status':'NOT_REQUESTED'}
  if a.browser:
   with tempfile.TemporaryDirectory(prefix='wds_iea_csv_') as t:
    br,browser_state=browser_csv(pending,Path(t))
    for rec,b in br:
     save(rec,b)
     if rec['status']=='OK':csv_ok.add(rec['url'])
  remaining=[u for u in selected if u not in csv_ok]
  manifest={'scope':'Companion official chart/report recovery, no synthetic backfill; HTML is source evidence, not proof CSV obtained.','created_utc':now(),'results':results,'all_discovered_chart_urls':sorted(all_charts),'selected_chart_urls':selected,'chart_csv_acquired':sorted(csv_ok),'chart_csv_pending':remaining,'not_attempted_chart_urls':sorted(all_charts-set(selected)),'browser':browser_state}
  z.writestr('manifest.json',json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
  z.writestr('pending_charts.html','<!doctype html><meta charset="utf-8"><h1>IEA chart CSVs pending</h1><p>Open each link and use Download chart data CSV if available; retain original names.</p><ol>'+''.join('<li><a href="'+html.escape(u,quote=True)+'">'+html.escape(u.rsplit('/',1)[-1])+'</a></li>' for u in remaining)+'</ol>')
 with zipfile.ZipFile(out) as z:assert z.testzip() is None
 print('ARCHIVE='+str(out));print('SHA256='+sha(out.read_bytes()));print('CHART_PAGES_SELECTED='+str(len(selected)));print('CHART_CSV_OK='+str(len(csv_ok)));print('CHART_CSV_PENDING='+str(len(remaining)));print('BROWSER='+json.dumps(browser_state));print('RETURN_ARCHIVE')
if __name__=='__main__':main()
