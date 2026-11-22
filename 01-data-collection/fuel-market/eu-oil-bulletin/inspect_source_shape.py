#!/usr/bin/env python3
"""Read-only official Excel profiling; no certification, no repairs."""
from collections import Counter
from datetime import datetime, date
from pathlib import Path
import re
import sys

from openpyxl import load_workbook

SOURCE = Path(sys.argv[1])
w = load_workbook(SOURCE, read_only=True, data_only=True)
for ws_name in ("Prices with taxes","Prices wo taxes"):
    ws=w[ws_name]
    rows=ws.iter_rows(values_only=True)
    header=list(next(rows)); desc=list(next(rows)); units=list(next(rows))
    patterns=Counter()
    names=[]
    countries=[]
    for idx,col in enumerate(header):
        if not isinstance(col,str): continue
        x=col.strip()
        if x=="CTR":
            countries.append((idx, x))
        elif "_price_" in x:
            pieces=x.split("_price_",1)
            names.append((idx,x,repr(units[idx])))
            patterns[pieces[1]]+=1
        elif idx > 0 and x:
            print("UNRECOGNIZED_HEADER",ws_name,idx,repr(x))
    data_dates=[]
    data_rows=0
    complete_rows=0
    for i,row in enumerate(rows,4):
        day=row[0]
        if isinstance(day,(datetime,date)):
            data_rows+=1
            data_dates.append(day.date() if isinstance(day,datetime) else day)
            complete_rows+=sum(isinstance(v,(int,float)) and not isinstance(v,bool) for v in row[1:])
    print("WORKSHEET",ws_name,"COLUMNS",ws.max_column,"DATA_DATES",data_rows,"PRICE_CELLS",complete_rows,
          "MIN_DATE",min(data_dates),"MAX_DATE",max(data_dates))
    print("COUNTRY_MARKERS",countries)
    print("FIRST_TEN_FIELDS",names[:10])
    print("LAST_TEN_FIELDS",names[-10:])
    print("PRODUCT_TOKEN_COUNTS",dict(patterns))
    print("MISSING_DESCRIPTIONS",sum(not desc[idx] for idx,_,_ in names))
    print("FIELD_COUNT",len(names))
