import runpy,tempfile
from pathlib import Path
from app.main import create_app
from app.config import Settings
from app.services.database import Database
fixture=runpy.run_path('/private/tmp/marketpulse-ai-20261129/backend/tests/test_ai_decisions.py')
db=Database(Path(tempfile.mkdtemp(prefix='marketpulse-ai-browser-'))/'test.sqlite3');db.initialize()
service=fixture['service'].__wrapped__(db)
app=create_app(Settings(database_path=db.path,feed_enabled=False,ai_api_key='',ai_model='',cors_origins=('http://127.0.0.1:5174',)))
app.state.ai=service
