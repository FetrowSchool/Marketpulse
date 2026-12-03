"""Explicit opt-in for SIMULATED SMA/AI agreement trading."""
from fastapi import APIRouter, Request
from app.routes.strategy import Controls
from app.routes.paper import call
from app.services.ai_demo import build_demo
from pydantic import BaseModel, ConfigDict
router=APIRouter(prefix='/api/ai-strategy',tags=['AI simulated strategy'])

class DemoRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')

@router.get('/status')
def status(request: Request):
    return call(request.app.state.ai_strategy.status)

@router.post('/config')
def configure(request: Request,body: Controls):
    return call(request.app.state.ai_strategy.configure,body.enabled,
                body.symbol.value if body.symbol else None,body.interval.value if body.interval else None)

@router.post('/demo')
def demonstration(body: DemoRequest | None = None):
    # Deliberately no Request/application DB access: all activity is disposable.
    return call(build_demo)
