"""Disposable full-application audit. Synthetic MSFT, recorded AAPL. No main account."""
import sys, json, tempfile, os, hashlib
from pathlib import Path
from datetime import datetime,timedelta,timezone
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT/'backend'))
WORKSPACE=Path('/Users/masonfetrow/Documents/ChatGPT/assignment 4')
EVIDENCE=WORKSPACE/'docs/evidence/2026-11-30-final'
# Reuse expressly authorized local keys in process memory only; never print/copy them.
for line in (WORKSPACE/'backend/.env').read_text().splitlines():
 key,sep,value=line.strip().partition('=')
 if sep and key in {'OPENROUTER_API_KEY','MARKETPULSE_AI_MODEL','MARKETPULSE_VISION_MODEL','OPENAI_API_KEY','MARKETPULSE_AUDIO_MODEL'}:
  os.environ[key]=value.strip().strip('"').strip("'")
from app.main import create_app
from app.config import Settings
from app.services.database import Database
from app.services.market_repository import MarketRepository
from app.services.normalization import normalize_message
from app.services.vision import VisionProvider
settings=Settings(database_path=ROOT/'audit.sqlite3',feed_enabled=False,cors_origins=('http://127.0.0.1:5177',),ai_timeout_seconds=60)
db=Database(settings.database_path);db.initialize()
with db.connect() as c:empty=c.execute('SELECT COUNT(*) FROM observations').fetchone()[0]==0
if empty:
 captured=json.loads((WORKSPACE/'docs/evidence/yahoo-stream-2026-11-08.json').read_text())['observations'][0]
 receipt=datetime.fromisoformat(captured['received_timestamp'].replace('Z','+00:00'))
 repository=MarketRepository(db,symbol='AAPL',interval='1m',intervals=('1m','5m','15m'),data_mode='delayed')
 repository.ingest(normalize_message(captured['metadata']['original'],receipt,symbol='AAPL',data_mode='delayed'),receipt)
 repository.complete_due(receipt+timedelta(minutes=15))
 base=datetime(2026,1,6,15,tzinfo=timezone.utc)
 for i,close in enumerate([100]*50+[120,80,80,90]):
  opening=125 if i==51 else 90 if i==53 else close
  stamp=base+timedelta(minutes=i)
  db.insert_observation(symbol='MSFT',data_source='yahoo_finance',source_observation_id=f'audit-synthetic-msft-{i}',observation_type='constructed_candle',data_mode='simulated',source_timestamp=stamp+timedelta(seconds=59),received_timestamp=stamp+timedelta(minutes=1),candle_interval='1m',candle_open_timestamp=stamp,open=opening,high=max(opening,close)+1,low=min(opening,close)-1,close=close,volume=1000+i*20,candle_complete=True,payload={'fixture':True,'candle_origin':'locally_constructed','volume_semantics':'interval_volume','volume_reliable':True,'notice':'Explicit synthetic audit candle, not Yahoo data'})
app=create_app(settings)
class ObservedVision(VisionProvider):
 async def complete(self,settings,messages):
  import base64
  content=messages[-1]['content'];image=content[1]['image_url']['url'];raw=base64.b64decode(image.split(',')[1])
  (EVIDENCE/'browser-chart.png').write_bytes(raw)
  (EVIDENCE/'vision-transmission.json').write_text(json.dumps({'model':settings.ai_model,'image_content_part':True,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'metadata':json.loads(content[0]['text'])},indent=2)+'\n')
  answer=await super().complete(settings,messages)
  (EVIDENCE/'vision-answer.txt').write_text(answer+'\n')
  return answer
app.state.vision.provider=ObservedVision()
if __name__=='__main__':
 import uvicorn
 uvicorn.run(app,host='127.0.0.1',port=8004)
