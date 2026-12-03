"""Isolated browser fixture: actual recorded Yahoo chart, mocked vision, real safe decision rejection."""
import sys,json
from pathlib import Path
from datetime import datetime,timedelta
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT/'backend'))
WORKSPACE=Path('/Users/masonfetrow/Documents/ChatGPT/assignment 4')
EVIDENCE=WORKSPACE/'docs/evidence/2026-12-02-decision-timeout'
from app.config import Settings
from app.main import create_app
from app.services.database import Database
from app.services.market_repository import MarketRepository
from app.services.normalization import normalize_message
from app.services.ai_decisions import ProviderFailure
settings=Settings(database_path=ROOT/'browser.sqlite3',feed_enabled=False,ai_api_key='fixture-only',ai_model='mock/decision',vision_model='mock/vision',audio_api_key='',cors_origins=('http://127.0.0.1:5180',))
db=Database(settings.database_path);db.initialize()
repo=MarketRepository(db,symbol='AAPL',interval='1m',data_mode='delayed')
for row in json.loads((WORKSPACE/'docs/evidence/2026-11-30-final/yahoo-provider.json').read_text())['observations']:
 receipt=datetime.fromisoformat(row['received_timestamp'].replace('Z','+00:00'))
 repo.ingest(normalize_message(row['metadata']['original'],receipt,symbol='AAPL',data_mode='delayed'),receipt)
repo.complete_due(receipt+timedelta(minutes=1))
app=create_app(settings)
trace=[]
def record(event):
 trace.append(event);(EVIDENCE/'browser-request-trace.json').write_text(json.dumps(trace,indent=2)+'\n')
class FixtureVision:
 calls=0
 async def supports_image(self,settings):return True
 async def complete(self,settings,messages):
  self.calls+=1
  content=messages[-1]['content'];record({'type':'vision','call':self.calls,'actual_image_part':content[1]['type']=='image_url','metadata':json.loads(content[0]['text'])})
  if self.calls==2:raise ProviderFailure('provider_timeout')
  return 'MOCKED VISION RESPONSE for UI verification. The actual screenshot shows recorded Yahoo candles. This fixture does not establish live-model interpretation.'
class ForbiddenText:
 async def request(self,*args):raise AssertionError('Recorded stale data must not call a text provider')
app.state.vision.provider=FixtureVision();app.state.ai.provider=ForbiddenText()
original_decide=app.state.ai.decide
async def observed_decide(request_key,symbol,interval,mode):
 record({'type':'decision','request_id':request_key,'symbol':symbol,'interval':interval,'mode':mode})
 if len([e for e in trace if e['type']=='decision'])==1:return {'status':'rejected','reason':'provider_timeout','symbol':symbol,'interval':interval,'decision':None,'action':'NO_ACTION','execution_enabled':False}
 return await original_decide(request_key,symbol,interval,mode)
app.state.ai.decide=observed_decide
if __name__=='__main__':
 import uvicorn
 uvicorn.run(app,host='127.0.0.1',port=8007)
