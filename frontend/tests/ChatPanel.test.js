import {mount,flushPromises} from '@vue/test-utils'
import {it,expect,vi,afterEach,beforeEach} from 'vitest'
import ChatPanel from '../src/components/ChatPanel.vue'
let wrapper
beforeEach(()=>localStorage.clear())
afterEach(()=>{wrapper?.unmount();vi.unstubAllGlobals()})
const answer={id:2,conversation_id:'convo',role:'assistant',status:'complete',content:'Cash is $10,000 SIMULATED.',context:{symbol:'AAPL',interval:'1m',captured_at:'2026-01-01',missing:['market'],account:{cash:'10000'}}}
it('sends selection, renders answer and retrieved context, resets without trading',async()=>{
 vi.stubGlobal('fetch',vi.fn(async(url,o)=>({ok:true,json:async()=>({...answer,request_id:JSON.parse(o.body).request_id})})))
 wrapper=mount(ChatPanel,{props:{symbol:'AAPL',interval:'1m'}})
 await wrapper.get('textarea').setValue('How much cash?');await wrapper.get('form').trigger('submit');await flushPromises()
 expect(wrapper.text()).toContain('Cash is $10,000 SIMULATED.')
 expect(wrapper.text()).toContain('Retrieved context')
 expect(JSON.parse(fetch.mock.calls[0][1].body).symbol).toBe('AAPL')
 expect(localStorage.getItem('marketpulse-chat:AAPL:1m:live')).toBe('convo')
 await wrapper.findAll('button').find(b=>b.text()==='New conversation').trigger('click')
 expect(wrapper.text()).not.toContain('Cash is $10,000 SIMULATED.')
 expect(fetch).toHaveBeenCalledTimes(1)
})
it('preserves retry identity and clears history on selection change',async()=>{
 vi.stubGlobal('fetch',vi.fn(async()=>{throw Error('offline')}))
 wrapper=mount(ChatPanel,{props:{symbol:'AAPL',interval:'1m'}})
 await wrapper.get('textarea').setValue('Question');await wrapper.get('form').trigger('submit');await flushPromises()
 await wrapper.get('form').trigger('submit');await flushPromises()
 expect(fetch.mock.calls[0][1].body).toBe(fetch.mock.calls[1][1].body)
 expect(wrapper.text()).toContain('offline')
 await wrapper.setProps({symbol:'MSFT',replay:true});await flushPromises()
 expect(wrapper.text()).toContain('not the replay cursor')
 expect(wrapper.get('textarea').element.value).toBe('')
})
it('restores persisted messages on refresh without sending a model request',async()=>{
 localStorage.setItem('marketpulse-chat:AAPL:1m:live','convo')
 vi.stubGlobal('fetch',vi.fn(async()=>({ok:true,json:async()=>({conversation:{symbol:'AAPL',interval:'1m',mode:'live'},messages:[answer]})})))
 wrapper=mount(ChatPanel,{props:{symbol:'AAPL',interval:'1m'}});await flushPromises()
 expect(wrapper.text()).toContain('Cash is $10,000 SIMULATED.')
 expect(fetch.mock.calls[0][0]).toBe('/api/ai/chat/convo')
})
