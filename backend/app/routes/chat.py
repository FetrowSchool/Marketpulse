"""Read-only workstation conversations. No trading tools are exposed."""
import asyncio
import sqlite3
from typing import Literal
from fastapi import APIRouter,Request,HTTPException
from pydantic import BaseModel,ConfigDict,Field
from app.routes.market import Symbol,Interval
router=APIRouter(prefix='/api/ai',tags=['grounded chat'])
class ChatRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    message:str=Field(min_length=1,max_length=4000)
    symbol:Symbol=Symbol('AAPL')
    interval:Interval=Interval('1m')
    mode:Literal['live','replay']='live'
    conversation_id:str|None=Field(default=None,min_length=1,max_length=100)
    request_id:str|None=Field(default=None,min_length=1,max_length=100,pattern=r'^[A-Za-z0-9_-]+$')
def call(fn,*args,**kwargs):
    try:return fn(*args,**kwargs)
    except LookupError as exc:raise HTTPException(404,'Conversation not found') from exc
    except ValueError as exc:raise HTTPException(409,str(exc)) from exc
    except (sqlite3.Error,OSError) as exc:raise HTTPException(503,'Chat storage unavailable; retry the same request identity') from exc
@router.post('/chat')
def chat(request:Request,body:ChatRequest):
    return call(lambda:asyncio.run(request.app.state.chat.send(body.message,body.symbol.value,body.interval.value,body.mode,body.conversation_id,body.request_id)))
@router.get('/chat/{conversation_id}')
def history(request:Request,conversation_id:str):
    return call(request.app.state.chat.history,conversation_id)
