"""Mocked provider; generated test images are explicitly synthetic."""
import asyncio,base64,io,json
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from app.config import Settings
from app.main import create_app
from app.services.vision import Vision,decode_image,ImageInputError,VisionLimitError,MAX_IMAGE_BYTES
from app.services.ai_decisions import ProviderFailure

def png(size=(320,200),fmt='PNG'):
    out=io.BytesIO();Image.new('RGB',size,'navy').save(out,format=fmt)
    return 'data:image/'+('jpeg' if fmt=='JPEG' else 'png')+';base64,'+base64.b64encode(out.getvalue()).decode()

def metadata():return dict(symbol='AAPL',interval='1m',mode='simulated',source='synthetic test',feed_status='unavailable',data_age_seconds=None,captured_at='2026-11-29T00:00:00Z',range_start=None,range_end=None)
class Provider:
    supported=True
    failure=None
    messages=None
    async def supports_image(self,settings):return self.supported
    async def complete(self,settings,messages):
        self.messages=messages
        if self.failure:raise self.failure
        return 'The test image is blank; there are no readable candles. Visual interpretation is uncertain.'
@pytest.fixture
def service():return Vision(Settings(feed_enabled=False,vision_model='mock/vision',ai_api_key='mock-secret'),Provider())

def test_actual_image_content_and_no_account_context(service):
    result=asyncio.run(service.analyze(png(),metadata()))
    assert result['status']=='complete' and not result['execution_enabled']
    content=service.provider.messages[1]['content']
    assert content[1]['type']=='image_url'
    raw=base64.b64decode(content[1]['image_url']['url'].split(',')[1])
    assert Image.open(io.BytesIO(raw)).size==(320,200)
    assert 'account' not in json.loads(content[0]['text'])
    assert result['image']['width']==320
@pytest.mark.parametrize('image',[None,'','data:image/svg+xml;base64,AAAA','data:image/png;base64,??','data:image/png;base64,aGVsbG8=',png((32,32)),png((4097,64)),png(fmt='JPEG').replace('image/jpeg','image/png')])
def test_invalid_images(image):
    with pytest.raises(ImageInputError):decode_image(image)
def test_oversized_image():
    with pytest.raises(ImageInputError,match='too_large'):decode_image('data:image/png;base64,'+'A'*(MAX_IMAGE_BYTES*2))
def test_jpeg_accepted_and_normalized():
    raw,w,h=decode_image(png(fmt='JPEG'))
    assert raw.startswith(b'\x89PNG') and (w,h)==(320,200)
@pytest.mark.parametrize('reason',['provider_timeout','provider_unavailable'])
def test_failures(service,reason):
    service.provider.failure=ProviderFailure(reason)
    result=asyncio.run(service.analyze(png(),metadata()))
    assert result['error']==reason and result['interpretation'] is None
    assert not service.active

def test_text_only_model_is_rejected(service):
    service.provider.supported=False
    assert asyncio.run(service.analyze(png(),metadata()))['error']=='model_does_not_support_image_input'
    assert service.provider.messages is None

def test_request_limits(service):
    for _ in range(6):asyncio.run(service.analyze(png(),metadata()))
    with pytest.raises(VisionLimitError):asyncio.run(service.analyze(png(),metadata()))

def test_http_limits_validation_and_success(tmp_path):
    app=create_app(Settings(database_path=tmp_path/'vision.sqlite3',feed_enabled=False,vision_model='mock/vision',ai_api_key='mock-secret'))
    app.state.vision.provider=Provider()
    with TestClient(app) as client:
        assert client.get('/api/ai/vision/status').json()['configured']
        for body in ({'metadata':metadata()},{'image':png(),'metadata':{**metadata(),'symbol':'BAD'}},{'image':'not image','metadata':metadata()}):
            assert client.post('/api/ai/vision',json=body).status_code==422
        assert client.post('/api/ai/vision',content=b'x'*(3*1024*1024+1),headers={'content-type':'application/json'}).status_code==413
        r=client.post('/api/ai/vision',json={'image':png(),'metadata':metadata()})
        assert r.status_code==200 and r.json()['status']=='complete'
        assert client.get('/api/paper/orders').json()['orders']==[]
        assert client.post('/api/ai/vision',content='hello').status_code==415

def test_vision_budget_does_not_change_text_default(monkeypatch):
    from app.services.vision import VisionProvider
    from app.services.ai_decisions import OpenRouter
    seen=[]
    async def complete(self,settings,messages,max_tokens=1500):
        seen.append(max_tokens);return 'Visible chart description'
    monkeypatch.setattr(OpenRouter,'complete',complete)
    settings=Settings(feed_enabled=False)
    asyncio.run(VisionProvider().complete(settings,[]))
    asyncio.run(OpenRouter().complete(settings,[]))
    assert seen==[6000,1500]
