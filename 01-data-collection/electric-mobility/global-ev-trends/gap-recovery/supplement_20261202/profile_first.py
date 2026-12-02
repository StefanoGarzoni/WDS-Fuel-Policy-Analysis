#!/usr/bin/env python3
"""IEA first-batch native-coordinate profile, not a SQL certificate."""
import argparse, csv, hashlib, io, json, re, zipfile, xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from decimal import Decimal as D
from pathlib import Path
from html.parser import HTMLParser
import fitz
ARCHIVE='fd732a4712c0bd2851828a0c0caaaccdef21a0ff0152e277fe64f218d7f1b151'
WORKBOOK='309c6342bb730d1b565553b6f57f6ef7a5f436d164af81dbcc6a2dc8ab35699d'
FOCUS=('Italy','Germany','France','Spain')
NS={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def req(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def js(p,v): p.write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8',newline='\n')
def workbook(b):
    req(sha(b)==WORKBOOK,'2025 workbook pin')
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        req(z.testzip() is None,'XLSX CRC')
        names=[x.get('name') for x in ET.fromstring(z.read('xl/workbook.xml')).findall('m:sheets/m:sheet',NS)]
        req(names==['GEVO_EV_2025','Notes','Examples >>','EV sales countries','EV sales macro regions','Other than sales and stock','Regions and countries'],'sheet identities')
        ss=[''.join(t.text or '' for t in s.findall('.//m:t',NS)) for s in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',NS)]
        def sheet(i):
            for row in ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml')).findall('.//m:row',NS):
                a={};f={}
                for c in row.findall('m:c',NS):
                    v=c.findtext('m:v',None,NS); col=c.get('r').rstrip('0123456789'); formula=c.findtext('m:f',None,NS)
                    if v is not None:a[col]=ss[int(v)] if c.get('t')=='s' else v
                    if formula is not None:f[col]=formula
                yield int(row.get('r')),a,f
        notes=[v for _,a,_ in sheet(2) for v in a.values()];req(any('version 1.2, published 25th of July 2025' in v for v in notes),'edition metadata')
        lookup={a['A'].casefold():a['B'] for rn,a,_ in sheet(7) if rn>1 and 'A' in a and 'B' in a}
        rows=list(sheet(1));req(list(rows[0][1].values())==['region_country','category','parameter','mode','powertrain','year','unit','value','Aggregate group'],'header')
        data=[]; keys=defaultdict(list)
        formula='IFERROR(VLOOKUP(GEVO_EV_2025[[#This Row],[region_country]],\'Regions and countries\'!$A$2:$B$9,2,FALSE),"Other")'
        for rn,a,f in rows[1:]:
            req(rn==len(data)+2 and set(a)==set('ABCDEFGHI') and f=={'I':formula},'physical row/formula')
            req(a['I']==lookup.get(a['A'].casefold(),'Other'),'aggregate cache')
            v=D(a['H']);req(v.is_finite() and v>=0 and v.adjusted()<15 and v.as_tuple().exponent>=-23,'decimal capacity')
            k=tuple(a[c] for c in 'ABCDEFG');keys[k].append((v,a['I']))
            data.append({'row':rn,**dict(zip(('region','category','parameter','mode','powertrain','year','unit','original_value','aggregate_group'),[a[c] for c in 'ABCDEFGHI'])),'value':format(v,'f')})
        req(len(data)==16436 and len(keys)==16424 and all(len(set(v))==1 for v in keys.values()),'row/key census')
        q={'positions':len(data),'distinct_keys':len(keys),'identical_duplicate_occurrences':len(data)-len(keys),'numeric':len(data),'zeros':sum(D(r['value'])==0 for r in data),'regions':len({r['region'] for r in data}),'categories':dict(Counter(r['category'] for r in data)),'parameters':dict(Counter(r['parameter'] for r in data)),'years':dict(Counter(r['year'] for r in data)),'focus_historical':{c:sum(r['region']==c and r['category']=='Historical' for r in data) for c in FOCUS},'invalid_share':sum('share' in r['parameter'] and D(r['value'])>100 for r in data),'version':'1.2','published':'2025-07-25','sha256':WORKBOOK}
        return data,q

def annex(b,edition):
    start,end,tid0={2017:(50,54,3),2018:(103,110,0),2019:(210,220,0)}[edition]
    doc=fitz.open(stream=b,filetype='pdf');out=[];tid=tid0
    for pageidx in range(start,end):
        page=doc[pageidx];words=page.get_text('words');years=list(range(2005,edition))
        for t in page.find_tables().tables:
            grid=t.extract()
            if ' '.join(x or '' for x in grid[0]).strip()!=' '.join(map(str,years)):continue
            tid+=1
            def words_in(rect):
                x0,y0,x1,y1=rect
                return sorted([w for w in words if x0-0.25<=(w[0]+w[2])/2<=x1+0.25 and y0<=(w[1]+w[3])/2<y1],key=lambda w:w[0])
            hdr=words_in(t.rows[0].bbox);req([int(w[4]) for w in hdr]==years,'header years')
            edges=[w[2] for w in hdr];left=t.rows[0].cells[0][2];centers=[(w[0]+w[2])/2 for w in hdr]
            splits=[left]+([x+1.5 for x in edges[:-1]] if edition==2017 else [(a+b)/2 for a,b in zip(centers,centers[1:])])+[t.bbox[2]+0.25]
            for ri,row in enumerate(t.rows[1:],1):
                w=words_in(row.bbox);names=[q for q in w if (q[0]+q[2])/2<left];label=' '.join(q[4] for q in names)
                req(label==grid[ri][0].replace('\n',' ').strip(),('label',edition,tid,ri))
                vs=[q for q in w if q not in names];tokens=[];allocated=[];groups=[]
                for q in vs:
                    if edition!=2017 and groups and q[0]-groups[-1][-1][2]<2.5:groups[-1].append(q)
                    else:groups.append([q])
                for i,y in enumerate(years):
                    cell=[q for g in groups if splits[i]<=(g[0][0]+g[-1][2])/2<splits[i+1] for q in g];allocated+=cell;token=' '.join(q[4] for q in cell);tokens.append(token)
                    if token:
                        req(re.fullmatch(r'(?:\d{1,3}(?: \d{3})+|\d+)(?:\.\d*)?%?',token),('token',edition,tid,label,y,token))
                        req(abs(cell[-1][2]-edges[i])<=3 if edition==2017 else abs((cell[0][0]+cell[-1][2])/2-centers[i])<=8,('alignment',edition,tid,label,y,token))
                    out.append(dict(edition=edition,page=pageidx+1,table=str(tid) if edition==2017 else 'A.'+str(tid),row=ri,column=i+1,region=label,year=y,token=token,value=token.replace(' ','').rstrip('%') if token else '',bbox=[round(x,3) for x in (splits[i],row.bbox[1],splits[i+1],row.bbox[3])]))
                req(allocated==vs,'word allocation')
                req(''.join(str(x or '') for x in grid[ri][1:]).replace(' ','').replace('\n','')==''.join(tokens).replace(' ','').replace('\n',''),('independent text sequence',edition,tid,ri))
    q={'tables':tid-tid0,'positions':len(out),'numeric':sum(bool(x['token']) for x in out),'pre2010_numeric':sum(bool(x['token']) and x['year']<2010 for x in out),'zeros':sum(D(x['value'])==0 for x in out if x['value']),'focus_numeric':{c:sum(bool(x['token']) and x['region']==c for x in out) for c in FOCUS},'regions':sorted({x['region'] for x in out}),'sha256':sha(b)}
    req((q['tables'],q['positions'],q['numeric'],q['pre2010_numeric'])=={2017:(9,1512,950,167),2018:(12,3549,1833,198),2019:(15,4774,2453,234)}[edition],'annex census')
    return out,q

class ChartParser(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.primary=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'm-chart-block' in a.get('class','').split() and a.get('data-chart-listing')=='0':self.primary.append(a)
def chart(b,record):
    p=ChartParser();p.feed(b.decode('utf-8'));req(len(p.primary)==1,'primary chart count');a=p.primary[0]
    c=a.get('data-chart-csv','');o=a.get('data-chart-chartoptions','');req(sha(c.encode())==record['primary_charts'][0]['csv_sha256'] and sha(o.encode())==record['primary_charts'][0]['options_sha256'],'native chart attributes')
    rows=list(csv.reader(io.StringIO(c),delimiter=';' if ';' in c else ','));matrix=len(rows)>1 and len(rows[0])>1
    opts=json.loads(o.replace('\\"','"')) if o.strip() else {};points=sum(len(s.get('data',[])) for s in opts.get('series',[]) if isinstance(s,dict))
    req(matrix or points,'no source data')
    return {'label':record['label'],'sha256':sha(b),'chart_id':a.get('data-chart-identifier'),'matrix':matrix,'value_positions':sum(max(0,len(row)-1) for row in rows[1:]) if matrix else 0,'options_points':points,'widths':sorted(set(map(len,rows))),'unit_label':a.get('data-chart-units',''),'attributes':a,'native_matrix':rows,'parsed_options':opts}

def main(archive,out):
    req(fitz.VersionBind=='1.26.7','PyMuPDF pin');req(sha(archive.read_bytes())==ARCHIVE,'archive pin');out.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(archive) as z:
        req(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'ZIP integrity');m=json.loads(z.read('manifest.json'));records={r['label']:r for r in m['records']};req(len(records)==106,'request labels')
        for r in records.values():
            if 'path' in r: b=z.read(r['path']);req(len(b)==r['bytes'] and sha(b)==r['sha256'],'object hash')
        w,wq=workbook(z.read(records['workbook_2025_owner']['path']));js(out/'workbook_2025_rows.json',w)
        aq={};facts=[]
        for y in (2017,2018,2019):
            a,q=annex(z.read(records[f'report_pdf_global-ev-outlook-{y}']['path']),y);aq[str(y)]=q;facts+=a
        js(out/'legacy_annex_cells.json',facts)
        charts=[chart(z.read(r['path']),r) for r in records.values() if r['label'].startswith('chart_') and 'path' in r];js(out/'charts_native.json',charts)
        cq={'charts':len(charts),'matrices':sum(c['matrix'] for c in charts),'value_positions':sum(c['value_positions'] for c in charts),'options_points':sum(c['options_points'] for c in charts),'options_only':sum(not c['matrix'] for c in charts)}
        req(tuple(cq.values())==(52,51,3115,33,1),'chart census')
        result={'status':'PARTIAL_NATIVE_PROFILE_NOT_SQL_CERTIFIED','archive_sha256':ARCHIVE,'workbook':wq,'annexes':aq,'charts':cq,'deferred_chapters':len(m['deferred_chapters']),'deferred_charts':len(m['deferred_charts']),'limitations':'Chart native positions are not harmonized observations. Mixed units and options retain source attributes. 2013 and other report bodies pending. Italy/Spain not disaggregated in 2017–2019 annexes.'}
        js(out/'profile.json',result)
        print(json.dumps(result,ensure_ascii=False,sort_keys=True))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();main(a.archive,a.out)
