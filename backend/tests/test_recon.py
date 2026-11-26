import io,json
from pathlib import Path
from openpyxl import Workbook
import pytest
from app.ingestion import parse_file,suggest_mapping
from app.reconciliation import reconcile,compare
from app.schemas import Mapping,FieldPair
ROOT=Path(__file__).resolve().parents[2]
MAPPING={'left_key':'Invoice ID','right_key':'invoice_id','fields':[{'left':'Customer','right':'Customer'},{'left':'Amount','right':'Amount','mode':'number','tolerance':'0.01'},{'left':'Currency','right':'Currency'},{'left':'Status','right':'Status'}]}
def sample():
    return tuple(parse_file(n,(ROOT/'data'/n).read_bytes()) for n in ('source_a.csv','source_b.csv'))
def test_sample():
    (lh,l),(rh,r)=sample(); summary,findings=reconcile(lh,l,rh,r,Mapping.model_validate(MAPPING))
    assert summary==json.loads((ROOT/'data/expected.json').read_text()); assert len(findings)==9
    assert sum(x['left_count'] for x in findings)==9; assert sum(x['right_count'] for x in findings)==7
    assert suggest_mapping(lh,rh)['key']=={'left':'Invoice ID','right':'invoice_id'}
@pytest.mark.parametrize('l,r,t,expected',[('0.10','0.11','0.01','equal'),('100','100.02','0.01','different'),('','0','0','invalid'),('NaN','NaN','0','invalid'),('Infinity','Infinity','0','invalid'),('999999999999999999999999999999999999999.0','999999999999999999999999999999999999999.1','0','different')])
def test_number(l,r,t,expected): assert compare(l,r,FieldPair(left='a',right='b',mode='number',tolerance=t),True)[0]==expected
@pytest.mark.parametrize('data',[b'id,id\n1,2',b'id,name\n1',b',name\n1,X',b'id,name\n1,X,Y'])
def test_bad_csv(data):
    with pytest.raises(ValueError): parse_file('x.csv',data)
def test_xlsx_json():
    wb=Workbook(); ws=wb.active; ws.append(['id','amount']);ws.append(['001',20]);buf=io.BytesIO();wb.save(buf)
    assert parse_file('x.xlsx',buf.getvalue())==(['id','amount'],[{'id':'001','amount':'20'}])
    assert parse_file('x.json',b'[{"id":"001","amount":20}]')==(['id','amount'],[{'id':'001','amount':'20'}])
def test_missing_key_and_duplicates():
    h=['id']; s,f=reconcile(h,[{'id':'A'},{'id':'a'},{'id':''}],h,[{'id':'A'}],Mapping(left_key='id',right_key='id',case_sensitive=False))
    assert s['counts']['DUPLICATE_KEY']==1 and s['counts']['MISSING_KEY']==1
    assert s['matched']==0
