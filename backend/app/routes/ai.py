"""AI recommendation API; no execution capability."""
import sqlite3
import asyncio
from typing import Literal
from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from app.routes.market import Symbol, Interval

router = APIRouter(prefix='/api/ai', tags=['AI decision support'])


class DecisionRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    request_id: str = Field(min_length=1, max_length=100, pattern=r'^[A-Za-z0-9_-]+$')
    symbol: Symbol
    interval: Interval = Interval('1m')
    mode: Literal['live','replay'] = 'live'
    policy: Literal['strict','advisory'] = 'strict'


@router.get('/status')
def status(request: Request):
    return request.app.state.ai.status()


@router.post('/decision')
def decision(request: Request, body: DecisionRequest):
    try:
        return asyncio.run(request.app.state.ai.decide(body.request_id, body.symbol.value, body.interval.value, body.mode, policy=body.policy))
    except ValueError as exc:
        raise HTTPException(409, 'Request identity already used for another selection') from exc
    except (sqlite3.Error, OSError) as exc:
        raise HTTPException(503, 'AI decision storage unavailable; retry with the same request_id') from exc
