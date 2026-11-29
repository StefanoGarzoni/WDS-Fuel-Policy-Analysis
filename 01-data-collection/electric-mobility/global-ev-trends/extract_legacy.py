import fitz, re, collections, json
from decimal import Decimal

def extract(path,edition):
 doc=fitz.open(path); out=[]; tid=5 if edition==2016 else 0
 for pageidx in (range(35,40) if edition==2016 else range(246,254)):
  page=doc[pageidx]; words=page.get_text('words');tables=page.find_tables().tables
  for t in tables:
   tid+=1; grid=t.extract(); first,end=2005,2015 if edition==2016 else 2019; years=list(range(first,end+1));
   def words_in(rect):
    x0,y0,x1,y1=rect
    return sorted([w for w in words if x0-0.25 <= (w[0]+w[2])/2 <= x1+0.25 and y0 <= (w[1]+w[3])/2 < y1],key=lambda w:w[0])
   hdr=words_in(t.rows[0].bbox); assert [int(w[4]) for w in hdr]==years,(edition,tid,hdr)
   edges=[w[2] for w in hdr]; left=t.rows[0].cells[0][2]; splits=[left]+[x+1.5 for x in edges[:-1]]+[t.bbox[2]+0.25]
   captions=[l.strip() for l in page.get_text().splitlines() if l.startswith('Table ')];
   for ri,row in enumerate(t.rows[1:],1):
    w=words_in(row.bbox); names=[q for q in w if (q[0]+q[2])/2<left]; label=' '.join(q[4] for q in names); assert label==grid[ri][0].replace('\n',' ').strip(),(edition,tid,ri,label,grid[ri][0]);
    vs=[q for q in w if q not in names]; tokens=[]; allocated=[]
    for i,y in enumerate(years):
     cell=[q for q in vs if splits[i]<= (q[0]+q[2])/2<splits[i+1]]; allocated+=cell; token=' '.join(q[4] for q in cell); tokens.append(token)
     if token:
      assert re.fullmatch(r'(?:\d{1,3}(?: \d{3})+|\d+)(?:\.\d+)?%?',token),(edition,tid,label,y,token)
      assert abs(cell[-1][2]-edges[i])<=3,(edition,tid,label,y,token,cell[-1][2],edges[i]);
     out.append(dict(edition=edition,page=pageidx+1,table=str(tid) if edition==2016 else 'A.'+str(tid),row=ri,column=i+1,region=label,year=y,token=token,value=token.replace(' ','').rstrip('%') if token else '',bbox=[round(x,3) for x in (splits[i],row.bbox[1],splits[i+1],row.bbox[3])]))
    assert allocated==vs,(edition,tid,ri,vs,allocated)
    # Compare full value sequence to independent table cell extractor.
    expected=''.join(str(x or '') for x in grid[ri][1:]).replace(' ','').replace('\n','')
    actual=''.join(tokens).replace(' ',''); assert expected==actual,(edition,tid,ri,expected,actual)
 return out
