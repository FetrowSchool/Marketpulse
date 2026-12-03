"""Auditable recorded-data rejection and separate mocked agreement/accounting trace."""
import sys,json,asyncio,tempfile,hashlib,sqlite3
from pathlib import Path
from datetime import datetime,timedelta,timezone
from types import SimpleNamespace
ROOT=Path(__file__).parent;sys.path[:0]=[str(ROOT/'backend'),str(ROOT/'backend/tests')]
OUT=Path('/Users/masonfetrow/Documents/ChatGPT/assignment 4/docs/evidence/2026-11-30-final')
from app.config import Settings
from app.services.database import Database
from app.services.market_repository import MarketRepository,serialize
from app.services.normalization import normalize_message
from app.services.indicators import saved_snapshot
from app.services.ai_decisions import AIDecisions
from app.services.paper_account import PaperAccount
from app.services.replay import ReplayRepository,ReplaySession
from app.main import create_app
from fastapi.testclient import TestClient
import test_ai_strategy as cases

def dump(name,data):(OUT/name).write_text(json.dumps(data,indent=2)+'\n')
with tempfile.TemporaryDirectory() as tmp:
 db=Database(Path(tmp)/'recorded.sqlite3');db.initialize()
 repo=MarketRepository(db,symbol='AAPL',interval='1m',intervals=('1m','5m','15m'),data_mode='delayed')
 captured=json.loads((OUT/'yahoo-provider.json').read_text())['observations']
 for row in captured:
  received=datetime.fromisoformat(row['received_timestamp'].replace('Z','+00:00'))
  repo.ingest(normalize_message(row['metadata']['original'],received,symbol='AAPL',data_mode='delayed'),received)
 repo.complete_due(datetime.now(timezone.utc))
 original=repo.observations('AAPL',1000)
 assert len(original)==len(captured)
 assert all(a['source_timestamp']==b['source_timestamp'] and a['received_timestamp']==b['received_timestamp'] and a['metadata']==b['metadata'] for a,b in zip(original,captured))
 def rows_hash():
  with db.read_connection() as c:return hashlib.sha256(json.dumps([list(r) for r in c.execute('SELECT * FROM observations ORDER BY id')]).encode()).hexdigest()
 before=rows_hash()
 for row in captured:
  received=datetime.fromisoformat(row['received_timestamp'].replace('Z','+00:00'))
  _,inserted=repo.ingest(normalize_message(row['metadata']['original'],received,symbol='AAPL',data_mode='delayed'),received)
  assert not inserted
 db.initialize();db.initialize();assert before==rows_hash()
 recording=ReplayRepository(db).load('AAPL','1m')
 finals=[]
 for _ in range(2):
  session=ReplaySession(recording,speed=100);output=session.control('play',0);output+=session.tick(10000)
  assert session.state=='completed'
  finals.append([r['id'] for r in output])
 assert finals[0]==finals[1] and before==rows_hash()
 market=SimpleNamespace(snapshot=lambda symbol:{'state':'unavailable'})
 ai=AIDecisions(db,Settings(database_path=db.path,feed_enabled=False,ai_api_key='',ai_model=''),market)
 result=asyncio.run(ai.decide('recorded-audit','AAPL','1m','live'))
 assert result['status']=='rejected' and result['action']=='NO_ACTION'
 snapshot=saved_snapshot(db,'AAPL','1m')
 dump('recorded-pipeline.json',{'input':'Actual Yahoo capture from this audit; replayed as saved data, original source/receipt times preserved','original_observation_count':len(original),'duplicate_insertions':0,'source_metadata_preserved':True,'completed_candles':repo.candles('AAPL','1m',1000),'indicators':snapshot,'decision':result,'provider_model_called':False,'account':PaperAccount(db).summary(),'orders':PaperAccount(db).orders(),'repeated_initialization_and_replay_hash_unchanged':True,'repeat_replay_ids_identical':True,'market_rows_sha256':before,'limitation':'Insufficient completed history for SMA20/50 crossover; actual model-to-trade chain not demonstrated'})
 db2=Database(Path(tmp)/'mocked.sqlite3');db2.initialize()
 bot=cases.bot.__wrapped__(db2);cases.test_buy_sell_full_accounting_trace(bot)
 with db2.read_connection() as c:
  dump('mocked-agreement-trace.json',{'input':'Explicit synthetic candles and provider-shaped observations; mocked model; actual simulated ledger engine','signals':[dict(r) for r in c.execute('SELECT * FROM strategy_signals')],'reviews':[dict(r) for r in c.execute('SELECT * FROM ai_strategy_reviews')],'decisions':[dict(r) for r in c.execute('SELECT * FROM strategy_decisions')],'orders':PaperAccount(db2).orders(),'fills':PaperAccount(db2).fills(),'account':PaperAccount(db2).summary(),'model_calls':bot.model.calls,'expected':{'buy_quantity':16,'buy_price':125,'cash_after_buy':8000,'sell_price':90,'ending_cash':9440,'realized_pl':-560}})
 settings=Settings(database_path=Path(tmp)/'fresh.sqlite3',feed_enabled=False,ai_api_key='',ai_model='',audio_api_key='',vision_model='')
 app=create_app(settings)
 with TestClient(app) as client:
  health=client.get('/api/health');assert health.status_code==200
  statuses={route:client.get(route).json() for route in ['/api/ai/status','/api/voice/config','/api/market/status','/api/paper/account','/api/ai-strategy/status']}
  assert statuses['/api/paper/account']['cash']=='10000.000000'
  with client.websocket_connect('/ws/market') as ws:socket=ws.receive_json()
 dump('fresh-start.json',{'health':health.json(),'websocket_type':socket['type'],'statuses':statuses,'requires_keys_for_startup':False,'database_initialized_automatically':True})
print('Recorded preservation/replay/rejection, mocked full agreement/accounting, and fresh startup checks passed')
