"""Showcase fixtures must exercise real engines without changing live-account state."""
from contextlib import closing
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services.ai_decisions import AIDecisions, OpenRouter
from app.services.ai_demo import build_demo
from app.services.ai_strategy import AIStrategy
from app.services.paper_account import PaperAccount
from app.services.strategy import StrategyService


@pytest.fixture(scope='module')
def demo():
    return build_demo()


def test_demo_full_pipeline_uses_expected_crossovers_and_later_quotes(demo):
    frames = demo['frames']
    assert len(frames) == 12
    assert frames[0]['account']['cash'] == '10000.000000'
    assert frames[0]['indicators']['latest']['sma20'] == 100
    assert frames[0]['indicators']['latest']['sma50'] == 100
    assert frames[1]['candles'][-1]['candle_complete'] is False
    assert frames[1]['orders'] == []
    assert frames[2]['sma_signal'] == 'BUY'
    assert frames[2]['indicators']['latest']['sma20'] == 101
    assert frames[2]['indicators']['latest']['sma50'] == 100.4
    assert frames[3]['ai_recommendation'] == 'HOLD'
    assert frames[3]['combined_decision'] == 'HOLD' and frames[3]['orders'] == []
    assert frames[4]['sma_signal'] == 'HOLD'
    assert frames[4]['indicators']['latest']['sma20'] == frames[4]['indicators']['latest']['sma50'] == 100
    assert frames[5]['sma_signal'] == 'SELL' and frames[5]['ai_recommendation'] == 'BUY'
    assert frames[5]['combined_decision'] == 'HOLD' and frames[5]['orders'] == []
    assert frames[7]['combined_decision'] == 'BUY' and frames[7]['orders'] == []
    buy = frames[8]
    assert buy['quantity'] == 16 and buy['execution_price'] == '125.000000'
    assert buy['account']['cash'] == '8000.000000'
    assert buy['account']['positions'][0]['quantity'] == 16
    assert buy['account']['positions'][0]['cost_basis'] == '2000.000000'
    fill = buy['fills'][0]
    assert fill['source_timestamp'] > frames[7]['timestamp']
    assert fill['interval'] == '1m' and fill['signal_direction'] == 'BUY'
    assert fill['execution_observation_id'] == buy['execution_observation_id']
    assert buy['candles'][-1]['candle_complete'] is False
    assert buy['candles'][-1]['candle_open_timestamp'] <= fill['source_timestamp']
    assert frames[10]['combined_decision'] == 'SELL' and len(frames[10]['fills']) == 1
    final = frames[-1]
    assert final['quantity'] == 16 and final['execution_price'] == '90.000000'
    assert final['account']['cash'] == final['account']['equity'] == '9440.000000'
    assert final['account']['realized_pl'] == '-560.000000'
    assert final['account']['unrealized_pl'] == '0.000000'
    assert final['account']['positions'] == []
    assert len(final['orders']) == len(final['fills']) == 2


def test_demo_labels_every_frame_and_preserves_simulated_provenance(demo):
    assert demo['mode'] == 'DEMO'
    assert demo['provider_contacted'] is False
    assert demo['scripted_model_calls'] == 4
    assert demo['model_behavior'] == 'scripted'
    assert 'No real model request' in demo['notice']
    for frame in demo['frames']:
        assert frame['mode'] == 'DEMO' and frame['market_data'] == 'synthetic'
        assert frame['source_label'].startswith('Synthetic fixture')
        assert all(row['data_mode'] == 'simulated' and row['volume'] is None for row in frame['candles'])
        assert all(row['data_mode'] == 'simulated' for row in frame['indicators']['points'])
    assert all(row['status'] == 'accepted' for row in demo['validation_results'])


def test_demo_repeated_requests_are_deterministic_and_cleanup(monkeypatch, demo):
    import app.services.ai_demo as module
    original = module.TemporaryDirectory
    paths = []
    def directory(*args, **kwargs):
        result = original(*args, **kwargs)
        paths.append(Path(result.name))
        return result
    monkeypatch.setattr(module, 'TemporaryDirectory', directory)
    assert build_demo() == demo
    assert paths and all(not path.exists() for path in paths)


def test_demo_api_preserves_main_database_and_never_calls_provider(db, monkeypatch):
    async def forbidden(*args, **kwargs):
        raise AssertionError('A demo must not contact OpenRouter')
    monkeypatch.setattr(OpenRouter, 'request', forbidden)
    monkeypatch.setattr(OpenRouter, 'complete', forbidden)
    app = create_app(Settings(database_path=db.path, feed_enabled=False, ai_api_key='', audio_api_key=''))
    def snapshot():
        with closing(db.read_connection()) as conn:
            names = [row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
            return {name: [tuple(row) for row in conn.execute('SELECT * FROM "'+name+'" ORDER BY rowid')]
                    for name in names}
    with TestClient(app) as client:
        PaperAccount(db).submit(client_order_id='existing-test-position', symbol='MSFT', side='BUY',
                                quantity=3, execution_price='100')
        before = snapshot()
        response = client.post('/api/ai-strategy/demo')
        assert response.status_code == 200
        assert response.json()['frames'][-1]['account']['cash'] == '9440.000000'
        assert snapshot() == before
        assert client.post('/api/ai-strategy/demo', json={'enabled': True}).status_code == 422
        assert client.post('/api/ai-strategy/demo', json={'symbol': 'MSFT'}).status_code == 422
        assert snapshot() == before
    assert StrategyService.accepted_data_modes == ('live', 'delayed')
    assert AIStrategy.accepted_data_modes == ('live', 'delayed')
    assert AIStrategy.decision_mode == 'live'
    assert AIStrategy.accepted_feed_states == ('live', 'real_time_unverified')
    assert AIDecisions.accepted_context_modes == ('live',)
    assert AIDecisions.accepted_data_modes == ('live', 'delayed')
    assert AIDecisions.accepted_feed_states == ('live', 'real_time_unverified')


def test_live_decisions_still_reject_simulated_and_demo_context(db):
    from types import SimpleNamespace
    settings = Settings(database_path=db.path, feed_enabled=False, ai_api_key='', audio_api_key='')
    service = AIDecisions(db, settings, SimpleNamespace())
    assert service.eligibility({'mode': 'demo'}) == 'replay_not_supported'
    assert service.eligibility({'mode': 'live', 'market': {'data_mode': 'simulated'}}) == 'recorded_or_simulated_market_data'


def test_invalid_scripted_response_is_not_presented_as_a_success(monkeypatch):
    import app.services.ai_demo as module
    async def invalid(*args, **kwargs):
        return json.dumps({'decision': 'BUY', 'explanation': 'Missing required context references'})
    monkeypatch.setattr(module._ScriptedModel, 'request', invalid)
    with pytest.raises(RuntimeError, match='validation/agreement'):
        build_demo()
