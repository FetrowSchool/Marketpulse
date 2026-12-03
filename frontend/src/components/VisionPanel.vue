<script setup>
import {computed,onMounted,onUnmounted,ref,watch} from 'vue'
import CollapsiblePanel from './CollapsiblePanel.vue'

const props=defineProps({capture:{type:Function,required:true},selection:{type:String,required:true}})
const visionStatus=ref(null),decisionStatus=ref(null),snapshot=ref(null),interpretation=ref(null)
const recommendation=ref(null),phase=ref('idle'),error=ref(''),decisionError=ref(''),decisionNotice=ref(''),requestId=ref(null)
const busy=computed(()=>phase.value!=='idle')
const imageComplete=computed(()=>interpretation.value?.status==='complete'&&typeof interpretation.value?.interpretation==='string'&&!!interpretation.value.interpretation.trim()&&!interpretation.value?.error)
const transientFailure=computed(()=>recommendation.value?.status==='rejected'&&recommendation.value?.recommendation_origin==='application_fallback')
const retryable=computed(()=>imageComplete.value&&['live','replay'].includes(snapshot.value?.metadata.mode)&&(!recommendation.value||recommendation.value.status==='pending'||transientFailure.value))
const displayedDecision=computed(()=>recommendation.value?.status==='accepted'?recommendation.value.decision:(recommendation.value||decisionError.value||decisionNotice.value)?'HOLD':null)
const decisionTimeout=ref(20)
const decisionReason=computed(()=>recommendation.value?.reason==='provider_timeout'
 ? `The decision model did not finish within the ${decisionTimeout.value}s request limit. No valid decision was returned. You can try a new decision request without analyzing the image again.`
 : readable(recommendation.value?.reason))
const readable=value=>value?String(value).replaceAll('_',' '):''
let controller,timer,epoch=0,statusEpoch=0,disposed=false,statusRequests=[],statusReady=Promise.resolve()

function cancelStatus(){
 for(const request of statusRequests){request.controller.abort();clearTimeout(request.timer)}
 statusRequests=[]
}

function loadStatus(){
 const version=++statusEpoch
 cancelStatus()
 statusReady=Promise.allSettled(['/api/ai/vision/status','/api/ai/status'].map(async (url,index)=>{
  const own=new AbortController(),ownTimer=setTimeout(()=>own.abort(),10000)
  statusRequests.push({controller:own,timer:ownTimer})
  const target=index===0?visionStatus:decisionStatus
  try{
   const r=await fetch(url,{signal:own.signal});if(!r.ok)throw Error('Provider status unavailable')
   const data=await r.json();if(!disposed&&version===statusEpoch)target.value=data
  }catch{if(!disposed&&version===statusEpoch)target.value=null}
  finally{clearTimeout(ownTimer)}
 }))
 return statusReady.then(()=>{if(version===statusEpoch)statusRequests=[]})
}
function clear(){
 epoch++;controller?.abort();controller=null;clearTimeout(timer)
 phase.value='idle';snapshot.value=null;interpretation.value=null;recommendation.value=null
 error.value='';decisionError.value='';decisionNotice.value='';requestId.value=null
}
watch(()=>props.selection,clear)
async function post(url,body,seconds){
 const own=new AbortController();controller=own
 const ownTimer=setTimeout(()=>own.abort(),seconds*1000);timer=ownTimer
 try{
  const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal:own.signal})
  const data=await r.json()
  if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Request failed. Retry a decision with the same identity.')
  return data
 }finally{clearTimeout(ownTimer);if(controller===own)controller=null}
}
function captureSelectionMatches(shot){
 const [symbol,interval,mode]=props.selection.split(':')
 const metadata=shot?.metadata
 return metadata&&metadata.symbol===symbol&&metadata.interval===interval&&
  ['live','replay','recorded','simulated'].includes(metadata.mode)&&
  (mode==='replay'?metadata.mode==='replay':mode==='live'&&metadata.mode!=='replay')
}
async function decide(version){
 if(disposed||version!==epoch||!imageComplete.value)return
 if(!['live','replay'].includes(snapshot.value.metadata.mode)){
  decisionNotice.value='Recorded or simulated chart capture: image interpretation remains available. HOLD is the application fallback; no AI decision was requested for this capture.'
  return
 }
 phase.value='decision'
 await statusReady
 if(disposed||version!==epoch)return
 phase.value='decision';decisionError.value='';decisionNotice.value=''
 decisionTimeout.value=decisionStatus.value?.timeout_seconds||20
 const metadata=snapshot.value.metadata
 const id=requestId.value||crypto.randomUUID();requestId.value=id
 try{
  const data=await post('/api/ai/decision',{request_id:id,symbol:metadata.symbol,interval:metadata.interval,mode:metadata.mode,policy:'advisory'},decisionTimeout.value+15)
  if(disposed||version!==epoch)return
  if((data.symbol&&data.symbol!==metadata.symbol)||(data.interval&&data.interval!==metadata.interval))throw Error('Decision response selection mismatch. Retry with the same identity.')
  if(data.status!=='pending'&&(data.symbol!==metadata.symbol||data.interval!==metadata.interval))throw Error('Decision response is missing selection metadata. Retry with the same identity.')
  if(!['accepted','rejected','pending'].includes(data.status)||(data.status==='accepted'&&!['BUY','SELL','HOLD'].includes(data.decision)))throw Error('Invalid decision response. Retry with the same identity.')
  if(data.status!=='pending'&&(data.policy!=='advisory'||data.trading_eligible!==false||data.execution_enabled!==false))throw Error('Decision response is missing advisory safeguards. Retry with the same identity.')
  if(data.status==='accepted'&&data.recommendation_origin!=='model')throw Error('Decision response has an invalid recommendation origin. Retry with the same identity.')
  if(data.status==='rejected'&&(data.recommendation_origin!=='application_fallback'||data.decision!=='HOLD'))throw Error('Invalid application fallback. Retry with the same identity.')
  if(data.warnings!==undefined&&(!Array.isArray(data.warnings)||data.warnings.some(value=>typeof value!=='string')))throw Error('Invalid decision warnings. Retry with the same identity.')
  recommendation.value=data
  if(data.status!=='pending')requestId.value=null
 }catch(e){
  if(!disposed&&version===epoch)decisionError.value=e.name==='AbortError'?'Decision interrupted. Retry safely with the same request identity.':e.message
 }
}
async function analyze(){
 if(busy.value)return
 clear();const version=++epoch;phase.value='vision'
 try{
  const shot=props.capture()
  if(!captureSelectionMatches(shot))throw Error('Captured chart does not match the selected symbol, interval or mode. Capture again.')
  snapshot.value=shot
  const data=await post('/api/ai/vision',shot,(visionStatus.value?.timeout_seconds||120)*2+10)
  if(disposed||version!==epoch)return
  interpretation.value=data
  if(data.status!=='complete'||typeof data.interpretation!=='string'||!data.interpretation.trim()||data.error){
   error.value=readable(data.error)||'Image interpretation did not complete. No recommendation was requested.'
   return
  }
  await decide(version)
 }catch(e){if(!disposed&&version===epoch)error.value=e.name==='AbortError'?'Chart analysis interrupted. No recommendation was requested.':e.message}
 finally{if(!disposed&&version===epoch)phase.value='idle'}
}
async function retryDecision(){
 if(busy.value||!retryable.value)return
 const version=++epoch
 // A terminal provider failure is audited; only an explicit new attempt gets a new key.
 // Uncertain delivery and pending results retain the existing key.
 if(transientFailure.value){requestId.value=null;recommendation.value=null}
 decisionError.value='';decisionNotice.value=''
 try{await decide(version)}finally{if(!disposed&&version===epoch)phase.value='idle'}
}
onMounted(loadStatus)
onUnmounted(()=>{disposed=true;statusEpoch++;cancelStatus();clear()})
</script>

<template>
 <CollapsiblePanel class="panel" storage-key="vision" title="Chart Analysis & Decision" subtitle="Image interpretation → advisory recommendation · no orders">
  <div class="vision-body">
   <h2>Analyze the chart, then get a decision</h2>
   <div class="provider-status">
    <p><b>Vision:</b> {{visionStatus?.provider || 'Provider unavailable'}} / {{visionStatus?.model || 'Not configured'}} · {{visionStatus?.image_input_supported===true?'Image input supported':visionStatus?.image_input_supported===false?'Model does not support images':'Image support checked on request'}}</p>
    <p><b>Decision:</b> {{decisionStatus?.provider || 'Provider unavailable'}} / {{decisionStatus?.model || 'Not configured'}} · {{decisionStatus?.configured?'Configured · availability checked on request':'Unavailable or not configured'}}</p>
   </div>
   <p>Analyze Chart sends the displayed image and chart labels to the vision model, then automatically requests a BUY, SELL or HOLD recommendation using saved market candles, indicators and simulated balances/positions. Stale or missing inputs are labeled and do not block this advisory request. No trades are executed.</p>
   <p class="muted">The chart image is frozen. The recommendation uses the latest saved backend data after image analysis, which may have newer timestamps or cover a different range. Visual interpretation is separate from checked market references. In Replay, the recommendation uses saved backend data, not the playback cursor.</p>
   <button :disabled="busy||!visionStatus?.configured" @click="analyze">{{phase==='vision'?'Analyzing chart…':phase==='decision'?'Requesting decision…':'Analyze Chart'}}</button>
   <button @click="loadStatus">Refresh provider status</button>
   <p v-if="busy" role="status">{{phase==='vision'?'Step 1 of 2 · Capturing chart and waiting for image interpretation…':`Step 2 of 2 · Requesting an advisory recommendation from saved market and account context… Provider deadline: ${decisionTimeout}s.`}}</p>
   <p v-if="error" role="alert">{{error}}</p>
   <figure v-if="snapshot"><img :src="snapshot.image" alt="Captured chart submitted for AI interpretation"/><figcaption>{{snapshot.metadata.symbol}} · {{snapshot.metadata.interval}} · {{snapshot.metadata.mode}} · captured {{snapshot.metadata.captured_at}}. Frozen capture; later chart changes are not included.</figcaption></figure>
   <section v-if="imageComplete" class="analysis-result" aria-label="Vision interpretation">
    <h3>Chart interpretation</h3><p class="muted">{{interpretation.provider}} / {{interpretation.model}}</p><p class="interpretation">{{interpretation.interpretation}}</p>
   </section>
   <section v-if="imageComplete" class="decision-result" aria-label="AI recommendation result">
    <div class="decision-heading"><h3>Advisory recommendation</h3><strong v-if="displayedDecision" :class="displayedDecision.toLowerCase()">{{displayedDecision}}</strong></div>
    <p v-if="recommendation?.status==='accepted'">AI recommendation · advisory snapshot · not eligible for automatic trading</p>
    <p v-else-if="recommendation?.status==='pending'">Awaiting model · HOLD until a response is available; no AI recommendation yet.</p>
    <p v-else-if="displayedDecision">Application fallback · no AI recommendation</p>
    <p v-if="decisionError">HOLD is the application's default while no checked model response is available.</p>
    <p v-if="decisionNotice" role="status">{{decisionNotice}}</p>
    <p v-if="decisionError" role="alert">{{decisionError}}</p>
    <template v-if="recommendation">
     <p>Response checks: {{recommendation.status}} · {{decisionReason || 'References checked against the saved snapshot · no simulated trade executed'}}</p>
     <ul v-if="recommendation.warnings?.length" class="context-warnings" aria-label="Advisory context warnings"><li v-for="warning in recommendation.warnings" :key="warning">{{readable(warning)}}</li></ul>
     <p v-if="recommendation.explanation">{{recommendation.explanation}}</p>
     <p v-if="recommendation.confidence_description">Model confidence description: {{recommendation.confidence_description}} (uncalibrated)</p>
     <dl class="detail-list" v-if="recommendation.context">
      <div><dt>Source / provenance</dt><dd>{{recommendation.context.market?.data_source || 'Unavailable'}} / {{recommendation.context.market?.data_mode || 'Unavailable'}}</dd></div>
      <div><dt>Referenced price</dt><dd>{{recommendation.context.market?.price ?? 'Unavailable'}}</dd></div>
      <div><dt>Source timestamp · UTC</dt><dd>{{recommendation.context.market?.source_timestamp || 'Unavailable'}}</dd></div>
      <div><dt>Age at request / feed</dt><dd>{{recommendation.context.source_age_seconds == null ? 'Unavailable' : recommendation.context.source_age_seconds+'s'}} / {{recommendation.context.feed?.state || 'Unavailable'}}</dd></div>
      <div><dt>SMA(20) / SMA(50)</dt><dd>{{recommendation.context.indicators?.sma20 ?? 'Unavailable'}} / {{recommendation.context.indicators?.sma50 ?? 'Unavailable'}}</dd></div>
     </dl>
     <p v-if="recommendation.requested_at" class="muted">Decision snapshot requested at {{recommendation.requested_at}}. It does not track later market changes.</p>
    </template>
    <button v-if="retryable&&!busy" @click="retryDecision">{{transientFailure?'Try decision again':requestId?'Retry decision':'Request decision'}}</button>
   </section>
   <p class="muted">Image interpretation and advisory recommendations can be inaccurate. Stale or incomplete inputs stay visible. If the model fails or returns inconsistent references, HOLD is an application fallback, not an AI recommendation. Automatic trading retains its separate freshness and validation checks; this panel does not enable the bot or submit orders.</p>
  </div>
 </CollapsiblePanel>
</template>

<style scoped>
.vision-body{padding:18px}.vision-body button{margin:8px 10px 8px 0}.provider-status{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.provider-status p{border:1px solid #2d3e53;border-radius:6px;padding:12px;overflow-wrap:anywhere;font-size:12px}.vision-body figure{margin:16px 0}.vision-body img{max-width:100%;height:auto;border:1px solid #33445e;border-radius:6px}.vision-body figcaption{color:#8e9fb6;font-size:12px;overflow-wrap:anywhere}.interpretation{white-space:pre-wrap;overflow-wrap:anywhere}.analysis-result,.decision-result{margin-top:16px;border-top:1px solid #2d3e53;padding-top:12px}.decision-result{background:#141e2b;border:1px solid #31445b;border-radius:6px;padding:16px}.decision-heading{display:flex;align-items:center;justify-content:space-between;gap:16px}.decision-heading strong{border:1px solid currentColor;border-radius:5px;padding:6px 12px;letter-spacing:.6px}.buy{color:#54d6b1}.sell{color:#ed8093}.hold{color:#e9b764}.no-action{color:#9cabc0}.decision-result dd{overflow-wrap:anywhere}@media(max-width:650px){.provider-status{grid-template-columns:1fr;gap:0}.decision-heading{align-items:flex-start;flex-direction:column;gap:4px}.decision-result{padding:12px}}
</style>
