from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import Settings
from app.services.ai_decisions import AIDecisions
from app.services.chat import Chat
from app.services.vision import Vision
from app.services.voice import Voice
from app.routes.voice import router as voice_router, VoiceBodyLimit
from app.routes.vision import router as vision_router
from app.routes.chat import router as chat_router
from app.routes.ai import router as ai_router
from app.routes.health import router
from app.routes.market import router as market_router
from app.services.market_data import MarketDataService
from app.services.database import Database
from app.services.market_socket import MarketSocketHub
from app.routes.market_socket import router as socket_router
from app.routes.replay import router as replay_router
from app.routes.indicators import router as indicator_router
from app.routes.paper import router as paper_router
from app.routes.strategy import router as strategy_router
from app.services.strategy import StrategyService
from app.services.ai_strategy import AIStrategy
from app.routes.ai_strategy import router as ai_strategy_router
from app.routes.backtests import router as backtest_router


def create_app(settings: Settings | None = None):
    settings = settings or Settings()
    database = Database(settings.database_path)

    @asynccontextmanager
    async def lifespan(app):
        database.initialize()
        await app.state.voice.start()
        app.state.market_hub.start()
        app.state.ai_strategy.start()
        app.state.market.start()
        try:
            yield
        finally:
            await app.state.voice.stop()
            await app.state.ai_strategy.stop()
            await app.state.market.stop()
            await app.state.market_hub.stop()

    app = FastAPI(title="MarketPulse", version=settings.version, lifespan=lifespan)
    app.state.settings = settings
    app.state.database = database
    app.state.market = MarketDataService(database, settings)
    app.state.ai = AIDecisions(database, settings, app.state.market)
    app.state.vision = Vision(settings)
    app.state.chat = Chat(database, settings, app.state.market)
    app.state.voice = Voice(database,settings,app.state.chat)
    app.state.market_hub = MarketSocketHub(app.state.market)
    app.state.strategy = StrategyService(database, settings, clock=lambda: app.state.market.clock())
    app.state.ai_strategy = AIStrategy(database, settings, app.state.ai, app.state.market, clock=lambda: app.state.market.clock())
    app.state.ai.strategy_runtime = lambda: app.state.strategy.runtime_error
    def committed(records):
        app.state.market_hub.publish_records(records)
        app.state.strategy.on_records(records)
        app.state.ai_strategy.on_records(records)
    for repository in app.state.market.repositories.values():
        repository.on_commit = committed
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins),
                       allow_methods=["GET", "POST"], allow_headers=["Accept", "Content-Type"])
    app.add_middleware(VoiceBodyLimit, origins=settings.cors_origins)
    app.include_router(router)
    app.include_router(market_router)
    app.include_router(socket_router)
    app.include_router(replay_router)
    app.include_router(indicator_router)
    app.include_router(paper_router)
    app.include_router(strategy_router)
    app.include_router(backtest_router)
    app.include_router(ai_router)
    app.include_router(chat_router)
    app.include_router(vision_router)
    app.include_router(voice_router)
    app.include_router(ai_strategy_router)
    return app


app = create_app()
