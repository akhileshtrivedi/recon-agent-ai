import json
from pathlib import Path
from .test_recon import MAPPING,ROOT

def make_run(client):
    files={side:(n,(ROOT/'data'/n).read_bytes(),'text/csv') for side,n in [('left','source_a.csv'),('right','source_b.csv')]}
    return client.post('/api/runs',files=files,data={'mapping':json.dumps(MAPPING)})
def test_end_to_end(client):
    assert client.get('/api/health').json()['storage']=='sqlite'
    res=make_run(client); assert res.status_code==201,res.text; r=res.json(); rid=r['id']; base='/api/runs/'+rid
    assert r['summary']==json.loads((ROOT/'data/expected.json').read_text())
    fs=client.get(base+'/findings').json(); assert fs['total']==7
    f=fs['items'][0]; p=base+'/findings/'+str(f['id'])
    assert client.post(p+'/review',json={'decision':'approved','note':'premature'}).status_code==409
    assert client.post(p+'/investigate',json={'use_ai':True,'consent':False}).status_code==400
    inv=client.post(p+'/investigate',json={}); assert inv.status_code==200,inv.text; assert inv.json()['investigation']['mode']=='rules'
    rv=client.post(p+'/review',json={'decision':'approved','note':'Verified against synthetic source'});assert rv.status_code==200,rv.text
    assert client.post(p+'/review',json={'decision':'rejected','note':'duplicate'}).status_code==409
    assert client.post(p+'/investigate',json={}).status_code==409
    assert client.get(p).json()['review']=='approved'
    assert [x['event'] for x in client.get(base+'/audit').json()]==['reviewed','investigated','run_created']
    assert 'Verified against synthetic source' in client.get(base+'/report.csv').text
    assert client.get(base+'/findings?status=all&limit=2').json()['total']==9
    assert client.delete(base).status_code==204
    assert client.get(base).status_code==404
    assert client.get(p).status_code==404

def test_bad_upload_and_invalid_mapping(client):
    files={'left':('x.csv',b'id,id\n1,2'),'right':('y.csv',b'id\n1')}
    assert client.post('/api/preview',files=files).status_code==400
    assert client.post('/api/runs',files=files,data={'mapping':'{}'}).status_code==422

def test_csv_formula_protection(client):
    files={s:('x.csv',b'id\n=2+2\n') for s in ('left','right')}
    res=client.post('/api/runs',files=files,data={'mapping':json.dumps({'left_key':'id','right_key':'id'})})
    assert res.status_code==201,res.text
    assert "'=2+2" in client.get('/api/runs/'+res.json()['id']+'/report.csv').text

def test_local_request_boundary(client):
    assert client.post('/api/preview',headers={'Origin':'https://untrusted.invalid'}).status_code==403
    assert client.post('/api/preview',headers={'Content-Length':'99999999'}).status_code==413
    assert client.get('/api/health',headers={'Host':'untrusted.invalid'}).status_code==400
