import csv, io, json, logging, uuid, zipfile
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, File, UploadFile, Form, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse, JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import ValidationError
from sqlalchemy import select, update, delete, func
from sqlalchemy.orm import Session
from openpyxl.utils.exceptions import InvalidFileException
from defusedxml.common import DefusedXmlException
from xml.etree.ElementTree import ParseError
from .db import Base,engine,get_db,Run,Finding,Audit
from .schemas import Mapping,InvestigateRequest,ReviewRequest
from .ingestion import parse_file,MAX_BYTES,suggest_mapping
from .reconciliation import reconcile,STATUSES
from .agent import investigate,settings,evidence
log=logging.getLogger(__name__)
@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine); yield
app=FastAPI(title='ReconAgent AI',version='0.1.0',lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=['localhost','127.0.0.1','testserver'])
@app.middleware('http')
async def local_request_boundary(request,call_next):
    # Defense in depth for the loopback-only POC; not a replacement for auth.
    if request.method in {'POST','PUT','PATCH','DELETE'}:
        origin=request.headers.get('origin')
        if origin and origin not in {'http://127.0.0.1:8000','http://localhost:8000','http://127.0.0.1:5173','http://localhost:5173'}:
            return JSONResponse({'detail':'Cross-origin mutation denied'},status_code=403)
        length=request.headers.get('content-length')
        if length and (not length.isdigit() or int(length)>12*1024*1024):
            return JSONResponse({'detail':'Request exceeds 12 MB'},status_code=413)
    return await call_next(request)

def load_upload(file):
    try:
        return parse_file(file.filename,file.file.read(MAX_BYTES+1))
    except (ValueError,UnicodeError,csv.Error,zipfile.BadZipFile,InvalidFileException,DefusedXmlException,ParseError,KeyError,IndexError,TypeError,OSError,OverflowError):
        raise HTTPException(400,'Invalid file: verify UTF-8 CSV, flat JSON or first-sheet XLSX; limits are 5 MB, 10,000 rows, 80 columns; unique headers and consistent rows required.')
    finally: file.file.close()

def get_run(db,rid):
    run=db.get(Run,rid)
    if not run: raise HTTPException(404,'Run not found')
    return run

def get_finding(db,rid,fid):
    f=db.get(Finding,fid)
    if not f or f.run_id!=rid: raise HTTPException(404,'Finding not found')
    return f

def run_out(r): return {'id':r.id,'created_at':r.created_at.isoformat(),'left_name':r.left_name,'right_name':r.right_name,'summary':r.summary,'mapping':r.mapping}
def finding_out(f): return {'id':f.id,**f.evidence,'review':f.review,'review_note':f.review_note,'investigation':f.investigation,'version':f.version}
def audit(db,rid,event,detail,fid=None): db.add(Audit(run_id=rid,event=event,detail=detail,finding_id=fid))

def safe_name(n): return Path((n or 'data').replace('\\','/')).name[:255]
@app.get('/api/health')
def health(db:Session=Depends(get_db)):
    db.execute(select(1)); cfg=settings(); return {'status':'ok','ai_configured':bool(cfg['enabled'] and cfg['model']),'storage':engine.dialect.name}
@app.post('/api/preview')
def preview(left:UploadFile=File(...),right:UploadFile=File(...)):
    lh,lr=load_upload(left); rh,rr=load_upload(right)
    return {'left':{'columns':lh,'rows':len(lr),'sample':lr[:3]},'right':{'columns':rh,'rows':len(rr),'sample':rr[:3]},'suggestions':suggest_mapping(lh,rh)}
@app.post('/api/runs',status_code=201)
def create_run(left:UploadFile=File(...),right:UploadFile=File(...),mapping: str=Form(...),db:Session=Depends(get_db)):
    try: m=Mapping.model_validate_json(mapping)
    except ValidationError: raise HTTPException(422,'Invalid mapping: verify key names, unique comparison fields and nonnegative numeric tolerance')
    lh,lr=load_upload(left); rh,rr=load_upload(right)
    try: summary,results=reconcile(lh,lr,rh,rr,m)
    except ValueError as e: raise HTTPException(422,str(e))
    rid=str(uuid.uuid4()); run=Run(id=rid,left_name=safe_name(left.filename),right_name=safe_name(right.filename),mapping=m.model_dump(mode='json'),summary=summary)
    db.add(run); db.flush()
    # Bulk insert; one transaction for run, findings and audit.
    db.execute(Finding.__table__.insert(),[{'run_id':rid,'key':r['key'],'status':r['status'],'evidence':r,'review':'pending' if r['status']!='MATCHED' else 'not_required','version':0} for r in results]) if results else None
    audit(db,rid,'run_created',{'summary':summary}); db.commit()
    return run_out(run)
@app.get('/api/runs')
def list_runs(limit:int=Query(20,ge=1,le=100),db:Session=Depends(get_db)):
    return [run_out(r) for r in db.scalars(select(Run).order_by(Run.created_at.desc()).limit(limit))]
@app.get('/api/runs/{rid}')
def read_run(rid:str,db:Session=Depends(get_db)): return run_out(get_run(db,rid))
@app.get('/api/runs/{rid}/findings')
def findings(rid:str,status:str='exceptions',offset:int=Query(0,ge=0),limit:int=Query(50,ge=1,le=100),db:Session=Depends(get_db)):
    get_run(db,rid); q=select(Finding).where(Finding.run_id==rid)
    if status=='exceptions': q=q.where(Finding.status!='MATCHED')
    elif status!='all':
        if status not in STATUSES: raise HTTPException(422,'Unknown finding status')
        q=q.where(Finding.status==status)
    total=db.scalar(select(func.count()).select_from(q.subquery()))
    return {'total':total,'items':[finding_out(f) for f in db.scalars(q.order_by(Finding.id).offset(offset).limit(limit))]}
@app.get('/api/runs/{rid}/findings/{fid}')
def finding(rid:str,fid:int,db:Session=Depends(get_db)): return finding_out(get_finding(db,rid,fid))
@app.post('/api/runs/{rid}/findings/{fid}/investigate')
def do_investigate(rid:str,fid:int,request:InvestigateRequest,db:Session=Depends(get_db)):
    r=get_run(db,rid); f=get_finding(db,rid,fid)
    if f.status=='MATCHED' or f.review!='pending': raise HTTPException(409,'Only pending exceptions can be investigated')
    version=f.version; data=f.evidence; mapping=r.mapping
    db.rollback() # do not hold a read transaction during external calls
    try: result=investigate(data,mapping,request.use_ai,request.consent)
    except ValueError as e: raise HTTPException(400,str(e))
    changed=db.execute(update(Finding).where(Finding.id==fid,Finding.run_id==rid,Finding.version==version,Finding.review=='pending').values(investigation=result,version=version+1))
    if changed.rowcount!=1: raise HTTPException(409,'Finding changed; reload and retry')
    audit(db,rid,'investigated',{'mode':result['mode'],'trace':result['trace'],'provider_consent':request.consent and request.use_ai},fid); db.commit()
    return finding_out(get_finding(db,rid,fid))
@app.post('/api/runs/{rid}/findings/{fid}/review')
def review(rid:str,fid:int,request:ReviewRequest,db:Session=Depends(get_db)):
    f=get_finding(db,rid,fid)
    if f.status=='MATCHED' or f.review!='pending' or not f.investigation: raise HTTPException(409,'Investigate a pending exception before review')
    if not request.note.strip(): raise HTTPException(422,'Review note is required')
    changed=db.execute(update(Finding).where(Finding.id==fid,Finding.run_id==rid,Finding.version==f.version,Finding.review=='pending').values(review=request.decision,review_note=request.note.strip(),version=f.version+1))
    if changed.rowcount!=1: raise HTTPException(409,'Finding changed; reload and retry')
    audit(db,rid,'reviewed',{'decision':request.decision,'note':request.note.strip()},fid); db.commit()
    return finding_out(get_finding(db,rid,fid))
@app.get('/api/runs/{rid}/audit')
def audit_log(rid:str,offset:int=Query(0,ge=0),limit:int=Query(100,ge=1,le=500),db:Session=Depends(get_db)):
    get_run(db,rid)
    return [{'id':a.id,'finding_id':a.finding_id,'created_at':a.created_at.isoformat(),'event':a.event,'detail':a.detail} for a in db.scalars(select(Audit).where(Audit.run_id==rid).order_by(Audit.id.desc()).offset(offset).limit(limit))]

def csv_safe(v):
    v=str(v if v is not None else '')
    return "'"+v if v.lstrip().startswith(('=','+','-','@')) or v.startswith(('\t','\r','\n')) else v
@app.get('/api/runs/{rid}/report.csv')
def report(rid:str,db:Session=Depends(get_db)):
    get_run(db,rid); out=io.StringIO(); w=csv.writer(out)
    w.writerow(['key','status','left_count','right_count','differences','review','review_note','recommendation_mode','recommendation','evidence_ids'])
    for f in db.scalars(select(Finding).where(Finding.run_id==rid).order_by(Finding.id)):
        inv=f.investigation or {}; rec=inv.get('recommendation',{}); e=f.evidence
        w.writerow([csv_safe(v) for v in [f.key,f.status,e['left_count'],e['right_count'],json.dumps(e['differences'],ensure_ascii=False),f.review,f.review_note,inv.get('mode'),rec.get('action'),','.join(rec.get('evidence_ids',[]))]])
    return StreamingResponse(iter([out.getvalue().encode('utf-8-sig')]),media_type='text/csv',headers={'Content-Disposition':f'attachment; filename="recon-{rid}.csv"'})
@app.delete('/api/runs/{rid}',status_code=204)
def remove_run(rid:str,db:Session=Depends(get_db)):
    get_run(db,rid); db.execute(delete(Run).where(Run.id==rid)); db.commit()
