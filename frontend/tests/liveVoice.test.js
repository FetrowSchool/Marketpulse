import {it,expect,vi,afterEach} from 'vitest'
import {flushPromises} from '@vue/test-utils'
import {createLiveVoice} from '../src/services/liveVoice.js'
let voice
const SDP='v=0\r\nm=audio 9 RTP/AVP 111\r\n'
function harness({permission=false,unavailable=false,playback=false}={}){
 const track={enabled:true,stop:vi.fn()},stream={getTracks:()=>[track],getAudioTracks:()=>[track]}
 const dc={readyState:'open',send:vi.fn(),close:vi.fn()}
 const pc={addTrack:vi.fn(),createDataChannel:()=>dc,createOffer:async()=>({sdp:SDP}),setLocalDescription:async()=>{},localDescription:{sdp:SDP},setRemoteDescription:async()=>{},close:vi.fn(),connectionState:'new'}
 const audio={play:vi.fn(()=>playback?Promise.reject(Error('blocked')):Promise.resolve()),pause:vi.fn()}
 const states=[],contexts=[]
 const fetchFn=vi.fn(async(url,options)=>{
  if(url.endsWith('/config'))return {ok:true,json:async()=>({configured:true,connect_timeout_seconds:20,heartbeat_seconds:5})}
  if(unavailable)return {ok:false,json:async()=>({detail:'provider unavailable'})}
  if(url.endsWith('/sessions'))return {ok:true,json:async()=>({session_id:'s'.repeat(32),sdp:SDP,expires_at:new Date(Date.now()+30000).toISOString(),context:{symbol:'AAPL'}})}
  return {ok:true,json:async()=>url.endsWith('/context')?{symbol:'AAPL',account:{cash:'10000'}}:{state:'active'}}
 })
 voice=createLiveVoice({fetchFn,getMedia:async()=>{if(permission)throw Object.assign(Error(),{name:'NotAllowedError'});return stream},makePeer:()=>pc,makeAudio:()=>audio,onState:s=>states.push(s),onContext:c=>contexts.push(c)})
 return {track,stream,dc,pc,audio,fetchFn,states,contexts}
}
const selection={symbol:'AAPL',interval:'1m',mode:'live'}
afterEach(async()=>{await voice?.end();vi.useRealTimers()})
it('connects native tracks, receives audio, mutes and releases resources on repeated stop/start',async()=>{
 const h=harness();await voice.start(selection)
 expect(h.pc.addTrack).toHaveBeenCalledWith(h.track,h.stream)
 h.pc.connectionState='connected';h.pc.onconnectionstatechange()
 expect(voice.getState().state).toBe('connected')
 h.pc.ontrack({streams:[{}]});await Promise.resolve();expect(h.audio.play).toHaveBeenCalled()
 voice.mute();expect(h.track.enabled).toBe(false);voice.mute();expect(h.track.enabled).toBe(true)
 await voice.end();await voice.end();expect(h.track.stop).toHaveBeenCalledTimes(1);expect(h.pc.close).toHaveBeenCalledTimes(1)
 await voice.start(selection);expect(h.fetchFn.mock.calls.filter(([u])=>u==='/api/voice/sessions')).toHaveLength(2)
})
it('permission denial never creates a provider session',async()=>{
 const h=harness({permission:true});await voice.start(selection)
 expect(voice.getState().permission).toBe('denied');expect(h.fetchFn).toHaveBeenCalledTimes(1)
})
it('provider failures release microphone and connection',async()=>{
 const h=harness({unavailable:true});await voice.start(selection)
 expect(voice.getState().error).toContain('provider unavailable');expect(h.track.stop).toHaveBeenCalled()
})
it('network failure cleans up without automatic microphone reconnection',async()=>{
 const h=harness();await voice.start(selection);h.pc.connectionState='failed';h.pc.onconnectionstatechange();await Promise.resolve()
 expect(h.track.stop).toHaveBeenCalled();expect(voice.getState().state).toBe('error')
})
it('playback failure terminates capture',async()=>{
 const h=harness({playback:true});await voice.start(selection);h.pc.ontrack({streams:[{}]});await Promise.resolve();await Promise.resolve()
 expect(h.track.stop).toHaveBeenCalled();expect(voice.getState().error).toContain('playback blocked')
})
it('session expiry stops tracks',async()=>{
 vi.useFakeTimers();const h=harness();await voice.start(selection)
 h.pc.connectionState='connected';h.pc.onconnectionstatechange()
 await vi.advanceTimersByTimeAsync(31000);expect(h.track.stop).toHaveBeenCalled();expect(voice.getState().state).toBe('expired')
})
it('allows only the read-only context tool and deduplicates provider call IDs',async()=>{
 const h=harness();await voice.start(selection)
 const event={data:JSON.stringify({type:'response.function_call_arguments.done',name:'get_workstation_context',call_id:'call1',arguments:'{}'})}
 await h.dc.onmessage(event);await h.dc.onmessage(event)
 expect(h.fetchFn.mock.calls.filter(([u])=>u==='/api/voice/context')).toHaveLength(1)
 await h.dc.onmessage({data:JSON.stringify({type:'response.function_call_arguments.done',name:'buy_stock',call_id:'call2',arguments:'{}'})})
 expect(h.fetchFn.mock.calls.some(([u])=>u.includes('/orders'))).toBe(false)
 expect(h.dc.send.mock.calls.at(-2)[0]).toContain('unavailable')
})
it('stops microphone acquired after user cancels permission dialog',async()=>{
 const h=harness();let resolve
 voice=createLiveVoice({fetchFn:h.fetchFn,getMedia:()=>new Promise(r=>resolve=r),makePeer:()=>h.pc})
 const starting=voice.start(selection);await Promise.resolve();await Promise.resolve();await Promise.resolve()
 await voice.end();resolve(h.stream);await starting;await flushPromises()
 expect(h.track.stop).toHaveBeenCalled();expect(h.fetchFn.mock.calls.some(([u])=>u==='/api/voice/sessions')).toBe(false)
})

it('times out a permission request with no prompt and stops a late microphone grant',async()=>{
 vi.useFakeTimers();const h=harness();let resolve
 voice=createLiveVoice({fetchFn:h.fetchFn,getMedia:()=>new Promise(r=>resolve=r),makePeer:()=>h.pc})
 const starting=voice.start(selection)
 await vi.advanceTimersByTimeAsync(20001);await starting
 expect(voice.getState().permission).toBe('no response')
 expect(voice.getState().error).toContain('regular browser')
 expect(h.fetchFn.mock.calls.some(([u])=>u==='/api/voice/sessions')).toBe(false)
 resolve(h.stream);await Promise.resolve();await Promise.resolve()
 expect(h.track.stop).toHaveBeenCalledOnce()
})
