import {mount,flushPromises} from '@vue/test-utils'
import {it,expect,vi,afterEach} from 'vitest'
const mocks=vi.hoisted(()=>({start:vi.fn(),end:vi.fn(),mute:vi.fn(),options:null}))
vi.mock('../src/services/liveVoice.js',()=>({createLiveVoice:options=>{mocks.options=options;return mocks}}))
import VoicePanel from '../src/components/VoicePanel.vue'
let wrapper
afterEach(()=>{wrapper?.unmount();vi.unstubAllGlobals();vi.clearAllMocks()})
it('requires explicit start and stops on selection changes and unmount',async()=>{
 vi.stubGlobal('fetch',vi.fn(async()=>({ok:true,json:async()=>({configured:true,model:'gpt-realtime-2.1',duration_seconds:300})})))
 wrapper=mount(VoicePanel,{props:{symbol:'AAPL',interval:'1m'}});await flushPromises()
 expect(mocks.start).not.toHaveBeenCalled()
 await wrapper.findAll('button').find(b=>b.text()==='Start Conversation').trigger('click')
 expect(mocks.start).toHaveBeenCalledWith({symbol:'AAPL',interval:'1m',mode:'live'})
 mocks.options.onState({state:'connected',activity:'speaking',permission:'granted',elapsed:12,muted:false});await flushPromises()
 expect(wrapper.text()).toContain('connected · speaking · 12s')
 await wrapper.setProps({symbol:'MSFT',replay:true})
 expect(mocks.end).toHaveBeenCalledWith('selection changed')
 expect(wrapper.text()).toContain('not the replay cursor')
})
it('displays unavailable credentials and microphone errors',async()=>{
 vi.stubGlobal('fetch',vi.fn(async()=>({ok:true,json:async()=>({configured:false})})))
 wrapper=mount(VoicePanel,{props:{symbol:'AAPL',interval:'1m'}});await flushPromises()
 expect(wrapper.findAll('button').find(b=>b.text()==='Start Conversation').element.disabled).toBe(true)
 mocks.options.onState({state:'error',permission:'denied',error:'Microphone permission denied'});await flushPromises()
 expect(wrapper.get('[role="alert"]').text()).toBe('Microphone permission denied')
})
