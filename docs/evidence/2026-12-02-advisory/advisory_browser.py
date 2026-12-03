"""Recorded Yahoo chart plus MOCKED AI: no external calls or main-account access."""
import json,sys
from pathlib import Path
from datetime import datetime,timedelta
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT/'backend'))
WORKSPACE=Path('/Users/masonfetrow/Documents/ChatGPT/assignment 4')
EVIDENCE=WORKSPACE/'docs/evidence/2026-12-02-advisory'
from app.config import Settings
from app.main import create_app
from app.services.database import Database
from app.services.market_repository import MarketRepository
from app.services.normalization import normalize_message
from app.services.ai_decisions import ProviderFailure
settings=Settings(database_path=ROOT/'browser.sqlite3',feed_enabled=False,ai_api_key='fixture-only',ai_model='mock/advisory',vision_model='mock/vision',audio_api_key='',cors_origins=('http://127.0.0.1:5181',))
db=Database(settings.database_path);db.initialize()
repo=MarketRepository(db,symbol='AAPL',interval='1m',data_mode='delayed')
for row in json.loads((WORKSPACE/'docs/evidence/2026-11-30-final/yahoo-provider.json').read_text())['observations']:
 receipt=datetime.fromisoformat(row['received_timestamp'].replace('Z','+00:00'))
 repo.ingest(normalize_message(row['metadata']['original'],receipt,symbol='AAPL',data_mode='delayed'),receipt)
repo.complete_due(receipt+timedelta(minutes=1))
app=create_app(settings);trace=[]
def record(event):
 trace.append(event);(EVIDENCE/'browser-request-trace.json').write_text(json.dumps(trace,indent=2)+'\n')
class Vision:
 async def supports_image(self,settings):return True
 async def complete(self,settings,messages):
  record({'type':'vision','actual_image_part':messages[-1]['content'][1]['type']=='image_url'})
  return 'MOCKED chart interpretation for browser verification. The image contains old recorded Yahoo candles; this fixture is not a live model result.'
class Model:
 calls=0
 async def request(self,settings,context):
  self.calls+=1;record({'type':'model','call':self.calls,'policy':context.get('decision_policy'),'warnings':context.get('advisory_warnings')})
  if self.calls==2:raise ProviderFailure('provider_timeout')
  p=context['indicators'] or {};q=context['market'] or {}
  return json.dumps({'decision':'BUY' if self.calls==1 else 'HOLD','symbol':context['symbol'],'market_timestamp':q.get('source_timestamp'),'sma20':p.get('sma20'),'sma50':p.get('sma50'),'explanation':'MOCKED advisory for UI verification only. These recorded candles are stale and SMA history is unavailable; no trade is authorized.'})
app.state.vision.provider=Vision();app.state.ai.provider=Model()
original=app.state.ai.decide
async def traced(request_key,symbol,interval,mode,*,policy='strict'):
 record({'type':'decision','request_id':request_key,'symbol':symbol,'interval':interval,'mode':mode,'policy':policy})
 return await original(request_key,symbol,interval,mode,policy=policy)
app.state.ai.decide=traced
if __name__=='__main__':
 import uvicorn
 uvicorn.run(app,host='127.0.0.1',port=8008)
