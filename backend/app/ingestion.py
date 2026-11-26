import csv, io, json, zipfile, re
from pathlib import Path
from datetime import date, datetime
from decimal import Decimal
from openpyxl import load_workbook

MAX_BYTES=5*1024*1024
MAX_ROWS=10000
MAX_COLUMNS=80
MAX_CELL=2000

def cell(value):
    if value is None: return ''
    if isinstance(value,(date,datetime)): value=value.isoformat()
    if isinstance(value,(dict,list)): raise ValueError('Nested objects/arrays are not supported in cells')
    text=str(value).strip()
    if len(text)>MAX_CELL: raise ValueError(f'Cell exceeds {MAX_CELL} characters')
    return text

def headers(raw):
    h=[cell(v) for v in raw]
    if not h or len(h)>MAX_COLUMNS or any(not x or len(x)>150 for x in h):
        raise ValueError('Headers must be nonempty, <=150 characters, and at most 80 columns')
    if len(set(h))!=len(h): raise ValueError('Duplicate column headers')
    return h

def tabular(raw_headers, values):
    h=headers(raw_headers); result=[]
    for i,row in enumerate(values,2):
        if i>MAX_ROWS+1: raise ValueError(f'Maximum {MAX_ROWS} data rows per file')
        if len(row)!=len(h): raise ValueError(f'Row {i}: expected {len(h)} columns, got {len(row)}')
        result.append(dict(zip(h,map(cell,row))))
    return h,result

def parse_file(filename, data):
    if not data or len(data)>MAX_BYTES: raise ValueError('File is empty or exceeds 5 MB')
    ext=Path(filename or '').suffix.lower()
    if ext=='.csv':
        reader=csv.reader(io.StringIO(data.decode('utf-8-sig'),newline=''),strict=True)
        return tabular(next(reader,[]),reader)
    if ext=='.json':
        def no_duplicates(pairs):
            result={}
            for k,v in pairs:
                if k in result: raise ValueError('Duplicate JSON property')
                result[k]=v
            return result
        raw=json.loads(data.decode('utf-8-sig'),object_pairs_hook=no_duplicates,parse_float=Decimal)
        if not isinstance(raw,list) or not raw or len(raw)>MAX_ROWS or not all(isinstance(r,dict) for r in raw):
            raise ValueError('JSON must be a nonempty array of at most 10,000 flat objects')
        keys=list(raw[0]); h=headers(keys)
        if any(set(r)!=set(keys) for r in raw): raise ValueError('JSON records must use the same fields')
        return h,[dict(zip(h,(cell(r[k]) for k in keys))) for r in raw]
    if ext=='.xlsx':
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if sum(x.file_size for x in archive.infolist())>50*1024*1024: raise ValueError('Expanded workbook exceeds 50 MB')
        wb=load_workbook(io.BytesIO(data),read_only=True,data_only=True,keep_links=False)
        try:
            ws=wb.worksheets[0]
            if (ws.max_column or 0)>MAX_COLUMNS or (ws.max_row or 0)>MAX_ROWS+1:
                raise ValueError('Workbook exceeds row/column limit')
            rows=ws.iter_rows(values_only=True)
            return tabular(next(rows,[]),rows)
        finally: wb.close()
    raise ValueError('Supported file types: .csv, .xlsx, .json')

def normalized_header(v): return re.sub(r'[^a-z0-9]','',v.lower())

def suggest_mapping(left,right):
    # Conservative exact normalized header matching; human confirms.
    pairs=[]
    for l in left:
        candidates=[r for r in right if normalized_header(l) and normalized_header(l)==normalized_header(r)]
        if len(candidates)==1: pairs.append({'left':l,'right':candidates[0]})
    preferred=next((p for p in pairs if normalized_header(p['left']) in {'id','assignmentid','invoiceid','transactionid','employeeid','recordid','orderid'}),None)
    return {'key':preferred,'pairs':pairs,'method':'normalized_header_heuristic'}
