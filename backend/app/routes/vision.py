"""Bounded image request parsing before JSON decoding; no file URLs accepted."""
import json
from typing import Literal
from fastapi import APIRouter,Request,HTTPException
from pydantic import BaseModel,ConfigDict,Field,ValidationError,AwareDatetime,model_validator
from app.routes.market import Symbol,Interval
from app.services.vision import MAX_BODY_BYTES,ImageInputError,VisionLimitError
router=APIRouter(prefix='/api/ai',tags=['chart interpretation'])
class Metadata(BaseModel):
    model_config=ConfigDict(extra='forbid')
    symbol:Symbol
    interval:Interval
    mode:Literal['live','replay','recorded','simulated']
    source:str=Field(max_length=100)
    feed_status:str=Field(max_length=80)
    data_age_seconds:float|None=Field(default=None,ge=0,allow_inf_nan=False)
    captured_at:AwareDatetime
    range_start:AwareDatetime|None=None
    range_end:AwareDatetime|None=None
    labels:str=Field(default='',max_length=400)
    @model_validator(mode='after')
    def ordered(self):
        if (self.range_start is None)!=(self.range_end is None):raise ValueError('Both range bounds required')
        if self.range_start and self.range_start>self.range_end:raise ValueError('Invalid chart range')
        return self
class VisionRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    image:str=Field(min_length=1,max_length=MAX_BODY_BYTES)
    metadata:Metadata
@router.get('/vision/status')
def status(request:Request):return request.app.state.vision.status()
@router.post('/vision')
async def analyze(request:Request):
    if request.headers.get('content-type','').split(';')[0]!='application/json':raise HTTPException(415,'JSON chart-image request required')
    size=request.headers.get('content-length')
    if size:
        try:
            if int(size)>MAX_BODY_BYTES:raise HTTPException(413,'Vision request exceeds 3 MiB')
        except ValueError:raise HTTPException(400,'Invalid content length') from None
    content=bytearray()
    async for chunk in request.stream():
        if len(content)+len(chunk)>MAX_BODY_BYTES:raise HTTPException(413,'Vision request exceeds 3 MiB')
        content.extend(chunk)
    try:body=VisionRequest.model_validate_json(content)
    except (ValidationError,ValueError):raise HTTPException(422,'Invalid image or chart metadata') from None
    try:return await request.app.state.vision.analyze(body.image,body.metadata.model_dump(mode='json'))
    except ImageInputError as exc:raise HTTPException(413 if 'too_large' in str(exc) else 422,str(exc)) from exc
    except VisionLimitError as exc:raise HTTPException(429,'One image request at a time; maximum six per minute',headers={'Retry-After':'60'}) from exc
