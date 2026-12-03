<script setup>
import {ref,onMounted,onUnmounted,watch} from 'vue'
import CollapsiblePanel from './CollapsiblePanel.vue'
import {createLiveVoice} from '../services/liveVoice.js'
const props=defineProps({symbol:{type:String,required:true},interval:{type:String,required:true},replay:Boolean})
const config=ref(null),state=ref({state:'idle',permission:'not requested',activity:'idle',elapsed:0,error:'',muted:false}),context=ref(null),transcript=ref('')
const voice=createLiveVoice({onState:v=>state.value=v,onContext:v=>context.value=v,onTranscript:v=>transcript.value=v})
async function load(){try{const r=await fetch('/api/voice/config');config.value=r.ok?await r.json():null}catch{config.value=null}}
function start(){context.value=null;transcript.value='';voice.start({symbol:props.symbol,interval:props.interval,mode:props.replay?'replay':'live'})}
function interruption(){voice.end('interrupted')}
function hidden(){if(document.hidden)interruption()}
watch(()=>[props.symbol,props.interval,props.replay],()=>{voice.end('selection changed');context.value=null;transcript.value=''})
onMounted(()=>{load();window.addEventListener('pagehide',interruption);document.addEventListener('visibilitychange',hidden)})
onUnmounted(()=>{voice.end();window.removeEventListener('pagehide',interruption);document.removeEventListener('visibilitychange',hidden)})
</script>
<template>
 <CollapsiblePanel class="panel voice-panel" storage-key="live-voice" title="Live Voice" :subtitle="state.state==='connected'?'Microphone conversation active':'Native two-way audio · read only'">
  <div class="voice-body">
   <h2>Live Voice · {{symbol}} / {{interval}}</h2>
   <p>{{config?.provider || 'OpenAI'}} / {{config?.model || 'Unavailable'}} · WebRTC audio · maximum {{config?.duration_seconds ?? '—'}} seconds</p>
   <p>Start sends microphone audio to OpenAI and plays the model’s spoken response. Saved market and simulated-account context is supplied for discussion. No spoken command can place orders. Changing selection or leaving this tab ends the call.</p>
   <p v-if="replay">REPLAY VIEW: context is saved database/current account, not the replay cursor.</p>
   <div class="voice-state" role="status">{{state.state}} · {{state.activity}} · {{state.elapsed}}s</div>
   <p>Microphone permission: {{state.permission}} · {{state.muted?'Muted':'Unmuted when connected'}}</p>
   <button :disabled="!config?.configured||['permission','connecting','connected'].includes(state.state)" @click="start">Start Conversation</button>
   <button :disabled="!['permission','connecting','connected'].includes(state.state)" @click="voice.end()">End Conversation</button>
   <button :disabled="state.state!=='connected'" @click="voice.mute()">{{state.muted?'Unmute':'Mute'}}</button>
   <button @click="load">Refresh voice configuration</button>
   <p v-if="!config?.configured" class="muted">Configure the backend OpenAI credential to enable live audio.</p>
   <p v-if="state.error" role="alert">{{state.error}}</p>
   <p v-if="config?.error" role="alert">{{config.error}}</p>
   <p v-if="transcript" class="voice-transcript"><b>Latest spoken response:</b> {{transcript}}</p>
   <details><summary>Audio connection diagnostics</summary><p>Microphone packets sent: {{state.micPackets ?? 0}} · received audio packets: {{state.remotePackets ?? 0}} · provider speech events: {{state.speechEvents ?? 0}}</p><p>Microphone energy: {{state.micEnergy ?? 0}} · received audio energy: {{state.remoteEnergy ?? 0}}</p></details>
   <details v-if="context"><summary>Context supplied · {{context.captured_at}}</summary><pre>{{JSON.stringify(context,null,2)}}</pre></details>
   <p class="muted">Audio is AI-generated. Native live audio is distinct from text chat. The app does not record audio; provider retention policies apply. Explanations may be wrong. Historical results do not guarantee future returns.</p>
  </div>
 </CollapsiblePanel>
</template>
<style scoped>
.voice-body{padding:18px}.voice-body button{margin:8px 10px 8px 0}.voice-state{border-left:3px solid #62c9ff;padding:10px;background:#142637}.voice-transcript{white-space:pre-wrap;overflow-wrap:anywhere}.voice-body pre{max-height:260px;overflow:auto;white-space:pre-wrap;font-size:12px;overflow-wrap:anywhere}
</style>
