"""Same-origin signaling and scoped read-only voice tools."""
import sqlite3
from typing import Literal
from fastapi import APIRouter,HTTPException,Request
from pydantic import BaseModel,ConfigDict,Field,model_validator
from app.routes.market import Symbol,Interval
from app.services.voice import VoiceFailure,VoiceConflict,VoiceNotFound
router=APIRouter(prefix='/api/voice',tags=['live audio'])
class Start(BaseModel):
    model_config=ConfigDict(extra='forbid')
    request_id:str=Field(min_length=1,max_length=100,pattern=r'^[A-Za-z0-9_-]+$')
    sdp:str=Field(min_length=20,max_length=65536)
    symbol:Symbol
    interval:Interval
    mode:Literal['live','replay']='live'
    @model_validator(mode='after')
    def audio_only(self):
        if not self.sdp.startswith('v=0') or 'm=audio' not in self.sdp or 'm=video' in self.sdp:raise ValueError('Audio SDP required')
        return self
class Session(BaseModel):
    model_config=ConfigDict(extra='forbid')
    session_id:str=Field(min_length=20,max_length=100,pattern=r'^[A-Za-z0-9_-]+$')
class Tool(Session):
    name:Literal['get_workstation_context']
    arguments:dict=Field(default_factory=dict)
    @model_validator(mode='after')
    def no_arguments(self):
        if self.arguments:raise ValueError('This read-only tool accepts no arguments')
        return self
async def invoke(fn,*args):
    try:return await fn(*args)
    except VoiceFailure as exc:raise HTTPException(503,str(exc)) from exc
    except VoiceConflict as exc:raise HTTPException(409,str(exc)) from exc
    except VoiceNotFound as exc:raise HTTPException(404,'Voice session not found') from exc
    except (sqlite3.Error,OSError) as exc:raise HTTPException(503,'Voice storage unavailable') from exc
@router.get('/config')
def config(request:Request):return request.app.state.voice.config()
@router.post('/sessions')
async def create(request:Request,body:Start):
    return await invoke(request.app.state.voice.create,body.request_id,body.sdp,body.symbol.value,body.interval.value,body.mode)
@router.post('/sessions/end')
async def end(request:Request,body:Session):return await invoke(request.app.state.voice.end,body.session_id)
@router.post('/sessions/heartbeat')
async def heartbeat(request:Request,body:Session):return await invoke(request.app.state.voice.heartbeat,body.session_id)
@router.post('/context')
async def context(request:Request,body:Tool):
    import asyncio
    return await invoke(lambda identifier:asyncio.to_thread(request.app.state.voice.context,identifier),body.session_id)

class VoiceBodyLimit:
    """Bound signaling JSON and reject browser origins outside configured local origins."""
    def __init__(self,app,origins):self.app,self.origins=app,set(origins)
    async def __call__(self,scope,receive,send):
        if scope['type']!='http' or not scope['path'].startswith('/api/voice') or scope['method']!='POST':return await self.app(scope,receive,send)
        from starlette.responses import JSONResponse
        headers=dict(scope.get('headers',[]));origin=headers.get(b'origin',b'').decode()
        if origin and origin not in self.origins:return await JSONResponse({'detail':'Voice origin not allowed'},403)(scope,receive,send)
        chunks=[];size=0
        while True:
            message=await receive()
            if message['type']=='http.disconnect':return
            part=message.get('body',b'');size+=len(part)
            if size>100000:return await JSONResponse({'detail':'Voice request too large'},413)(scope,receive,send)
            chunks.append(part)
            if not message.get('more_body'):break
        delivered=False
        async def bounded():
            nonlocal delivered
            if delivered:return await receive()
            delivered=True;return {'type':'http.request','body':b''.join(chunks),'more_body':False}
        await self.app(scope,bounded,send)
