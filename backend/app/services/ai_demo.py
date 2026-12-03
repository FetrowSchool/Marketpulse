"""Deterministic showcase in a disposable DB; no provider calls or main-account writes.

The real normalizer, candle repository, SMA calculation, AI validation/agreement and
integer paper ledger process every event. Only the input feed, model transport and
clock are scripted. The private subclasses accept simulated provenance explicitly;
production services retain their live-only defaults.
"""
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from app.config import Settings
from app.services.ai_decisions import AIDecisions
from app.services.ai_strategy import AIStrategy
from app.services.database import Database, utc_timestamp
from app.services.indicators import saved_snapshot
from app.services.market_repository import MarketRepository
from app.services.normalization import normalize_message
from app.services.paper_account import PaperAccount


BASE = datetime(2026, 1, 6, 15, tzinfo=timezone.utc)
NOTICE = ('DEMO: synthetic price fixtures and scripted AI replies. No real model request. '
          'A separate temporary $10,000 account uses the normal validation and trading engines; '
          'your live simulated account and automation are unchanged.')


class _DemoFeed:
    def snapshot(self, symbol):
        return {'state': 'demo', 'market_session': 'synthetic_fixture',
                'market_session_verified': False}


class _ScriptedModel:
    action = 'HOLD'
    calls = 0

    async def request(self, settings, context):
        self.calls += 1
        point = context['indicators']
        return json.dumps({'decision': self.action, 'symbol': context['symbol'],
            'market_timestamp': context['market']['source_timestamp'],
            'sma20': point['sma20'], 'sma50': point['sma50'],
            'explanation': f'Scripted DEMO reply: {self.action}. Synthetic inputs; not real model inference.'})


class _DemoDecisions(AIDecisions):
    accepted_context_modes = ('demo',)
    accepted_data_modes = ('simulated',)
    accepted_feed_states = ('demo',)


class _DemoStrategy(AIStrategy):
    accepted_data_modes = ('simulated',)
    accepted_feed_states = ('demo',)
    decision_mode = 'demo'


def build_demo():
    """Build one bounded, replayable presentation. A new disposable DB per request."""
    with TemporaryDirectory(prefix='marketpulse-ai-demo-') as directory:
        database = Database(Path(directory) / 'demo.sqlite3')
        database.initialize()
        clock = [BASE]
        # Explicit empty/safe provider values prevent loading user credentials here.
        settings = Settings(database_path=database.path, feed_enabled=False,
            ai_provider='openrouter', ai_model='scripted-demo/no-provider', ai_api_key='demo-only',
            audio_api_key='', vision_model='')
        # This identifier appears in demo audit rows. No real provider is represented.
        settings = SimpleNamespace(**{**vars(settings), 'ai_provider': 'scripted_demo'})
        feed = _DemoFeed()
        model = _ScriptedModel()
        ai = _DemoDecisions(database, settings, feed, provider=model, clock=lambda: clock[0])
        engine = _DemoStrategy(database, settings, ai, feed, clock=lambda: clock[0])
        account = PaperAccount(database, clock=lambda: clock[0])
        repository = MarketRepository(database, symbol='AAPL', interval='1m',
                                      data_mode='simulated', on_commit=engine.on_records)
        frames = []

        def quote(price, source):
            clock[0] = source + timedelta(milliseconds=100)
            observation = normalize_message({'id': 'AAPL', 'price': price,
                'time': str(int(source.timestamp() * 1000)), 'fixture': True,
                'fixture_source': 'marketpulse_demo', 'notice': 'Synthetic DEMO price, not Yahoo data'},
                clock[0], symbol='AAPL', data_mode='simulated')
            return repository.ingest(observation, clock[0])[0]

        def complete(index):
            clock[0] = BASE + timedelta(minutes=index + 1, milliseconds=500)
            repository.complete_due(clock[0])
            if engine.runtime_error:
                raise RuntimeError('Demo processing failed')

        def frame(title, explanation, *, recommendation=None, validation='not_requested',
                  combined='HOLD', action='waiting'):
            status = engine.status()
            indicators = saved_snapshot(database, 'AAPL', '1m')
            point = indicators['latest']
            latest = status['last_decision'] or {}
            review = status['latest_ai_review'] or {}
            if recommendation is not None:
                if (review.get('validation_status') != validation or
                        review.get('recommendation') != recommendation or
                        review.get('combined_decision') != combined):
                    raise RuntimeError('Demo response did not pass the expected validation/agreement checks')
            expected_status = {'filled': 'executed', 'approved': 'waiting',
                               'skipped': 'skipped', 'hold': 'hold'}.get(action)
            if expected_status and latest.get('status') != expected_status:
                raise RuntimeError('Demo action did not match the actual strategy ledger')
            fills = account.fills()
            enriched = {row['id']: row for row in engine.fills('AAPL', '1m')}
            for fill in fills:
                related = enriched[fill['id']]
                for field in ('interval', 'source_timestamp', 'received_timestamp',
                              'signal_candle_open_timestamp', 'signal_direction', 'signal_id'):
                    fill[field] = related[field]
            frames.append({'step': len(frames) + 1, 'title': title, 'explanation': explanation,
                'mode': 'DEMO', 'market_data': 'synthetic', 'model_behavior': 'scripted',
                'source_label': 'Synthetic fixture (Yahoo-shaped messages)',
                'timestamp': utc_timestamp(clock[0]),
                'sma_signal': point['signal'] if point else 'HOLD',
                'ai_recommendation': review.get('recommendation') if recommendation else None,
                'validation_status': review.get('validation_status') if recommendation else 'not_requested',
                'combined_decision': review.get('combined_decision') if recommendation else 'HOLD',
                'action': action,
                'quantity': latest.get('quantity', 0),
                'execution_price': latest.get('execution_price'),
                'reason': latest.get('reason'), 'signal_id': latest.get('signal_id'),
                'order_id': latest.get('order_id'), 'fill_id': latest.get('fill_id'),
                'execution_observation_id': latest.get('execution_observation_id'),
                'account': account.summary(),
                'candles': repository.candles('AAPL', '1m', 100), 'indicators': indicators,
                'orders': account.orders(), 'fills': fills})

        for index in range(50):
            quote(100, BASE + timedelta(minutes=index, seconds=59))
            complete(index)
        engine.configure(True, 'AAPL', '1m')
        frame('Ready: separate demo account',
              'Fifty completed synthetic candles at $100 establish SMA20 = SMA50 = $100. Demo cash starts at $10,000.')

        quote(120, BASE + timedelta(minutes=50, seconds=59))
        frame('An unfinished candle cannot trigger a trade',
              'The synthetic price rises to $120, but this candle is still incomplete. Confirmed SMAs use completed candles only.')
        complete(50)
        frame('Confirmed BUY crossover',
              'Closing at $120 gives SMA20 = $101 and SMA50 = $100.40. The completed candle queues an AI decision; no fill yet.')
        model.action = 'HOLD'
        engine.process_next()
        frame('AI says HOLD: skip the BUY',
              'The scripted HOLD reply passes response validation, but disagrees with the bullish SMA crossover. No order is created.',
              recommendation='HOLD', validation='accepted', action='skipped')

        quote(80, BASE + timedelta(minutes=51, seconds=59)); complete(51)
        frame('Equal averages: HOLD',
              'The next $80 close makes both averages $100. Equality is HOLD; the model is not called and no trade occurs.', action='hold')

        quote(80, BASE + timedelta(minutes=52, seconds=59)); complete(52)
        model.action = 'BUY'
        engine.process_next()
        frame('Conflicting directions: no trade',
              'SMA20 = $99 falls below SMA50 = $99.60, confirming SELL. The scripted AI says BUY; agreement fails and the account is unchanged.',
              recommendation='BUY', validation='accepted', action='skipped')

        quote(160, BASE + timedelta(minutes=53, seconds=59)); complete(53)
        frame('New BUY crossover',
              'A $160 close produces a new bullish crossover: SMA20 = $102 and SMA50 = $100.80. Only this newly confirmed signal is considered.')
        model.action = 'BUY'
        engine.process_next()
        frame('SMA BUY + validated AI BUY',
              'The scripted BUY reply passes the same timestamp, indicator and account-context checks. Agreement approves execution, but still requires a later quote.',
              recommendation='BUY', validation='accepted', combined='BUY', action='approved')
        quote(125, BASE + timedelta(minutes=54, seconds=2))
        frame('Simulated BUY filled: 16 shares',
              'The first eligible later synthetic quote is $125. Twenty percent of $10,000 is $2,000: buy 16 whole shares, leaving $8,000 cash.',
              recommendation='BUY', validation='accepted', combined='BUY', action='filled')

        quote(40, BASE + timedelta(minutes=54, seconds=59)); complete(54)
        frame('Confirmed SELL crossover',
              'The completed $40 candle moves SMA20 to $99 below SMA50 at $99.60. The open position remains until agreement and a later quote.')
        model.action = 'SELL'
        engine.process_next()
        frame('SMA SELL + validated AI SELL',
              'The scripted SELL reply agrees with the confirmed bearish crossover. The same strategy-owned position will close only on an eligible later quote.',
              recommendation='SELL', validation='accepted', combined='SELL', action='approved')
        quote(90, BASE + timedelta(minutes=55, seconds=2))
        frame('Simulated SELL filled: account reconciled',
              'Sell all 16 shares at the later $90 quote: proceeds $1,440, realized loss $560, ending cash/equity $9,440 and no open position. This fixture demonstrates accounting, not profitability.',
              recommendation='SELL', validation='accepted', combined='SELL', action='filled')

        with closing(database.read_connection()) as conn:
            attempts = [dict(row) for row in conn.execute(
                'SELECT id,status,result_json FROM ai_decisions ORDER BY id')]
        return {'mode': 'DEMO', 'market_data': 'synthetic', 'model_behavior': 'scripted',
                'source_label': 'Synthetic fixture (Yahoo-shaped messages)',
                'provider_contacted': False, 'notice': NOTICE, 'symbol': 'AAPL', 'interval': '1m',
                'starting_cash': '10000.000000', 'frames': frames,
                'scripted_model_calls': model.calls,
                'validation_results': [{'id': row['id'], 'status': row['status'],
                                        'decision': json.loads(row['result_json'])['decision']}
                                       for row in attempts]}
