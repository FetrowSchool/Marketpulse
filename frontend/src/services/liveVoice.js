// Native WebRTC microphone/output audio. No STT/TTS fallback or trading routes.
export function createLiveVoice({onState=()=>{},onContext=()=>{},onTranscript=()=>{},fetchFn=fetch,
 getMedia=()=>{if(!navigator.mediaDevices?.getUserMedia)throw Error('Microphone access is unavailable here. Open MarketPulse in a regular browser on localhost or HTTPS.');return navigator.mediaDevices.getUserMedia({audio:true,video:false})},makePeer=()=>new RTCPeerConnection(),makeAudio=()=>new Audio()}={}){
 let generation=0,pc,stream,audio,dc,session,abort,connectTimer,permissionTimer,cancelPermission,tick,heartbeat,busy=false,muted=false
 let state={state:'idle',permission:'not requested',activity:'idle',elapsed:0,error:'',muted:false}
 const emit=patch=>{state={...state,...patch};onState({...state})}
 async function post(path,body,options={}){
  const r=await fetchFn('/api/voice'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),...options})
  const data=await r.json();if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Voice request failed');return data
 }
 function release(){
  clearTimeout(permissionTimer);cancelPermission?.(Error('Voice canceled'));cancelPermission=null
  clearTimeout(connectTimer);clearInterval(tick);clearInterval(heartbeat)
  if(dc){dc.onclose=null;dc.onerror=null;dc.onmessage=null;dc.close();dc=null}
  if(pc){pc.onconnectionstatechange=null;pc.ontrack=null;pc.close();pc=null}
  stream?.getTracks().forEach(track=>{track.onended=null;track.stop()});stream=null
  if(audio){audio.pause();audio.srcObject=null;audio=null}
 }
 async function end(reason='ended',error=''){
  generation++;busy=false;abort?.abort();release();muted=false
  const id=session?.session_id;session=null
  emit({state:reason,error,activity:'idle',muted:false})
  if(id){try{await post('/sessions/end',{session_id:id},{keepalive:true})}catch{emit({error:error||'Local audio stopped; backend cleanup will retry.'})}}
 }
 async function start(selection){
  if(busy||pc)return
  busy=true;const version=++generation;emit({state:'permission',permission:'requesting',error:'',elapsed:0,micPackets:0,remotePackets:0,micEnergy:0,remoteEnergy:0,speechEvents:0})
  try{
   const configResponse=await fetchFn('/api/voice/config');if(!configResponse.ok)throw Error('Voice configuration unavailable')
   const config=await configResponse.json();if(version!==generation)return
   if(!config.configured)throw Error('OpenAI voice credentials are not configured')
   const mediaPromise=Promise.resolve().then(getMedia)
   // A browser may leave permission unresolved without showing a prompt. Never keep
   // the UI pending indefinitely; a late grant must not leave a microphone active.
   mediaPromise.then(acquired=>{if(version!==generation)acquired.getTracks().forEach(t=>t.stop())}).catch(()=>{})
   const acquired=await Promise.race([mediaPromise,new Promise((resolve,reject)=>{
    cancelPermission=reject
    permissionTimer=setTimeout(()=>reject(Object.assign(Error('No microphone permission response. Open MarketPulse in a regular browser, check its microphone/site permissions, then retry.'),{name:'PermissionTimeoutError'})),20000)
   })])
   clearTimeout(permissionTimer);cancelPermission=null
   if(version!==generation)return
   stream=acquired;emit({permission:'granted',state:'connecting'})
   pc=makePeer();audio=makeAudio();audio.autoplay=true
   for(const track of stream.getTracks()){track.onended=()=>end('error','Microphone disconnected');pc.addTrack(track,stream)}
   pc.ontrack=event=>{if(version!==generation)return;audio.srcObject=event.streams[0];Promise.resolve(audio.play()).catch(()=>{if(version===generation)end('error','Audio playback blocked. Allow sound and start again.')})}
   pc.onconnectionstatechange=()=>{
    if(version!==generation)return
    if(pc.connectionState==='connected'){clearTimeout(connectTimer);emit({state:'connected',activity:'listening'})}
    else if(['failed','disconnected','closed'].includes(pc.connectionState))end('error','Voice connection interrupted')
   }
   dc=pc.createDataChannel('oai-events');const handled=new Set()
   const send=event=>{if(version===generation&&dc?.readyState==='open')dc.send(JSON.stringify(event))}
   dc.onopen=()=>send({type:'response.create',response:{instructions:'Briefly introduce yourself as the read-only MarketPulse voice assistant. Ask what the user would like to discuss. Do not invent market facts.'}})
   dc.onclose=()=>{if(version===generation)end('error','Voice data connection closed')}
   dc.onerror=()=>{if(version===generation)end('error','Voice data connection failed')}
   dc.onmessage=async event=>{
    if(version!==generation||typeof event.data!=='string'||event.data.length>100000)return
    let message;try{message=JSON.parse(event.data)}catch{return}
    if(message.type==='error'){end('error','Realtime provider reported an error');return}
    if(message.type==='input_audio_buffer.speech_started')emit({activity:'hearing speech',speechEvents:(state.speechEvents||0)+1})
    if(message.type==='input_audio_buffer.speech_stopped')emit({activity:'thinking'})
    if(message.type==='output_audio_buffer.started')emit({activity:'speaking'})
    if(['output_audio_buffer.stopped','output_audio_buffer.cleared'].includes(message.type))emit({activity:muted?'muted':'listening'})
    if(message.type==='response.output_audio_transcript.done'&&typeof message.transcript==='string')onTranscript(message.transcript.slice(0,8000))
    if(message.type==='response.function_call_arguments.done'){
     if(!session||typeof message.call_id!=='string'||message.call_id.length>200||handled.has(message.call_id)||handled.size>=100)return
     handled.add(message.call_id)
     let output
     try{
      const args=JSON.parse(message.arguments)
      if(message.name!=='get_workstation_context'||!args||Array.isArray(args)||Object.keys(args).length)throw Error('Only the read-only context tool is available')
      output=await post('/context',{session_id:session.session_id,name:message.name,arguments:args},{signal:abort.signal})
      if(version!==generation)return;onContext(output)
     }catch{output={error:'Current workstation context unavailable. Explain the limitation; do not invent values or execute actions.'}}
     send({type:'conversation.item.create',item:{type:'function_call_output',call_id:message.call_id,output:JSON.stringify(output)}})
     send({type:'response.create'})
    }
   }
   connectTimer=setTimeout(()=>end('error','Voice connection timed out'),config.connect_timeout_seconds*1000)
   await pc.setLocalDescription(await pc.createOffer())
   if(version!==generation)return
   abort=new AbortController()
   const created=await post('/sessions',{request_id:crypto.randomUUID(),sdp:pc.localDescription.sdp,...selection},{signal:abort.signal})
   if(version!==generation){post('/sessions/end',{session_id:created.session_id},{keepalive:true}).catch(()=>{});return}
   session=created;onContext(created.context)
   await pc.setRemoteDescription({type:'answer',sdp:created.sdp})
   if(version!==generation)return
   const started=Date.now();const expires=Date.parse(created.expires_at)
   if(!Number.isFinite(expires))throw Error('Invalid voice session expiry')
   tick=setInterval(()=>{
    emit({elapsed:Math.floor((Date.now()-started)/1000)})
    pc?.getStats?.().then(stats=>{
     if(version!==generation)return
     const diagnostics={}
     stats.forEach(row=>{
      if(row.kind!=='audio'&&row.mediaType!=='audio')return
      if(row.type==='outbound-rtp')diagnostics.micPackets=row.packetsSent||0
      if(row.type==='inbound-rtp'){diagnostics.remotePackets=row.packetsReceived||0;diagnostics.remoteEnergy=row.totalAudioEnergy||0}
      if(row.type==='media-source')diagnostics.micEnergy=row.totalAudioEnergy||0
     });emit(diagnostics)
    }).catch(()=>{})
    if(Date.now()>=expires)end('expired')
   },500)
   let checking=false
   heartbeat=setInterval(async()=>{
    if(checking||!session)return;checking=true
    try{const result=await post('/sessions/heartbeat',{session_id:session.session_id},{signal:abort.signal});if(version===generation&&result.state!=='active')end('ended',result.reason||'Session ended')}
    catch{if(version===generation)end('error','Backend connection lost')}
    finally{checking=false}
   },config.heartbeat_seconds*1000)
  }catch(e){if(version===generation){if(e.name==='NotAllowedError')emit({permission:'denied'});if(e.name==='PermissionTimeoutError')emit({permission:'no response'});await end('error',e.name==='NotAllowedError'?'Microphone permission denied':e.message)}}
  finally{if(version===generation)busy=false}
 }
 function mute(){if(!stream)return;muted=!muted;stream.getAudioTracks().forEach(t=>t.enabled=!muted);emit({muted,activity:muted?'muted':'listening'})}
 return {start,end,mute,getState:()=>({...state})}
}
