<script setup>
import {ref,computed,watch,onMounted,onUnmounted} from 'vue'
import CollapsiblePanel from './CollapsiblePanel.vue'
const props=defineProps({symbol:{type:String,required:true},interval:{type:String,required:true},replay:Boolean})
const messages=ref([]),input=ref(''),error=ref(''),busy=ref(false),conversation=ref(null),pending=ref(null)
const key=computed(()=>`marketpulse-chat:${props.symbol}:${props.interval}:${props.replay?'replay':'live'}`)
let generation=0,controller
function clear(){generation++;controller?.abort();messages.value=[];input.value='';error.value='';busy.value=false;conversation.value=null;pending.value=null}
async function restore(){
 clear();const version=generation
 try{
  const id=localStorage.getItem(key.value);if(!id)return
  controller=new AbortController()
  const r=await fetch(`/api/ai/chat/${encodeURIComponent(id)}`,{signal:controller.signal})
  if(!r.ok)throw Error('Saved conversation unavailable. Start a new conversation to continue.')
  const data=await r.json();if(version!==generation)return
  if(data.conversation.symbol!==props.symbol||data.conversation.interval!==props.interval||data.conversation.mode!==(props.replay?'replay':'live'))throw Error('Conversation selection mismatch')
  conversation.value=id;messages.value=data.messages
 }catch(e){if(version===generation)error.value=e.message}
}
function reset(){clear();try{localStorage.removeItem(key.value)}catch{}}
async function send(){
 if(busy.value||!input.value.trim())return
 const version=++generation;busy.value=true;error.value=''
 const body=pending.value||{message:input.value.trim(),symbol:props.symbol,interval:props.interval,mode:props.replay?'replay':'live',conversation_id:conversation.value,request_id:crypto.randomUUID()}
 pending.value=body;controller=new AbortController();const own=controller
 const timer=setTimeout(()=>own.abort(),135000)
 try{
  const r=await fetch('/api/ai/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal:own.signal})
  if(!r.ok)throw Error('Chat request failed. Retry preserves the request identity, or start a new conversation.')
  const data=await r.json();if(version!==generation)return
  if(data.context?.symbol!==props.symbol||data.context?.interval!==props.interval)throw Error('Response selection mismatch')
  conversation.value=data.conversation_id
  try{localStorage.setItem(key.value,conversation.value)}catch{}
  if(!messages.value.some(m=>m.request_id===body.request_id&&m.role==='user'))messages.value.push({role:'user',content:body.message,request_id:body.request_id})
  messages.value=messages.value.filter(m=>!(m.role==='assistant'&&m.request_id===body.request_id))
  messages.value.push(data)
  if(data.status==='pending')error.value='Request pending or interrupted. Retry checks its saved status; a backend restart may require a new conversation.'
  else {pending.value=null;input.value=''}
 }catch(e){if(version===generation)error.value=e.name==='AbortError'?'Request interrupted. Retry safely with the same message.':e.message}
 finally{clearTimeout(timer);if(version===generation)busy.value=false}
}
watch(()=>[props.symbol,props.interval,props.replay],restore)
onMounted(restore);onUnmounted(()=>{generation++;controller?.abort()})
</script>
<template>
 <CollapsiblePanel class="panel chat-panel" storage-key="chat" title="Workstation Chat" subtitle="Read-only AI · cannot place trades">
  <div class="chat-body">
   <h2>Workstation Chat · {{symbol}} / {{interval}}</h2>
   <p>Ask about market data, SMA signals, bot decisions, simulated positions or your latest backtest. Sends your message and saved market/account activity to the configured AI provider. Do not enter secrets.</p>
   <p v-if="replay" class="muted">REPLAY VIEW: answers use saved database and current account records, not the replay cursor.</p>
   <div class="chat-history" aria-label="Chat history" aria-live="polite">
    <p v-if="!messages.length">No messages yet. Try “Why was the last trade skipped?”</p>
    <article v-for="(message,index) in messages" :key="message.id || index" :class="message.role">
     <b>{{message.role==='user'?'You':'AI · read-only'}}</b>
     <p class="message-text">{{message.content || (message.status==='pending'?'Awaiting provider response…':'No model answer available.')}}</p>
     <p v-if="message.error" role="alert">{{message.error.replaceAll('_',' ')}}</p>
     <small v-if="message.created_at">{{message.created_at}} · {{message.provider}} / {{message.model}}</small>
     <details v-if="message.role==='assistant'&&message.context">
      <summary>Retrieved context · {{message.context.captured_at}}</summary>
      <p>Source {{message.context.market?.data_source || 'Unavailable'}} · feed {{message.context.feed?.state || 'Unavailable'}} · source age {{message.context.source_age_seconds ?? 'Unavailable'}} seconds</p>
      <p>Missing: {{message.context.missing?.join(', ') || 'None in the retrieved sections'}}. Results are bounded snapshots; older records may be omitted.</p>
      <pre>{{JSON.stringify(message.context,null,2)}}</pre>
     </details>
    </article>
   </div>
   <form @submit.prevent="send">
    <label for="chat-message">Message</label>
    <textarea id="chat-message" v-model="input" maxlength="4000" rows="3" :disabled="busy||!!pending" placeholder="Ask about the workstation…" />
    <button type="submit" :disabled="busy||!input.trim()">{{busy?'Asking…':pending?'Retry message':'Send'}}</button>
    <button type="button" @click="reset">New conversation</button>
   </form>
   <p v-if="busy" role="status">Retrieving context and waiting for the model…</p>
   <p v-if="error" role="alert">{{error}}</p>
   <p class="muted">AI explanations can be incorrect; compare the retrieved records. No conversational trading actions are available. Simulated or historical profits do not guarantee future returns. New conversation preserves old messages in SQLite.</p>
  </div>
 </CollapsiblePanel>
</template>
<style scoped>
.chat-body{padding:18px}.chat-history{max-height:420px;overflow:auto;margin:16px 0}.chat-history article{border:1px solid var(--border,#26334b);border-radius:8px;padding:12px;margin:10px 0}.chat-history .user{background:#15253a}.message-text{white-space:pre-wrap;overflow-wrap:anywhere}.chat-body textarea{display:block;width:100%;box-sizing:border-box;background:#0c1422;color:#e4eaf5;border:1px solid #33445e;border-radius:6px;padding:10px;margin:8px 0}.chat-body button{margin:8px 10px 8px 0}.chat-body pre{max-height:240px;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}.chat-body small{overflow-wrap:anywhere}
</style>
