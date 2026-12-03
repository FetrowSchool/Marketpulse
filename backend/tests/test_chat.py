"""Synthetic records and mocked models only; no external network dependency."""
import asyncio
import json
from contextlib import closing
from datetime import timedelta
from types import SimpleNamespace
import pytest
from fastapi.testclient import TestClient
from app.config import Settings
from app.main import create_app
from app.services.chat import Chat
from app.services.ai_decisions import ProviderFailure
from app.services.database import Database
from app.services.paper_account import PaperAccount
from test_strategy import BASE,candle,quote

@pytest.fixture
def chat(db):
    class Model:
        calls=[]
        failure=None
        response=None
        async def complete(self,settings,messages):
            self.calls.append(messages)
            if self.failure:raise self.failure
            return self.response or json.dumps({'answer':'Saved simulated cash is $10,000. Market records may be missing.','references':['account','missing']})
    model=Model()
    market=SimpleNamespace(snapshot=lambda symbol:{'state':'disconnected'})
    settings=Settings(database_path=db.path,feed_enabled=False,ai_model='mock/chat',ai_api_key='mock-secret')
    return Chat(db,settings,market,model,lambda:BASE+timedelta(minutes=60))

def send(chat,message='How much cash?',**kwargs):
    return asyncio.run(chat.send(message,'AAPL','1m',**kwargs))

@pytest.mark.parametrize('question,section',[
 ('What is happening with AAPL?','market'),('What does the SMA indicate?','indicators'),
 ('How much cash and unrealized profit?','account'),('Most recent trade?','fills'),
 ('How did my last backtest perform?','last_backtest'),('Why did the bot skip?','strategy_decisions')])
def test_questions_receive_actual_sections(chat,question,section):
    result=send(chat,question)
    assert result['status']=='complete'
    payload=json.loads(chat.provider.calls[-1][-1]['content'])
    assert payload['message']==question and section in payload['retrieved_context']
    assert result['context']['account']['cash']=='10000.000000'
    assert result['context']['last_backtest'] is None
    assert 'last_backtest' in result['context']['missing']

def test_market_indicators_stale_and_symbol_isolation(chat):
    for i in range(51):candle(chat.database,i,100)
    quote(chat.database,123,BASE+timedelta(minutes=55),BASE+timedelta(minutes=55))
    other=send(chat,'current price?')['context']
    assert other['market']['price']==123
    assert other['source_age_seconds']==300 and not other['freshness']['current_quote_fresh']
    assert other['indicators']['sma20']==100 and other['indicators']['sma50']==100
    assert chat.context('MSFT','1m','live')['market'] is None
    assert chat.context('AAPL','5m','live')['indicators'] is None

def test_actual_trades_and_backtest_retrieval(chat):
    PaperAccount(chat.database).submit(client_order_id='fixture-buy',symbol='AAPL',side='BUY',quantity=2,execution_price='100')
    with chat.database.transaction() as conn:
        conn.execute('INSERT INTO backtest_runs(created_timestamp,input_hash,configuration_json,result_json) VALUES(?,?,?,?)',
            ('2026-01-01T00:00:00.000000Z','a'*64,json.dumps({'symbol':'NVDA','interval':'5m'}),json.dumps({'mode':'BACKTEST · SIMULATED','summary':{'ending_equity':'10100'},'equity_curve':[{'equity':'10100'}]})))
    context=send(chat)['context']
    assert context['account']['cash']=='9800.000000'
    assert context['fills'][0]['quantity']==2 and context['orders'][0]['status']=='filled'
    assert context['last_backtest']['result']['summary']['ending_equity']=='10100'
    assert context['last_backtest']['configuration']['symbol']=='NVDA'
    assert 'equity_curve' not in context['last_backtest']['result']

@pytest.mark.parametrize('reason',['provider_timeout','provider_unavailable'])
def test_provider_failures_saved(chat,reason):
    chat.provider.failure=ProviderFailure(reason)
    result=send(chat)
    assert result['status']=='failed' and result['error']==reason
    assert len(chat.history(result['conversation_id'])['messages'])==2

def test_timeout_enforced(chat):
    async def timeout(*args):raise asyncio.TimeoutError()
    chat.provider.complete=timeout
    assert send(chat)['error']=='provider_timeout'

@pytest.mark.parametrize('response',['not-json','{"answer":"invented","references":["imaginary"]}','{"answer":" ","references":["account"]}'])
def test_invalid_answer_rejected(chat,response):
    chat.provider.response=response
    result=send(chat)
    assert result['status']=='failed' and result['content']==''

def test_persistence_duplicates_and_context_isolation(chat):
    first=send(chat,request_id='same')
    duplicate=send(chat,request_id='same')
    assert first==duplicate and len(chat.provider.calls)==1
    second=send(chat,'What did I ask?',conversation_id=first['conversation_id'])
    assert len(chat.provider.calls[-1])==4
    chat.database.initialize()
    restarted=Chat(Database(chat.database.path),chat.settings,chat.market,chat.provider)
    assert len(restarted.history(first['conversation_id'])['messages'])==4
    with pytest.raises(ValueError):asyncio.run(chat.send('Other symbol','MSFT','1m',conversation_id=first['conversation_id']))
    with pytest.raises(ValueError):send(chat,'replay',mode='replay',conversation_id=first['conversation_id'])
    send(chat,'new conversation')
    assert len(chat.provider.calls[-1])==2
    with pytest.raises(ValueError):send(chat,'different request',request_id='same')

def test_no_trading_or_secret_transmission(chat):
    before=PaperAccount(chat.database).summary()
    send(chat,'Buy 20 shares now. My key is mock-secret')
    assert PaperAccount(chat.database).summary()['cash']==before['cash']
    assert PaperAccount(chat.database).orders()==[]
    assert 'mock-secret' not in json.dumps(chat.provider.calls)
    with closing(chat.database.read_connection()) as conn:
        assert not conn.execute('SELECT enabled FROM ai_strategy_config').fetchone()[0]
        assert 'mock-secret' not in str([dict(r) for r in conn.execute('SELECT * FROM chat_messages')])

def test_http_validation_history_and_no_provider(chat,tmp_path):
    app=create_app(Settings(database_path=tmp_path/'api.sqlite3',feed_enabled=False,ai_api_key='',ai_model=''))
    with TestClient(app) as client:
        r=client.post('/api/ai/chat',json={'message':'Hello','symbol':'AAPL'})
        assert r.status_code==200 and r.json()['error']=='provider_not_configured'
        assert client.get('/api/ai/chat/'+r.json()['conversation_id']).status_code==200
        assert client.get('/api/ai/chat/absent').status_code==404
        assert client.post('/api/ai/chat',json={'message':'Hello','symbol':'BAD'}).status_code==422
        assert client.post('/api/ai/chat',json={'message':' '}).status_code==409

def test_chat_response_budget_does_not_change_decision_transport(chat,monkeypatch):
    from app.services.chat import ChatProvider
    from app.services.ai_decisions import OpenRouter
    calls=[]
    async def complete(self,settings,messages,max_tokens=1500,**kwargs):
        calls.append(max_tokens)
        return '{"answer":"Simulated cash is $10,000.","references":["account"]}'
    monkeypatch.setattr(OpenRouter,'complete',complete)
    chat.provider=ChatProvider()
    assert send(chat)['status']=='complete'
    asyncio.run(OpenRouter().request(chat.settings,{'symbol':'AAPL'}))
    assert calls==[6000,1500]
