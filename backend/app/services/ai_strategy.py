"""SMA/AI agreement gate around the existing simulated execution engine."""
import asyncio
from contextlib import closing
import json
from app.services.strategy import StrategyService, moment
from app.services.database import utc_timestamp
from app.services.ai_decisions import digest, SnapshotDatabase
from app.services.indicators import saved_snapshot


class AIStrategy(StrategyService):
    strategy = 'sma20-50-ai-agreement-v1'
    config_table = 'ai_strategy_config'
    decision_mode = 'live'
    accepted_feed_states = ('live', 'real_time_unverified')

    def __init__(self, database, settings, ai, market, clock):
        super().__init__(database, settings, clock)
        self.ai, self.market = ai, market
        self.task = None
        self.stopping = False

    @staticmethod
    def account_fingerprint(conn):
        account = dict(conn.execute('SELECT cash_units,realized_pl_units FROM simulated_accounts WHERE id=1').fetchone())
        positions = [dict(r) for r in conn.execute('SELECT symbol,quantity,cost_basis_units FROM paper_positions ORDER BY symbol')]
        ownership = [dict(r) for r in conn.execute('SELECT * FROM strategy_positions ORDER BY scope,symbol')]
        return digest([account,positions,ownership])

    def recover(self):
        # Do not resume an uncertain pre-crash model call or old approved execution.
        now=utc_timestamp(self.clock())
        with self.database.transaction() as conn:
            conn.execute("UPDATE strategy_decisions SET status='canceled',reason='ai_restart_requires_new_signal',updated_timestamp=? WHERE status='waiting' AND scope LIKE ?",(now,self.strategy+':%'))
            conn.execute("UPDATE ai_strategy_reviews SET status='canceled',combined_decision='HOLD',reason='ai_restart_requires_new_signal',resolved_at=? WHERE status='requesting'",(now,))

    def start(self):
        self.recover()
        self.stopping=False
        self.task=asyncio.create_task(self._loop())

    async def stop(self):
        self.stopping=True
        if self.task:
            await self.task  # Request is bounded by the configured AI timeout.
            self.task=None

    async def _loop(self):
        while not self.stopping:
            try:
                await asyncio.to_thread(self.process_next)
            except Exception as exc:
                self.runtime_error='ai_worker_suspended:'+type(exc).__name__
            await asyncio.sleep(.25)

    def process_next(self):
        if self.stopping or self.runtime_error:return
        with self.database.transaction() as conn:
            config=conn.execute('SELECT * FROM ai_strategy_config WHERE id=1').fetchone()
            if not config['enabled']:return
            scope=self.scope_key(config['symbol'],config['interval'])
            signal=conn.execute("""SELECT s.* FROM strategy_signals s JOIN strategy_decisions d ON d.signal_id=s.signal_id
                WHERE d.scope=? AND d.status='waiting' AND NOT EXISTS
                (SELECT 1 FROM ai_strategy_reviews r WHERE r.signal_id=s.signal_id)
                ORDER BY d.id LIMIT 1""",(scope,)).fetchone()
            if signal is None:return
            signal=dict(signal)
            conn.execute("INSERT INTO ai_strategy_reviews(signal_id,status,combined_decision,reason,created_at,account_fingerprint) VALUES(?,'requesting','HOLD','awaiting_ai_validation',?,?)",(signal['signal_id'],utc_timestamp(self.clock()),self.account_fingerprint(conn)))
        result=asyncio.run(self.ai.decide('ai-strategy-'+signal['signal_id'],signal['symbol'],signal['interval'],self.decision_mode))
        now=utc_timestamp(self.clock())
        with self.database.transaction() as conn:
            config=conn.execute('SELECT * FROM ai_strategy_config WHERE id=1').fetchone()
            decision=conn.execute('SELECT * FROM strategy_decisions WHERE signal_id=?',(signal['signal_id'],)).fetchone()
            point=(result.get('context') or {}).get('indicators')
            review=conn.execute('SELECT * FROM ai_strategy_reviews WHERE signal_id=?',(signal['signal_id'],)).fetchone()
            reason=None
            if self.stopping:reason='ai_worker_stopping'
            elif self.account_fingerprint(conn)!=review['account_fingerprint']:reason='account_changed_during_ai_request'
            elif not config['enabled'] or decision['status']!='waiting':reason='disabled_or_superseded_during_ai_request'
            elif result.get('policy','strict')!='strict':reason='advisory_result_not_executable'
            elif result.get('status')!='accepted':reason=result.get('reason') or 'ai_response_not_accepted'
            elif not point or point['id']!=signal['confirming_candle_id'] or not point['confirmed'] or point['signal']!=signal['direction']:reason='confirmed_signal_context_mismatch'
            elif result.get('decision')!=signal['direction']:reason='ai_hold_or_disagrees_with_sma'
            elif self.market.snapshot(signal['symbol'])['state'] not in self.accepted_feed_states:reason='feed_unavailable'
            # The AI context validator rejects account changes during inference. Latch the
            # raw account state at approval so later manual/SMA actions invalidate eligibility.
            maximum=conn.execute('SELECT COALESCE(MAX(id),0) FROM observations').fetchone()[0]
            conn.execute('''UPDATE ai_strategy_reviews SET ai_decision_id=?,status=?,combined_decision=?,reason=?,resolved_at=?,eligible_after_id=?,account_fingerprint=?
                WHERE signal_id=? AND status='requesting' ''',
                (result.get('id'),'rejected' if reason else 'approved','HOLD' if reason else signal['direction'],reason or 'confirmed_sma_ai_agreement',now,maximum,self.account_fingerprint(conn),signal['signal_id']))
            if decision['status']=='waiting':
                conn.execute('UPDATE strategy_decisions SET status=?,reason=?,updated_timestamp=? WHERE id=?',
                             ('skipped' if reason else 'waiting',reason or 'ai_agreement_awaiting_later_quote',now,decision['id']))

    def _execute_waiting(self, conn, scope, record, now):
        if self.stopping:return
        pending=conn.execute("SELECT * FROM strategy_decisions WHERE scope=? AND status='waiting'",(scope,)).fetchall()
        for decision in pending:
            review=conn.execute('SELECT * FROM ai_strategy_reviews WHERE signal_id=?',(decision['signal_id'],)).fetchone()
            if not review or review['status']!='approved':return
            reason=None
            if self.market.snapshot(record['symbol'])['state'] not in self.accepted_feed_states:reason='feed_unavailable_at_execution'
            elif (now-moment(review['resolved_at'])).total_seconds()>self.settings.fresh_seconds:reason='ai_approval_expired'
            elif self.account_fingerprint(conn)!=review['account_fingerprint']:reason='account_changed_after_ai_approval'
            else:
                signal=conn.execute('SELECT * FROM strategy_signals WHERE signal_id=?',(decision['signal_id'],)).fetchone()
                latest=saved_snapshot(SnapshotDatabase(conn),signal['symbol'],signal['interval'])['latest']
                if not latest or latest['id']!=signal['confirming_candle_id'] or latest['signal']!=signal['direction'] or not latest['confirmed']:
                    reason='signal_revised_or_superseded'
            if reason:
                conn.execute("UPDATE strategy_decisions SET status='skipped',reason=?,updated_timestamp=? WHERE id=?",(reason,utc_timestamp(now),decision['id']))
                return
            if record['id']<=review['eligible_after_id'] or moment(record['received_timestamp'])<=moment(review['resolved_at']) or moment(record['source_timestamp'])<=moment(review['resolved_at']):return
        if pending:
            super()._execute_waiting(conn,scope,record,now)

    def status(self):
        data=super().status()
        with closing(self.database.read_connection()) as conn:
            scope=self.scope_key(data['configuration']['symbol'],data['configuration']['interval'])
            row=conn.execute('''SELECT r.*,a.result_json FROM ai_strategy_reviews r JOIN strategy_signals s ON s.signal_id=r.signal_id
                LEFT JOIN ai_decisions a ON a.id=r.ai_decision_id WHERE s.scope=? ORDER BY r.rowid DESC LIMIT 1''',(scope,)).fetchone()
        review=dict(row) if row else None
        if review:
            result=json.loads(review.pop('result_json') or '{}')
            review['recommendation']=result.get('decision')
            review['validation_status']=result.get('status')
            review['explanation']=result.get('explanation')
            review['provider']=result.get('provider');review['model']=result.get('model')
        data.update(latest_ai_review=review,provider_status=self.ai.status(),policy='Confirmed SMA and validated AI must agree; otherwise HOLD. No SMA-only fallback.',
                    execution_rule='First fresh observed quote strictly after AI approval; approval expires after freshness threshold.')
        return data
