"""Mocked native-call signaling; no microphones, network, or user accounts."""
import asyncio,json
from datetime import datetime,timezone,timedelta
from types import SimpleNamespace
from contextlib import closing
import pytest,httpx
from fastapi.testclient import TestClient
from app.config import Settings
from app.main import create_app
from app.services.chat import Chat
from app.services.voice import Voice,VoiceFailure,VoiceConflict,RealtimeProvider
SDP='v=0\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\n'
class Provider:
    calls=0;closed=None;failure=None;close_ok=True
    async def create(self,sdp,context):
        self.calls+=1;self.context=context
        if self.failure:raise self.failure
        return 'rtc_mock',SDP
    async def hangup(self,call_id):self.closed=call_id;return self.close_ok
@pytest.fixture
def voice(db):
    settings=Settings(database_path=db.path,feed_enabled=False,audio_api_key='secret-test-key',audio_session_seconds=30)
    clock=[datetime(2026,11,29,tzinfo=timezone.utc)]
    service=Voice(db,settings,Chat(db,settings,SimpleNamespace(snapshot=lambda symbol:{'state':'disconnected'})),Provider(),lambda:clock[0])
    service.test_clock=clock
    return service
async def create(service,key='one'):return await service.create(key,SDP,'AAPL','1m','live')
def test_create_context_and_cleanup(voice):
    async def scenario():
        result=await create(voice)
        assert 'secret-test-key' not in json.dumps(result)
        assert result['transport']=='webrtc_unified_backend_signaling'
        assert result['context']['account']['cash']=='10000.000000'
        assert voice.context(result['session_id'])['symbol']=='AAPL'
        assert (await voice.heartbeat(result['session_id']))['state']=='active'
        await voice.end(result['session_id'])
        assert voice.provider.closed=='rtc_mock'
        assert (await voice.end(result['session_id']))['state']=='ended'
        with pytest.raises(VoiceConflict):voice.context(result['session_id'])
        await create(voice,'two');await voice.stop()
    asyncio.run(scenario())
@pytest.mark.parametrize('reason',['voice_provider_timeout','voice_provider_unavailable','voice_credentials_rejected'])
def test_provider_failure(voice,reason):
    voice.provider.failure=VoiceFailure(reason)
    with pytest.raises(VoiceFailure,match=reason):asyncio.run(create(voice))
    with closing(voice.database.read_connection()) as conn:assert conn.execute('SELECT state FROM voice_sessions').fetchone()[0]=='failed'
def test_expiration_duplicate_and_recovery(voice):
    async def scenario():
        result=await create(voice)
        with pytest.raises(VoiceConflict):await create(voice)
        assert voice.provider.calls==1
        voice.test_clock[0]+=timedelta(seconds=31)
        await voice.sweep();assert voice.row(result['session_id'])['state']=='ended'
        await create(voice,'two');await voice.start()
        assert voice.provider.closed=='rtc_mock'
        await voice.stop()
    asyncio.run(scenario())
def test_heartbeat_loss_and_failed_hangup_retry(voice):
    async def scenario():
        result=await create(voice)
        voice.provider.close_ok=False
        assert (await voice.end(result['session_id']))['state']=='cleanup_pending'
        with pytest.raises(VoiceConflict):await create(voice,'another')
        voice.provider.close_ok=True;await voice.sweep()
        assert voice.row(result['session_id'])['state']=='ended'
    asyncio.run(scenario())
@pytest.mark.parametrize('kwargs',[{'audio_provider':'other'},{'audio_model':'text-model'},{'audio_session_seconds':99999},{'audio_voice':'fake'},{'audio_timeout_seconds':float('nan')}])
def test_invalid_configuration(kwargs):
    with pytest.raises(ValueError):Settings(**kwargs)
def test_http_readonly_validation_missing_key_and_bounds(tmp_path):
    app=create_app(Settings(database_path=tmp_path/'voice.sqlite3',feed_enabled=False,audio_api_key=''))
    body={'request_id':'fixture','sdp':SDP,'symbol':'AAPL','interval':'1m'}
    with TestClient(app) as c:
        assert c.get('/api/voice/config').json()['configured'] is False
        assert c.post('/api/voice/sessions',json=body).status_code==503
        assert c.post('/api/voice/sessions',json={**body,'symbol':'BAD'}).status_code==422
        assert c.post('/api/voice/context',json={'session_id':'x'*32,'name':'execute_order','arguments':{}}).status_code==422
        assert c.post('/api/voice/context',json={'session_id':'x'*32,'name':'get_workstation_context','arguments':{'symbol':'MSFT'}}).status_code==422
        assert c.post('/api/voice/sessions',content=b'x'*100001).status_code==413
        assert c.post('/api/voice/sessions',json=body,headers={'origin':'https://evil.example'}).status_code==403
        assert c.get('/api/paper/orders').json()['orders']==[]
def test_provider_documented_transport(monkeypatch):
    seen=[]
    async def handle(request):
        seen.append(request)
        if request.url.path.endswith('/hangup'):return httpx.Response(200)
        return httpx.Response(201,text=SDP,headers={'location':'https://api.openai.com/v1/realtime/calls/rtc_test'})
    client=httpx.AsyncClient
    monkeypatch.setattr(httpx,'AsyncClient',lambda **kw:client(transport=httpx.MockTransport(handle),**kw))
    p=RealtimeProvider(Settings(audio_api_key='secret-test-key'))
    async def scenario():
        assert (await p.create(SDP,{'symbol':'AAPL'}))[0]=='rtc_test'
        assert await p.hangup('rtc_test')
    asyncio.run(scenario())
    body=seen[0].content.decode()
    assert 'name="sdp"' in body and 'name="session"' in body
    assert '"output_modalities":["audio"]' in body and 'get_workstation_context' in body
    assert seen[0].url.path=='/v1/realtime/calls'
    assert seen[1].url.path=='/v1/realtime/calls/rtc_test/hangup'

def test_heartbeat_abandonment_before_duration(voice):
    from dataclasses import replace
    voice.settings=replace(voice.settings,audio_session_seconds=120)
    async def scenario():
        result=await create(voice)
        voice.test_clock[0]+=timedelta(seconds=31)
        await voice.sweep()
        assert voice.row(result['session_id'])['reason']=='browser_heartbeat_lost'
        assert voice.provider.closed=='rtc_mock'
    asyncio.run(scenario())

def test_service_timeout_is_visible(voice):
    async def fail(*args):raise asyncio.TimeoutError()
    voice.provider.create=fail
    with pytest.raises(VoiceFailure,match='voice_provider_timeout'):asyncio.run(create(voice))

def test_shutdown_closes_known_call_even_if_database_fails(voice,monkeypatch):
    import sqlite3
    async def scenario():
        await create(voice)
        def broken():raise sqlite3.OperationalError('injected read failure')
        monkeypatch.setattr(voice.database,'read_connection',broken)
        await voice.stop()
        assert voice.provider.closed=='rtc_mock'
        assert voice.error=='voice_cleanup_storage_unavailable'
    asyncio.run(scenario())

def test_provider_invalid_answer_is_hung_up(monkeypatch):
    paths=[]
    async def handle(request):
        paths.append(request.url.path)
        return httpx.Response(201,text='not SDP',headers={'location':'/v1/realtime/calls/rtc_bad'}) if len(paths)==1 else httpx.Response(200)
    client=httpx.AsyncClient
    monkeypatch.setattr(httpx,'AsyncClient',lambda **kw:client(transport=httpx.MockTransport(handle),**kw))
    with pytest.raises(VoiceFailure,match='invalid_provider_sdp'):
        asyncio.run(RealtimeProvider(Settings(audio_api_key='test-key')).create(SDP,{}))
    assert paths[-1]=='/v1/realtime/calls/rtc_bad/hangup'
