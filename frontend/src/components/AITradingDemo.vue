<script setup>
import {computed,onUnmounted,ref} from 'vue'
import MarketChart from './MarketChart.vue'

const open=ref(false),loading=ref(false),error=ref(''),demo=ref(null),index=ref(0),playing=ref(false)
const frame=computed(()=>demo.value?.frames[index.value]||null)
const complete=computed(()=>!!demo.value&&index.value===demo.value.frames.length-1)
const progress=computed(()=>demo.value?Math.round((index.value+1)/demo.value.frames.length*100):0)
const readable=value=>value?String(value).replaceAll('_',' '):'Not requested'
const dollars=value=>value===null||value===undefined?'Unavailable':Number(value).toLocaleString('en-US',{style:'currency',currency:'USD'})
let timer,controller,timeout,version=0,disposed=false
function pause(){playing.value=false;clearTimeout(timer)}
function schedule(){
 clearTimeout(timer)
 if(!playing.value||!demo.value)return
 timer=setTimeout(()=>{
  if(disposed||!open.value||!playing.value)return
  if(index.value<demo.value.frames.length-1)index.value++
  if(complete.value)pause();else schedule()
 },2000)
}
function resume(){if(demo.value&&!complete.value){playing.value=true;schedule()}}
function restart(){if(demo.value){index.value=0;playing.value=true;schedule()}}
function close(){
 version++;pause();clearTimeout(timeout);controller?.abort();controller=null
 open.value=false;loading.value=false;error.value='';demo.value=null;index.value=0
}
async function run(){
 close();open.value=true;loading.value=true
 const requestVersion=++version,own=new AbortController();controller=own
 let timedOut=false
 timeout=setTimeout(()=>{timedOut=true;own.abort()},20000)
 try{
  const response=await fetch('/api/ai-strategy/demo',{method:'POST',signal:own.signal})
  if(!response.ok)throw Error('Demo unavailable. Check the backend connection and try again.')
  const data=await response.json()
  if(disposed||requestVersion!==version||!open.value)return
  if(data.mode!=='DEMO'||data.market_data!=='synthetic'||data.model_behavior!=='scripted'||!Array.isArray(data.frames)||!data.frames.length||data.frames.some(step=>!step.account||!Array.isArray(step.candles)||!step.indicators||!Array.isArray(step.orders)||!Array.isArray(step.fills)))throw Error('Demo response was invalid. No account changes were made.')
  demo.value=data;index.value=0;playing.value=data.frames.length>1;schedule()
 }catch(e){
  if(!disposed&&requestVersion===version&&open.value)error.value=timedOut?'Demo request timed out. Try again.':e.message
 }finally{
  if(requestVersion===version){clearTimeout(timeout);loading.value=false;controller=null}
 }
}
onUnmounted(()=>{disposed=true;close()})
</script>

<template>
 <div class="bot-demo-launcher">
  <button v-if="!open" class="demo-launch" aria-label="Run bot demo" @click="run">Run bot demo</button>
  <span v-if="!open" class="muted">See an accelerated example without waiting for a market crossover.</span>
  <section v-else class="bot-demo" aria-label="Isolated AI trading demonstration">
   <header class="demo-header">
    <div><p class="eyebrow">DEMO · SYNTHETIC PRICES · SCRIPTED AI REPLIES</p><h3>AI agreement in action</h3></div>
    <button aria-label="Close bot demo" @click="close">Close demo</button>
   </header>
   <p class="demo-disclosure">Separate $10,000 demo account. No live model request or main-account trades. The live bot keeps its existing settings.</p>
   <p v-if="loading" role="status">Preparing the isolated trading example…</p>
   <div v-if="error" role="alert"><p>{{error}}</p><button @click="run">Retry demo</button></div>
   <template v-if="frame">
    <div class="demo-controls">
     <button v-if="!complete" aria-label="Pause or resume bot demo" @click="playing?pause():resume()">{{playing?'Pause demo':'Resume demo'}}</button>
     <button aria-label="Restart bot demo" @click="restart">Restart demo</button>
     <span role="status">{{complete?'Demo complete':playing?'Playing':'Paused'}} · Step {{index+1}} of {{demo.frames.length}}</span>
    </div>
    <progress :value="index+1" :max="demo.frames.length" :aria-valuetext="`${progress}% complete`" aria-label="Bot demo progress"></progress>
    <div class="demo-step" aria-live="polite">
     <h3>{{frame.title}}</h3><p>{{frame.explanation}}</p>
     <div class="demo-flow">
      <div><span>Confirmed SMA signal</span><strong :class="frame.sma_signal?.toLowerCase()">{{frame.sma_signal}}</strong></div>
      <div><span>Scripted AI reply</span><strong :class="frame.ai_recommendation?.toLowerCase()">{{frame.ai_recommendation||'Not requested'}}</strong><small>Validation: {{readable(frame.validation_status)}}</small></div>
      <div><span>Combined decision</span><strong :class="frame.combined_decision?.toLowerCase()">{{frame.combined_decision}}</strong><small>{{readable(frame.action)}}</small></div>
     </div>
     <p v-if="frame.quantity">{{frame.quantity}} demo shares · execution price {{dollars(frame.execution_price)}}</p>
    </div>
    <div class="demo-account" aria-label="Demo account balances">
     <div><span>Demo cash</span><b>{{dollars(frame.account.cash)}}</b></div>
     <div><span>Demo equity</span><b>{{dollars(frame.account.equity)}}</b></div>
     <div><span>Realized P/L</span><b>{{dollars(frame.account.realized_pl)}}</b></div>
     <div><span>Unrealized P/L</span><b>{{dollars(frame.account.unrealized_pl)}}</b></div>
    </div>
    <p class="demo-positions">Demo positions: {{frame.account.positions?.length?frame.account.positions.map(p=>`${p.quantity} ${p.symbol}`).join(', '):'None'}} · Orders {{frame.orders.length}} · Fills {{frame.fills.length}}</p>
    <div class="demo-chart">
     <p class="demo-chart-label">SYNTHETIC {{demo.symbol}} · {{demo.interval}} · SMA 20 / SMA 50 · accelerated example</p>
     <MarketChart :candles="frame.candles" :symbol="demo.symbol" :interval="demo.interval" context="isolated-ai-demo" :indicators="frame.indicators" :strategy-fills="frame.fills" :visible-candles="30" />
     <p class="demo-volume-note">Volume is omitted from this synthetic example.</p>
    </div>
    <details class="demo-history"><summary>Demo order and fill history</summary>
     <p v-if="!frame.fills.length">No simulated fills yet.</p>
     <ol v-else><li v-for="fill in frame.fills" :key="fill.id">Fill #{{fill.id}} · {{fill.side}} {{fill.quantity}} {{fill.symbol}} · {{dollars(fill.execution_price??fill.price)}} · order #{{fill.order_id}}</li></ol>
    </details>
   </template>
  </section>
 </div>
</template>

<style scoped>
.bot-demo-launcher{margin-top:14px;border-top:1px solid #2b394b;padding-top:14px}.demo-launch{border-color:#8a6ba6;background:#30233e;color:#e5c9ff}.bot-demo-launcher>.muted{display:inline-block}.bot-demo{border:1px solid #705587;border-radius:7px;background:#151923;padding:15px}.demo-header{display:flex;align-items:center;justify-content:space-between;gap:12px}.demo-header .eyebrow{color:#d4b4ef;font-size:9px;line-height:1.7}.demo-header h3{margin:0;color:#f1e6ff}.demo-header button{flex-shrink:0}.demo-disclosure{font-size:11px;line-height:1.7;color:#b8a3ca}.demo-controls{display:flex;align-items:center;gap:9px;flex-wrap:wrap}.demo-controls span{color:#a7b6c9;font-size:11px}.bot-demo progress{width:100%;height:5px;accent-color:#c29ae4;display:block;margin:8px 0 14px}.demo-step>p{line-height:1.7;font-size:12px;color:#b7c8da}.demo-flow{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}.demo-flow>div{padding:12px;border:1px solid #3b3b50;border-radius:5px;background:#1b2231}.demo-flow span,.demo-account span{display:block;color:#98a9bf;font-size:10px;line-height:1.6}.demo-flow strong{display:block;margin:5px 0;font-size:18px}.demo-flow small{color:#a5b4c6;font-size:10px}.buy{color:#54d6b1}.sell{color:#ed8093}.hold{color:#e9b764}.demo-account{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-top:16px}.demo-account b{font-size:15px;font-variant-numeric:tabular-nums;display:block;margin-top:5px}.demo-positions{font-size:11px;color:#a6b8cb;line-height:1.7}.demo-chart{border:1px solid #303d50;border-radius:5px;overflow:hidden;margin-top:12px}.demo-chart-label{font-size:9px;letter-spacing:.5px;color:#d4b4ef;padding:10px 12px;margin:0!important;background:#1d2030}.demo-chart :deep(.chart-host){height:280px}.demo-chart :deep(.volume-pane-label),.demo-chart :deep(.volume-explanation){display:none}.demo-volume-note{padding:8px 12px;margin:0!important;color:#8ca1b9;font-size:10px}.demo-chart :deep(.signal-details){font-size:10px}.demo-history{font-size:11px;margin-top:12px;color:#aabbd0}.demo-history summary{cursor:pointer;padding:8px 0}.demo-history li{padding:5px 0;line-height:1.6}@media(max-width:650px){.bot-demo{padding:11px}.demo-header{align-items:flex-start}.demo-flow{grid-template-columns:1fr}.demo-account{grid-template-columns:repeat(2,minmax(0,1fr))}.demo-flow>div{padding:9px}.demo-flow strong{font-size:15px}.demo-chart :deep(.chart-host){height:250px}}
</style>
