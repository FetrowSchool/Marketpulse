"""Synthetic market fixtures and mocked AI only; no network or account orders."""
import asyncio
import json
from datetime import datetime,timedelta,timezone
from types import SimpleNamespace
import pytest
from fastapi.testclient import TestClient
from app.config import Settings
from app.main import create_app
from app.services.ai_decisions import AIDecisions,ProviderFailure
from app.services.database import utc_timestamp

NOW=datetime(2026,11,30,15,0,5,tzinfo=timezone.utc)

@pytest.fixture
def service(db):
    for i in range(51):
        start=NOW.replace(second=0)-timedelta(minutes=51-i)
        db.insert_observation(symbol='AAPL',data_source='yahoo_finance',source_observation_id=f'fixture:{i}',
            observation_type='constructed_candle',data_mode='delayed',candle_interval='1m',candle_open_timestamp=start,
            source_timestamp=start+timedelta(seconds=59),received_timestamp=start+timedelta(minutes=1),
            open=100,high=100,low=100,close=100,candle_complete=True,payload={'fixture':True})
    db.insert_observation(symbol='AAPL',data_source='yahoo_finance',source_observation_id='fixture:quote',
        observation_type='raw_provider',data_mode='delayed',source_timestamp=NOW-timedelta(seconds=1),
        received_timestamp=NOW,payload={'price':100,'fixture':True})
    class Provider:
        calls=0
        async def request(self,settings,context):
            self.calls+=1
            return json.dumps({'decision':'BUY','symbol':'AAPL','market_timestamp':context['market']['source_timestamp'],
                'sma20':100,'sma50':100,'explanation':'Synthetic recommendation test'})
    market=SimpleNamespace(snapshot=lambda symbol:{'state':'real_time_unverified','market_session':'regular_window_unverified','market_session_verified':False})
    return AIDecisions(db,Settings(ai_api_key='test-secret-value',ai_model='mock/model'),market,Provider(),clock=lambda:NOW)


def run(service,key='test',**kwargs):
    return asyncio.run(service.decide(key,'AAPL','1m',kwargs.get('mode','live')))

@pytest.mark.parametrize('direction',['BUY','SELL','HOLD'])
def test_valid_recommendation_never_executes(service,direction):
    original=service.provider.request
    async def request(settings,context):
        data=json.loads(await original(settings,context));data['decision']=direction;return json.dumps(data)
    service.provider.request=request
    result=run(service)
    assert result['status']=='accepted' and result['decision']==direction
    assert result['action']=='NO_ACTION' and not result['execution_enabled']
    with service.database.read_connection() as conn:
        assert conn.execute('SELECT count(*) FROM paper_orders').fetchone()[0]==0
        assert conn.execute('SELECT cash_units FROM simulated_accounts').fetchone()[0]==10_000_000_000

@pytest.mark.parametrize('change,reason',[
    ({'decision':'SHORT'},'invalid_model_response'),({'explanation':''},'invalid_model_response'),
    ({'explanation':'   '},'missing_explanation'),({'symbol':'MSFT'},'symbol_mismatch'),
    ({'market_timestamp':'2000-01-01T00:00:00Z'},'market_timestamp_mismatch'),
    ({'sma20':101},'indicator_mismatch'),({'sma50':None},'invalid_model_response')])
def test_invalid_response(service,change,reason):
    original=service.provider.request
    async def request(settings,context):
        data=json.loads(await original(settings,context));data.update(change);return json.dumps(data)
    service.provider.request=request
    result=run(service)
    assert result['reason']==reason and result['decision'] is None

@pytest.mark.parametrize('raw',['not JSON','```json\n{}\n```','{}','{"decision":"BUY"}'])
def test_invalid_json_or_missing_fields(service,raw):
    async def request(*args):return raw
    service.provider.request=request
    assert run(service)['status']=='rejected'

@pytest.mark.parametrize('failure,reason',[(asyncio.TimeoutError(),'provider_timeout'),(ProviderFailure('provider_unavailable'),'provider_unavailable')])
def test_provider_failures(service,failure,reason):
    async def request(*args):raise failure
    service.provider.request=request
    assert run(service)['reason']==reason


def test_stale_replay_and_missing_indicators(service):
    service.clock=lambda:NOW+timedelta(minutes=10)
    assert run(service)['reason']=='stale_or_delayed_market_data'
    service.clock=lambda:NOW
    assert run(service,'replay',mode='replay')['reason']=='replay_not_supported'
    original=service.context
    def context(*args):
        c=original(*args);c['indicators']=None;return c
    service.context=context
    assert run(service,'missing')['reason']=='missing_indicators'
    assert service.provider.calls==0


def test_duplicate_restart_and_conflict(service):
    first=run(service)
    service.database.initialize()
    second=run(service)
    assert first==second and service.provider.calls==1
    with pytest.raises(ValueError):asyncio.run(service.decide('test','MSFT','1m','live'))


def test_concurrent_duplicate(service):
    async def both():return await asyncio.gather(service.decide('same','AAPL','1m','live'),service.decide('same','AAPL','1m','live'))
    results=asyncio.run(both())
    assert service.provider.calls==1
    assert all(r['status'] in ('accepted','pending') for r in results)
    assert any(r['status']=='accepted' for r in results)


def test_changed_context_rejected(service):
    original=service.provider.request
    async def request(settings,context):
        raw=await original(settings,context)
        service.database.insert_observation(symbol='AAPL',data_source='yahoo_finance',source_observation_id='new-fixture',
            observation_type='raw_provider',data_mode='delayed',source_timestamp=NOW,received_timestamp=NOW,payload={'price':101,'fixture':True})
        return raw
    service.provider.request=request
    assert run(service)['reason']=='market_or_account_context_changed'


def test_secret_redacted_and_no_prompt_payload(service):
    original=service.provider.request
    async def request(settings,context):
        assert 'original' not in json.dumps(context)
        data=json.loads(await original(settings,context));data['explanation']=settings.ai_api_key;return json.dumps(data)
    service.provider.request=request
    assert 'test-secret-value' not in json.dumps(run(service))
    with service.database.read_connection() as conn:
        assert 'test-secret-value' not in str(tuple(conn.execute('SELECT * FROM ai_decisions').fetchone()))


def test_endpoint_validation_and_status(service):
    app=create_app(Settings(database_path=service.database.path,feed_enabled=False,ai_api_key='',ai_model=''))
    app.state.ai=service
    with TestClient(app) as client:
        assert client.get('/api/ai/status').json()['execution_enabled'] is False
        assert client.post('/api/ai/decision',json={'request_id':'api','symbol':'AAPL'}).json()['status']=='accepted'
        assert client.post('/api/ai/decision',json={'request_id':'bad','symbol':'INVALID'}).status_code==422
        assert client.post('/api/ai/decision',json={'request_id':'api','symbol':'MSFT'}).status_code==409


def test_missing_credentials_and_feed_outage(service):
    from dataclasses import replace
    service.settings=replace(service.settings,ai_api_key='')
    assert run(service)['reason']=='provider_not_configured'
    service.market.snapshot=lambda symbol:{'state':'disconnected'}
    assert run(service,'outage')['reason']=='feed_unavailable'
    assert service.provider.calls==0


def test_pending_after_interruption_is_never_resubmitted(service):
    async def request(*args):raise asyncio.CancelledError()
    service.provider.request=request
    with pytest.raises(asyncio.CancelledError):run(service)
    service.database.initialize()
    assert run(service)['status']=='pending'


def test_duplicate_json_keys_rejected(service):
    async def request(*args):return '{"decision":"BUY","decision":"SELL"}'
    service.provider.request=request
    assert run(service)['reason']=='invalid_model_response'


def test_openrouter_transport_mock(service,monkeypatch):
    import httpx
    from app.services.ai_decisions import OpenRouter
    original=httpx.AsyncClient
    def respond(request):
        assert request.url.host=='openrouter.ai'
        body=json.loads(request.content)
        assert 'response_format' not in body
        assert service.settings.ai_api_key not in request.content.decode()
        return httpx.Response(200,json={'choices':[{'finish_reason':'stop','message':{'content':'{"decision":"HOLD"}'}}]})
    monkeypatch.setattr(httpx,'AsyncClient',lambda **kwargs:original(transport=httpx.MockTransport(respond),**kwargs))
    raw=asyncio.run(OpenRouter().request(service.settings,{'symbol':'AAPL'}))
    assert json.loads(raw)['decision']=='HOLD'


def test_terminal_attempt_immutable(service):
    import sqlite3
    run(service)
    for sql in ['DELETE FROM ai_decisions',"UPDATE ai_decisions SET status='pending'"]:
        with pytest.raises(sqlite3.IntegrityError):
            with service.database.transaction() as conn:conn.execute(sql)


def test_data_ages_during_request(service):
    original=service.provider.request
    async def request(settings,context):
        raw=await original(settings,context)
        service.clock=lambda:NOW+timedelta(seconds=30)
        return raw
    service.provider.request=request
    assert run(service)['reason']=='stale_or_delayed_market_data'


def test_actual_timeout_bound(service):
    from dataclasses import replace
    service.settings=replace(service.settings,ai_timeout_seconds=1)
    async def request(*args):await asyncio.sleep(5)
    service.provider.request=request
    assert run(service)['reason']=='provider_timeout'


def test_compact_candles_preserve_actual_values_and_audit_context(service):
    from app.services.ai_decisions import OpenRouter,canonical
    context=service.context('AAPL','1m','live')
    before=canonical(context)
    compact=OpenRouter.prompt_context(context)
    table=compact['completed_candles']
    restored=[dict(zip(table['columns'],row)) for row in table['rows']]
    assert restored==context['completed_candles']
    assert compact['market']==context['market']
    assert compact['indicators']==context['indicators']
    assert compact['account']==context['account']
    assert canonical(context)==before
    assert len(canonical(compact))<len(before)*0.8


@pytest.mark.parametrize('policy,expected',[('auto',None),('off',{'enabled':False})])
def test_reasoning_option_only_applies_to_decisions(service,monkeypatch,policy,expected):
    from dataclasses import replace
    import httpx
    from app.services.ai_decisions import OpenRouter
    from app.services.chat import ChatProvider
    from app.services.vision import VisionProvider
    settings=replace(service.settings,ai_decision_reasoning=policy)
    original=httpx.AsyncClient
    bodies=[]
    def respond(request):
        bodies.append(json.loads(request.content))
        return httpx.Response(200,json={'choices':[{'finish_reason':'stop','message':{'content':'{}'}}]})
    monkeypatch.setattr(httpx,'AsyncClient',lambda **kwargs:original(transport=httpx.MockTransport(respond),**kwargs))
    asyncio.run(OpenRouter().request(settings,service.context('AAPL','1m','live')))
    asyncio.run(ChatProvider().complete(settings,[{'role':'user','content':'Test'}]))
    asyncio.run(VisionProvider().complete(settings,[{'role':'user','content':'Test'}]))
    assert bodies[0].get('reasoning')==expected
    assert all('reasoning' not in body for body in bodies[1:])
    assert [body['max_tokens'] for body in bodies]==[1500,6000,6000]
    assert service.settings.ai_api_key not in json.dumps(bodies)
    with pytest.raises(ValueError,match='reasoning'):
        replace(settings,ai_decision_reasoning='unsupported')


def test_terminal_timeout_retry_needs_new_identity(service):
    calls=[]
    original=service.provider.request
    async def timeout(*args):
        calls.append('timeout');raise ProviderFailure('provider_timeout')
    service.provider.request=timeout
    first=run(service,'timeout')
    service.provider.request=original
    assert run(service,'timeout')==first
    assert calls==['timeout'] and service.provider.calls==0
    assert run(service,'new-request')['status']=='accepted'
    assert service.provider.calls==1
    with service.database.read_connection() as conn:
        assert conn.execute('SELECT count(*) FROM ai_decisions').fetchone()[0]==2
        assert conn.execute('SELECT count(*) FROM paper_orders').fetchone()[0]==0


def test_transport_read_timeout_is_safe_and_not_retried(service,monkeypatch):
    import httpx
    from app.services.ai_decisions import OpenRouter
    calls=[];original=httpx.AsyncClient
    def respond(request):
        calls.append(request.url.host);raise httpx.ReadTimeout('fixture-only')
    monkeypatch.setattr(httpx,'AsyncClient',lambda **kwargs:original(transport=httpx.MockTransport(respond),**kwargs))
    with pytest.raises(ProviderFailure,match='provider_timeout'):
        asyncio.run(OpenRouter().request(service.settings,{'symbol':'AAPL'}))
    assert calls==['openrouter.ai']


def advisory(service,key='advisory',mode='live'):
    return asyncio.run(service.decide(key,'AAPL','1m',mode,policy='advisory'))


def advisory_provider(service,direction='BUY',change=None):
    calls=[]
    async def request(settings,context):
        calls.append(context)
        quote=context['market'] or {};point=context['indicators'] or {}
        data={'decision':direction,'symbol':context['symbol'],
              'market_timestamp':quote.get('source_timestamp'),'sma20':point.get('sma20'),
              'sma50':point.get('sma50'),'explanation':'Fixture advisory using saved observations and disclosed limitations.'}
        data.update(change or {})
        return json.dumps(data)
    service.provider.request=request
    return calls


@pytest.mark.parametrize('direction',['BUY','SELL','HOLD'])
def test_stale_advisory_returns_model_decision_without_execution(service,direction):
    service.clock=lambda:NOW+timedelta(minutes=10)
    calls=advisory_provider(service,direction)
    assert run(service,'strict')['reason']=='stale_or_delayed_market_data'
    assert not calls
    result=advisory(service)
    assert result['status']=='accepted' and result['decision']==direction
    assert result['policy']=='advisory' and result['recommendation_origin']=='model'
    assert result['trading_eligible'] is False and result['action']=='NO_ACTION'
    assert result['execution_enabled'] is False
    assert 'stale_or_delayed_market_data' in result['warnings']
    assert 'stale_indicators' in result['warnings']
    assert 'market_or_account_context_changed' not in result['warnings']
    assert result['context']['market']['source_timestamp']==utc_timestamp(NOW-timedelta(seconds=1))
    assert result['context']['decision_policy']=='advisory'
    assert len(calls)==1
    with service.database.read_connection() as conn:
        assert conn.execute('SELECT count(*) FROM paper_orders').fetchone()[0]==0
        assert conn.execute('SELECT count(*) FROM paper_fills').fetchone()[0]==0
        assert conn.execute('SELECT cash_units FROM simulated_accounts').fetchone()[0]==10_000_000_000
        row=conn.execute('SELECT context_json,result_json FROM ai_decisions WHERE request_key=?',('advisory',)).fetchone()
        assert json.loads(row['context_json'])['decision_policy']=='advisory'
        assert json.loads(row['result_json'])==result


def test_stale_indicators_are_advisory_warning_even_with_fresh_quote(service):
    original=service.context
    def context(*args):
        c=original(*args);c['indicators']['candle_open_timestamp']=utc_timestamp(NOW-timedelta(minutes=10));return c
    service.context=context
    calls=advisory_provider(service)
    assert run(service,'strict')['reason']=='stale_indicators'
    assert not calls
    result=advisory(service)
    assert result['decision']=='BUY' and result['status']=='accepted'
    assert 'stale_indicators' in result['warnings']
    assert 'stale_or_delayed_market_data' not in result['warnings']


@pytest.mark.parametrize('missing',['sma20','sma50','indicators','all_market_data'])
def test_advisory_missing_references_remain_null(service,missing):
    original=service.context
    def context(*args):
        c=original(*args)
        if missing in ('sma20','sma50'):c['indicators'][missing]=None
        else:c['indicators']=None
        if missing=='all_market_data':c['market']=None;c['completed_candles']=[]
        return c
    service.context=context
    calls=advisory_provider(service,'HOLD')
    result=advisory(service)
    assert result['status']=='accepted' and result['decision']=='HOLD'
    assert 'missing_indicators' in result['warnings']
    if missing in ('indicators','all_market_data'):
        assert result['parsed_response']['sma20'] is None and result['parsed_response']['sma50'] is None
    else:assert result['parsed_response'][missing] is None
    if missing=='all_market_data':
        assert result['parsed_response']['market_timestamp'] is None
        assert 'market_data_unavailable' in result['warnings'] and 'completed_candles_unavailable' in result['warnings']
    assert len(calls)==1


def test_advisory_offline_feed_and_replay_are_saved_context(service):
    service.market.snapshot=lambda symbol:{'state':'unavailable'}
    calls=advisory_provider(service,'HOLD')
    assert run(service,'strict')['reason']=='feed_unavailable'
    result=advisory(service,mode='replay')
    assert result['status']=='accepted' and result['policy']=='advisory'
    assert 'feed_unavailable' in result['warnings']
    assert 'saved_context_not_replay_cursor' in result['warnings']
    assert calls[0]['mode']=='replay'


def test_advisory_context_change_does_not_replace_frozen_references(service):
    advisory_provider(service)
    original=service.provider.request
    async def request(settings,context):
        raw=await original(settings,context)
        service.database.insert_observation(symbol='AAPL',data_source='yahoo_finance',source_observation_id='advisory-new-fixture',
            observation_type='raw_provider',data_mode='delayed',source_timestamp=NOW,received_timestamp=NOW,payload={'price':101,'fixture':True})
        return raw
    service.provider.request=request
    result=advisory(service)
    assert result['status']=='accepted' and result['decision']=='BUY'
    assert 'market_or_account_context_changed' in result['warnings']
    assert result['context']['market']['price']==100
    assert result['parsed_response']['market_timestamp']==utc_timestamp(NOW-timedelta(seconds=1))


@pytest.mark.parametrize('change,reason',[
    ({'decision':'SHORT'},'invalid_model_response'),({'symbol':'MSFT'},'symbol_mismatch'),
    ({'market_timestamp':None},'market_timestamp_mismatch'),({'sma20':101},'indicator_mismatch'),
    ({'sma50':None},'indicator_mismatch'),({'explanation':''},'invalid_model_response'),
])
def test_advisory_invalid_model_result_is_identified_application_hold(service,change,reason):
    advisory_provider(service,change=change)
    result=advisory(service)
    assert result['status']=='rejected' and result['reason']==reason
    assert result['decision']=='HOLD' and result['recommendation_origin']=='application_fallback'
    assert result['explanation'].startswith('Application fallback HOLD:')
    assert result['confidence_description'] is None
    assert result['trading_eligible'] is False and result['execution_enabled'] is False


@pytest.mark.parametrize('reason',['provider_timeout','provider_unavailable','invalid_model_response'])
def test_advisory_failure_returns_fallback_without_fabricated_model_result(service,reason):
    async def request(*args):
        if reason=='invalid_model_response':return 'not JSON'
        raise ProviderFailure(reason)
    service.provider.request=request
    result=advisory(service)
    assert result['reason']==reason and result['status']=='rejected'
    assert result['decision']=='HOLD' and result['recommendation_origin']=='application_fallback'
    assert result['parsed_response'] is None
    assert result['action']=='NO_ACTION'


def test_advisory_missing_credentials_and_duplicate_attempts(service):
    from dataclasses import replace
    service.settings=replace(service.settings,ai_api_key='')
    result=advisory(service)
    assert result['decision']=='HOLD' and result['reason']=='provider_not_configured'
    service.database.initialize()
    assert advisory(service)==result and service.provider.calls==0
    with pytest.raises(ValueError,match='request_id_conflict'):run(service,'advisory')


def test_advisory_success_duplicate_and_policy_conflict(service):
    calls=advisory_provider(service)
    first=advisory(service)
    service.clock=lambda:NOW+timedelta(minutes=1)
    assert advisory(service)==first and len(calls)==1
    with pytest.raises(ValueError,match='request_id_conflict'):run(service,'advisory')
    service.clock=lambda:NOW
    run(service,'strict')
    with pytest.raises(ValueError,match='request_id_conflict'):advisory(service,'strict')


def test_advisory_api_is_explicit_and_strict_remains_default(service):
    app=create_app(Settings(database_path=service.database.path,feed_enabled=False,ai_api_key='',ai_model=''))
    app.state.ai=service
    service.clock=lambda:NOW+timedelta(minutes=10)
    calls=advisory_provider(service)
    with TestClient(app) as client:
        body={'request_id':'api-strict','symbol':'AAPL'}
        assert client.post('/api/ai/decision',json=body).json()['reason']=='stale_or_delayed_market_data'
        body.update(request_id='api-advisory',policy='advisory')
        result=client.post('/api/ai/decision',json=body).json()
        assert result['status']=='accepted' and result['policy']=='advisory'
        body['policy']='strict'
        assert client.post('/api/ai/decision',json=body).status_code==409
        body['policy']='unrestricted'
        assert client.post('/api/ai/decision',json=body).status_code==422
    assert len(calls)==1


def test_advisory_prompt_discloses_snapshot_and_null_references(service,monkeypatch):
    from app.services.ai_decisions import OpenRouter
    captured=[]
    async def complete(self,settings,messages,**kwargs):captured.extend(messages);return '{}'
    monkeypatch.setattr(OpenRouter,'complete',complete)
    context=service.context('AAPL','1m','live')
    context.update(decision_policy='advisory',advisory_warnings=['stale_indicators'])
    asyncio.run(OpenRouter().request(service.settings,context))
    assert 'manual advisory' in captured[0]['content'] and 'null' in captured[0]['content']
    assert json.loads(captured[1]['content'])['advisory_warnings']==['stale_indicators']
