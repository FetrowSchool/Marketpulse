"""Deterministic synthetic events and mocked models. No real provider calls."""
import json
from datetime import timedelta
from types import SimpleNamespace
from contextlib import closing
import pytest
from app.config import Settings
from app.services.ai_decisions import AIDecisions,ProviderFailure
from app.services.ai_strategy import AIStrategy
from app.services.paper_account import PaperAccount
from app.services.strategy import StrategyService
from test_strategy import BASE,candle,quote

@pytest.fixture
def bot(db):
    for i in range(50):candle(db,i,100)
    clock=[BASE+timedelta(minutes=50,seconds=1)]
    settings=Settings(database_path=db.path,feed_enabled=False,ai_model='mock/model',ai_api_key='mock-secret')
    market=SimpleNamespace(state='real_time_unverified')
    market.snapshot=lambda symbol:{'state':market.state,'market_session':'fixture','market_session_verified':False}
    class Model:
        calls=0
        action=None
        failure=None
        async def request(self,settings,context):
            self.calls+=1
            if self.failure:raise self.failure
            p=context['indicators']
            return json.dumps({'decision':self.action or p['signal'],'symbol':context['symbol'],
                'market_timestamp':context['market']['source_timestamp'],'sma20':p['sma20'],'sma50':p['sma50'],
                'explanation':'Explicitly mocked agreement test'})
    model=Model()
    ai=AIDecisions(db,settings,market,model,clock=lambda:clock[0])
    engine=AIStrategy(db,settings,ai,market,clock=lambda:clock[0])
    return SimpleNamespace(db=db,clock=clock,engine=engine,model=model,market=market,ai=ai)

def confirm(bot,price,index=50,complete=True):
    bot.clock[0]=BASE+timedelta(minutes=index+1,seconds=1)
    bar=candle(bot.db,index,price,complete)
    bot.engine.on_records([bar])
    tick=quote(bot.db,price,bot.clock[0]-timedelta(milliseconds=100),bot.clock[0])
    bot.engine.on_records([tick])
    assert bot.engine.runtime_error is None
    return bar

def fill(bot,price,mode='delayed'):
    bot.clock[0]+=timedelta(seconds=2)
    tick=quote(bot.db,price,bot.clock[0]-timedelta(seconds=1),bot.clock[0],mode)
    bot.engine.on_records([tick])
    assert bot.engine.runtime_error is None
    return tick

def test_buy_sell_full_accounting_trace(bot):
    assert not bot.engine.status()['enabled']
    bot.engine.configure(True)
    bar=confirm(bot,120)
    assert not PaperAccount(bot.db).orders()
    bot.engine.process_next()
    status=bot.engine.status()
    assert status['latest_ai_review']['combined_decision']=='BUY'
    assert status['latest_ai_review']['validation_status']=='accepted'
    assert not PaperAccount(bot.db).orders()
    tick=fill(bot,125)
    action=bot.engine.status()['last_action']
    assert action['status']=='executed' and action['quantity']==16
    assert action['execution_observation_id']==tick['id'] and action['execution_price']=='125.000000'
    assert action['account_state']['cash']=='8000.000000'
    with closing(bot.db.read_connection()) as c:
        row=c.execute('SELECT s.confirming_candle_id,r.ai_decision_id,a.status FROM strategy_signals s JOIN ai_strategy_reviews r USING(signal_id) JOIN ai_decisions a ON a.id=r.ai_decision_id').fetchone()
        assert row['confirming_candle_id']==bar['id'] and row['status']=='accepted'
    confirm(bot,80,51) # Equality HOLD
    bot.engine.process_next();assert bot.model.calls==1
    confirm(bot,80,52);bot.engine.process_next();fill(bot,90)
    status=bot.engine.status()
    assert status['last_action']['status']=='executed'
    assert status['account']['cash']=='9440.000000' and status['account']['realized_pl']=='-560.000000'
    assert status['account']['positions']==[] and len(PaperAccount(bot.db).fills())==2

@pytest.mark.parametrize('price,action',[(120,'HOLD'),(80,'BUY'),(120,'SELL')])
def test_disagreement_is_hold(bot,price,action):
    bot.model.action=action;bot.engine.configure(True);confirm(bot,price);bot.engine.process_next();fill(bot,100)
    assert bot.engine.status()['latest_ai_review']['combined_decision']=='HOLD'
    assert bot.engine.status()['last_action']['reason']=='ai_hold_or_disagrees_with_sma'
    assert not PaperAccount(bot.db).orders()

@pytest.mark.parametrize('failure',[ProviderFailure('provider_timeout'),ProviderFailure('provider_unavailable')])
def test_model_failure_no_fallback(bot,failure):
    bot.model.failure=failure;bot.engine.configure(True);confirm(bot,120);bot.engine.process_next();fill(bot,125)
    assert bot.engine.status()['last_action']['status']=='skipped'
    assert not PaperAccount(bot.db).orders()
    assert not StrategyService(bot.db,bot.engine.settings).status()['enabled']

def test_invalid_model(bot):
    bot.model.action='LEVERAGE';bot.engine.configure(True);confirm(bot,120);bot.engine.process_next();fill(bot,125)
    assert bot.engine.status()['latest_ai_review']['validation_status']=='rejected'
    assert not PaperAccount(bot.db).orders()

def test_manual_advisory_cannot_authorize_automatic_fill(bot):
    original=bot.ai.decide
    async def advisory_result(*args,**kwargs):
        result=await original(*args,**kwargs)
        assert result['status']=='accepted' and result['decision']=='BUY'
        return {**result,'policy':'advisory','trading_eligible':False}
    bot.ai.decide=advisory_result
    bot.engine.configure(True);confirm(bot,120);bot.engine.process_next();fill(bot,125)
    assert bot.engine.status()['last_action']['reason']=='advisory_result_not_executable'
    assert not PaperAccount(bot.db).orders()
    assert not PaperAccount(bot.db).fills()

@pytest.mark.parametrize('stage',['request','execution'])
def test_stale_feed(bot,stage):
    bot.engine.configure(True);confirm(bot,120)
    if stage=='request':bot.market.state='stale'
    bot.engine.process_next();bot.market.state='stale';fill(bot,125)
    assert not PaperAccount(bot.db).orders()

def test_cash_and_no_owned_position(bot):
    bot.engine.configure(True);confirm(bot,80);bot.engine.process_next();fill(bot,80)
    assert bot.engine.status()['last_action']['reason']=='no_strategy_position'
    PaperAccount(bot.db).submit(client_order_id='manual-spend',symbol='AAPL',side='BUY',quantity=100,execution_price='100')
    confirm(bot,140,51);bot.engine.process_next();fill(bot,125)
    assert bot.engine.status()['last_action']['reason']=='insufficient_cash_for_one_share_at_20_percent'
    assert len(PaperAccount(bot.db).fills())==1 # Only explicit test manual order

def test_duplicates_restart_and_revisions(bot):
    bot.engine.configure(True);bar=confirm(bot,120);bot.engine.process_next();tick=fill(bot,125)
    bot.engine.on_records([bar,tick,{**tick,'snapshot':True}]);bot.engine.process_next()
    bot.db.initialize()
    recovered=AIStrategy(bot.db,bot.engine.settings,bot.ai,bot.market,clock=lambda:bot.clock[0]);recovered.recover()
    recovered.on_records([bar,tick]);recovered.process_next()
    assert bot.model.calls==1 and len(PaperAccount(bot.db).fills())==1
    recovered.on_records([candle(bot.db,50,80)])
    assert len(PaperAccount(bot.db).fills())==1

def test_restart_cancels_approved_and_disabled_incomplete_replay(bot):
    confirm(bot,120);bot.engine.process_next();assert bot.model.calls==0
    bot.engine.configure(True);confirm(bot,80,51,False);bot.engine.process_next();assert bot.model.calls==0
    confirm(bot,80,51);confirm(bot,80,52);bot.engine.process_next()
    assert bot.engine.status()['latest_ai_review']['status']=='approved'
    fill(bot,80,'recorded');assert not PaperAccount(bot.db).orders()
    bot.engine.recover();fill(bot,80)
    assert bot.engine.status()['last_action']['status']=='canceled'
    assert not PaperAccount(bot.db).orders()

def test_account_change_and_late_quote_expiry(bot):
    bot.engine.configure(True);confirm(bot,120);bot.engine.process_next()
    PaperAccount(bot.db).submit(client_order_id='manual-change',symbol='MSFT',side='BUY',quantity=1,execution_price='100')
    fill(bot,125)
    assert bot.engine.status()['last_action']['reason']=='account_changed_after_ai_approval'
    confirm(bot,80,51);confirm(bot,80,52);bot.engine.process_next()
    bot.clock[0]+=timedelta(seconds=20);fill(bot,90)
    assert bot.engine.status()['last_action']['reason']=='ai_approval_expired'

def test_sma_control_does_not_cancel_ai_and_ownership_is_separate(bot):
    sma=StrategyService(bot.db,bot.engine.settings,clock=lambda:bot.clock[0])
    sma.configure(True);bot.engine.configure(True)
    bar=confirm(bot,120);sma.on_records([bar]);sma.configure(False)
    assert bot.engine.status()['last_decision']['status']=='waiting'
    bot.engine.process_next();fill(bot,125)
    assert bot.engine.status()['managed_positions'][0]['quantity']==16
    assert sma.status()['managed_positions']==[]
    assert sma.status()['enabled'] is False

def test_disable_during_request(bot):
    original=bot.model.request
    async def request(settings,context):
        response=await original(settings,context);bot.engine.configure(False);return response
    bot.model.request=request
    bot.engine.configure(True);confirm(bot,120);bot.engine.process_next();fill(bot,125)
    assert not PaperAccount(bot.db).orders()
    assert bot.engine.status()['last_action']['status']=='canceled'


def test_actual_market_pipeline_and_api_with_mocked_model(bot):
    import time
    import asyncio
    from fastapi.testclient import TestClient
    from app.main import create_app
    app=create_app(bot.engine.settings)
    app.state.market.clock=lambda:bot.clock[0]
    app.state.ai.clock=lambda:bot.clock[0]
    app.state.ai.provider=bot.model
    def message(price,source):return {'id':'AAPL','price':price,'time':str(int(source.timestamp()*1000)),'fixture':True}
    with TestClient(app) as client:
        assert client.get('/api/ai-strategy/status').json()['enabled'] is False
        assert client.post('/api/ai-strategy/config',json={'enabled':'yes'}).status_code==422
        assert client.post('/api/ai-strategy/config',json={'enabled':True,'symbol':'AAPL','interval':'1m'}).status_code==200
        app.state.market.status.connected=True
        app.state.market.status.connected_at=bot.clock[0]
        bot.clock[0]=BASE+timedelta(minutes=50,seconds=59,milliseconds=100)
        client.portal.call(app.state.market.handle_message,message(120,BASE+timedelta(minutes=50,seconds=59)))
        assert client.get('/api/paper/orders').json()['orders']==[]
        bot.clock[0]=BASE+timedelta(minutes=51,milliseconds=500)
        client.portal.call(asyncio.to_thread,app.state.market.repository.complete_due,bot.clock[0])
        deadline=time.monotonic()+3
        while time.monotonic()<deadline:
            status=client.get('/api/ai-strategy/status').json()
            if status['latest_ai_review'] and status['latest_ai_review']['status']!='requesting':break
            time.sleep(.02)
        assert status['latest_ai_review']['status']=='approved',status
        assert client.get('/api/paper/fills').json()['fills']==[]
        bot.clock[0]=BASE+timedelta(minutes=51,seconds=2)
        tick=message(125,BASE+timedelta(minutes=51,seconds=1))
        client.portal.call(app.state.market.handle_message,tick)
        status=client.get('/api/ai-strategy/status').json()
        assert status['last_action']['quantity']==16 and status['account']['cash']=='8000.000000'
        assert status['last_action']['order_id'] and status['last_action']['fill_id']
        client.portal.call(app.state.market.handle_message,tick)
        with client.websocket_connect('/ws/replay') as replay:
            replay.receive_json();replay.send_json({'type':'load','selection':{'symbol':'AAPL','interval':'1m'},'speed':100});replay.receive_json()
        assert len(client.get('/api/paper/fills').json()['fills'])==1
        assert bot.model.calls==1
        client.post('/api/ai-strategy/config',json={'enabled':False})
