import json,httpx,pytest
from app.agent import investigate
F={'status':'MISSING_RIGHT','key':'001','left_count':1,'right_count':0,'left_sample':[{'row_number':2,'values':{'id':'001'}}],'right_sample':[],'differences':[]}
M={'left_key':'id','right_key':'id','fields':[]}
@pytest.fixture
def configured(monkeypatch):
    monkeypatch.setenv('AI_ENABLED','true');monkeypatch.setenv('AI_MODEL','mock-model');monkeypatch.setenv('AI_BASE_URL','https://example.invalid/v1');monkeypatch.setenv('AI_API_KEY','')
def test_requires_consent(configured):
    with pytest.raises(ValueError,match='consent'): investigate(F,M,True,False)
@pytest.mark.parametrize('bad',[False,True])
def test_tool_call_and_validation(configured,bad):
    requests=[]
    def handler(request):
        p=json.loads(request.content);requests.append(p)
        if len(requests)==1: msg={'content':None,'tool_calls':[{'id':'call1','type':'function','function':{'name':'get_exception_evidence','arguments':'{}'}}]}
        else:
            assert p['messages'][-1]['role']=='tool'; assert json.loads(p['messages'][-1]['content'])['id']=='E1'
            msg={'content':json.dumps({'explanation':'Right record absent','action':'Check source completeness','evidence_ids':['FAKE' if bad else 'E1'],'uncertainty':'Cause unknown'})}
        return httpx.Response(200,json={'choices':[{'message':msg}]})
    with httpx.Client(transport=httpx.MockTransport(handler)) as c: result=investigate(F,M,True,True,c)
    assert result['mode']==('rules_fallback' if bad else 'ai'); assert len(result['trace'])==1; assert len(requests)==2

def test_unapproved_tool(configured):
    def handler(request): return httpx.Response(200,json={'choices':[{'message':{'content':None,'tool_calls':[{'id':'call1','function':{'name':'delete_source','arguments':'{}'}}]}}]})
    with httpx.Client(transport=httpx.MockTransport(handler)) as c: assert investigate(F,M,True,True,c)['mode']=='rules_fallback'

def test_provider_failure(configured):
    with httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(503))) as c: assert investigate(F,M,True,True,c)['mode']=='rules_fallback'
