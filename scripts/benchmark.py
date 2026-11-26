"""Synthetic deterministic engine benchmark; does not time uploads, DB writes or LLM calls."""
import sys,time,json,platform
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from app.reconciliation import reconcile
from app.schemas import Mapping
h=['id','amount']; n=10000
left=[{'id':f'INV-{i:05d}','amount':'100.00'} for i in range(n)]
right=[{'id':f'INV-{i:05d}','amount':'100.50' if i%100==0 else '100.00'} for i in range(n)]
m=Mapping.model_validate({'left_key':'id','right_key':'id','fields':[{'left':'amount','right':'amount','mode':'number','tolerance':'0.01'}]})
t=time.perf_counter(); summary,results=reconcile(h,left,h,right,m); elapsed=time.perf_counter()-t
assert summary['matched']==9900 and summary['exceptions']==100
print(json.dumps({'scope':'deterministic engine only','python':platform.python_version(),'platform':platform.platform(),'seconds':round(elapsed,4),'summary':summary},indent=2))
