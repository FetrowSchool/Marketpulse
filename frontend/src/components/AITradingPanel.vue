<script setup>
import {ref,onMounted,onUnmounted,watch} from 'vue'
import CollapsiblePanel from './CollapsiblePanel.vue'
import AITradingDemo from './AITradingDemo.vue'
const props=defineProps({symbol:{type:String,required:true},interval:{type:String,required:true},replay:Boolean})
const status=ref(null),error=ref(''),busy=ref(false)
let timer,controller,version=0,disposed=false
const readable=value=>value?String(value).replaceAll('_',' '):'None'
async function refresh(){
 const current=++version;controller?.abort();controller=new AbortController()
 const own=controller,timeout=setTimeout(()=>own.abort(),10000)
 try{
  const response=await fetch('/api/ai-strategy/status',{signal:own.signal});if(!response.ok)throw Error('AI trading status unavailable')
  const data=await response.json();if(current!==version||disposed)return
  if(data.mode!=='SIMULATED'||typeof data.enabled!=='boolean')throw Error('Invalid AI trading status')
  status.value=data;error.value=''
 }catch(e){if(current===version&&!disposed)error.value=e.message}
 finally{clearTimeout(timeout)}
}
async function toggle(){
 if(busy.value||props.replay||!status.value)return
 busy.value=true;error.value=''
 const own=new AbortController(),timeout=setTimeout(()=>own.abort(),10000)
 try{
  const body=status.value.enabled?{enabled:false}:{enabled:true,symbol:props.symbol,interval:props.interval}
  const response=await fetch('/api/ai-strategy/config',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal:own.signal})
  if(!response.ok)throw Error('AI trading configuration failed; refresh status before retrying')
  await refresh()
 }catch(e){if(!disposed)error.value=e.message}
 finally{clearTimeout(timeout);if(!disposed)busy.value=false}
}
watch(()=>[props.symbol,props.interval],refresh)
onMounted(()=>{refresh();timer=setInterval(refresh,3000)})
onUnmounted(()=>{disposed=true;version++;controller?.abort();clearInterval(timer)})
</script>
<template>
 <CollapsiblePanel class="panel" storage-key="ai-trading" title="AI Trading Bot · SIMULATED" :subtitle="status?.enabled?'AI automation ON · hiding does not disable trading':'AI automation OFF'">
  <div class="ai-bot-body">
   <p class="eyebrow">SMA + AI AGREEMENT · SIMULATED ONLY</p>
   <h2>AI Trading Bot</h2>
   <p>Trades require a new completed-candle crossover and a matching validated AI recommendation. No agreement means HOLD. There is no SMA-only fallback.</p>
   <button aria-label="Toggle automatic AI trading" :disabled="busy||replay||!status" @click="toggle">{{busy?'Updating…':status?.enabled?'Disable AI trading':'Enable AI trading'}}</button>
   <button @click="refresh">Refresh AI trading status</button>
   <p v-if="error" role="alert">{{error}}</p>
   <p v-if="status?.error" role="alert">AI automation suspended: {{status.error}}</p>
   <p v-if="replay">Replay cannot trigger trades. Controls are disabled here; an independently enabled bot may still process real provider arrivals.</p>
   <template v-if="status">
    <p><b>Automatic AI trading:</b> {{status.enabled?'ON':'OFF'}} · {{status.state}} · {{status.configuration.symbol}} / {{status.configuration.interval}}</p>
    <p v-if="status.enabled&&!status.last_signal&&['awaiting_next_confirmed_crossover','no_crossover','historical_revision_not_reexecuted'].includes(status.reason)" class="muted">Watching for the next completed-candle crossover. Older/revised candles do not trigger a new trade.</p>
    <p><b>Model:</b> {{status.provider_status?.provider}} / {{status.provider_status?.model || 'Not configured'}}</p>
    <p><b>Latest confirmed SMA signal:</b> {{status.last_signal?.direction || 'None'}} · {{status.last_signal?.candle_open_timestamp || 'Awaiting new completed crossover'}}</p>
    <p><b>AI recommendation:</b> {{status.latest_ai_review?.recommendation || 'None'}} · validation {{status.latest_ai_review?.validation_status || 'Not requested'}}</p>
    <p><b>Model explanation:</b> {{status.latest_ai_review?.explanation || 'Unavailable'}}</p>
    <p><b>Combined decision:</b> {{status.latest_ai_review?.combined_decision || 'HOLD'}} · {{readable(status.latest_ai_review?.reason)}}</p>
    <p><b>Execution eligibility:</b> {{readable(status.last_decision?.status)}} · {{readable(status.last_decision?.reason)}}</p>
    <p><b>Latest action:</b> {{readable(status.last_action?.status)}} · {{readable(status.last_action?.reason)}}</p>
    <p v-if="status.last_action">Quantity {{status.last_action.quantity}} · simulated execution price {{status.last_action.execution_price ?? 'Unavailable'}} · order #{{status.last_action.order_id ?? '—'}} · fill #{{status.last_action.fill_id ?? '—'}}</p>
    <p><b>Current simulated account:</b> cash {{status.account.cash}} · equity {{status.account.equity ?? 'Unavailable'}} · realized P/L {{status.account.realized_pl}}</p>
    <p v-if="status.last_action?.account_state"><b>Account after action:</b> cash {{status.last_action.account_state.cash}} · {{status.last_action.account_state.quantity}} shares of {{status.last_action.account_state.symbol}}</p>
   </template>
   <p class="muted">Default OFF. Whole shares, long-only, 20% cash allocation, zero fees/slippage. Fills require a fresh observed price after AI approval. Model requests send market and simulated-account context to the configured provider. SMA-only strategy remains separate.</p>
   <AITradingDemo />
  </div>
 </CollapsiblePanel>
</template>
<style scoped>
.ai-bot-body{padding:18px}.ai-bot-body button{margin:8px 10px 8px 0}.ai-bot-body p{overflow-wrap:anywhere}
</style>
