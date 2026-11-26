from collections import defaultdict, Counter
from decimal import Decimal, InvalidOperation, localcontext
from .schemas import Mapping

STATUSES=('MATCHED','VALUE_MISMATCH','INVALID_VALUE','MISSING_LEFT','MISSING_RIGHT','DUPLICATE_KEY','MISSING_KEY')

def norm(v,case_sensitive):
    v=v.strip(); return v if case_sensitive else v.casefold()

def compare(l,r,p,case_sensitive):
    if p.mode=='text':
        return ('equal' if norm(l,case_sensitive)==norm(r,case_sensitive) else 'different',None)
    # Empty/non-finite numbers must not silently match.
    try:
        a,b=Decimal(l),Decimal(r)
        if not a.is_finite() or not b.is_finite() or any(abs(x.adjusted())>100 for x in (a,b) if x): raise InvalidOperation
        with localcontext() as ctx:
            ctx.prec=4200
            delta=abs(a-b)
        return ('equal' if delta<=p.tolerance else 'different',str(delta))
    except (InvalidOperation,ValueError): return ('invalid',None)

def reconcile(left_headers,left_rows,right_headers,right_rows,mapping:Mapping):
    if mapping.left_key not in left_headers or mapping.right_key not in right_headers:
        raise ValueError('Join keys must exist in their corresponding files')
    for p in mapping.fields:
        if p.left not in left_headers or p.right not in right_headers: raise ValueError('Comparison fields must exist in their corresponding files')
    lidx,ridx=defaultdict(list),defaultdict(list); missing=[]
    lfields=list(dict.fromkeys([mapping.left_key]+[p.left for p in mapping.fields]))
    rfields=list(dict.fromkeys([mapping.right_key]+[p.right for p in mapping.fields]))
    def index(rows,idx,key,fields,side):
        for i,row in enumerate(rows,2):
            k=norm(row[key],mapping.case_sensitive)
            rec={'row_number':i,'values':{f:row[f] for f in fields}}
            if not k: missing.append((side,rec))
            else: idx[k].append(rec)
    index(left_rows,lidx,mapping.left_key,lfields,'left'); index(right_rows,ridx,mapping.right_key,rfields,'right')
    results=[]
    def emit(key,status,L,R,diffs):
        results.append({'key':key,'status':status,'left_count':len(L),'right_count':len(R),
            'left_sample':L[:5],'right_sample':R[:5],'differences':diffs})
    for key in dict.fromkeys([*lidx,*ridx]):
        L,R=lidx.get(key,[]),ridx.get(key,[])
        if len(L)>1 or len(R)>1: emit(key,'DUPLICATE_KEY',L,R,[]); continue
        if not L: emit(key,'MISSING_LEFT',L,R,[]); continue
        if not R: emit(key,'MISSING_RIGHT',L,R,[]); continue
        diffs=[]
        for p in mapping.fields:
            lv,rv=L[0]['values'][p.left],R[0]['values'][p.right]
            state,delta=compare(lv,rv,p,mapping.case_sensitive)
            if state!='equal': diffs.append({'left_field':p.left,'right_field':p.right,'left':lv,'right':rv,'mode':p.mode,'tolerance':str(p.tolerance),'result':state,'delta':delta})
        status='INVALID_VALUE' if any(d['result']=='invalid' for d in diffs) else ('VALUE_MISMATCH' if diffs else 'MATCHED')
        emit(key,status,L,R,diffs)
    for side,rec in missing: emit('', 'MISSING_KEY', [rec] if side=='left' else [],[rec] if side=='right' else [],[])
    counts=Counter(x['status'] for x in results)
    summary={'left_rows':len(left_rows),'right_rows':len(right_rows),'groups':len(results),'matched':counts['MATCHED'],
             'exceptions':len(results)-counts['MATCHED'],'counts':{s:counts[s] for s in STATUSES},'match_rate':round(100*counts['MATCHED']/len(results),2) if results else 0}
    assert sum(x['left_count'] for x in results)==len(left_rows)
    assert sum(x['right_count'] for x in results)==len(right_rows)
    return summary,results
