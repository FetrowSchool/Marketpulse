import {mount,flushPromises} from '@vue/test-utils'
import {it,expect,vi,afterEach} from 'vitest'
import AITradingPanel from '../src/components/AITradingPanel.vue'
let wrapper
const state={mode:'SIMULATED',enabled:false,state:'disabled',configuration:{symbol:'AAPL',interval:'1m'},account:{cash:'10000',equity:'10000',realized_pl:'0'},provider_status:{model:'mock/model'},latest_ai_review:null}
afterEach(()=>{wrapper?.unmount();vi.unstubAllGlobals()})
it('defaults off and enables only on explicit button; replay disables controls',async()=>{
 vi.stubGlobal('fetch',vi.fn(async(url,options)=>({ok:true,json:async()=>options?.method==='POST'?{}:state})))
 wrapper=mount(AITradingPanel,{props:{symbol:'AAPL',interval:'1m'}});await flushPromises()
 expect(fetch.mock.calls.every(([,o])=>!o?.method)).toBe(true)
 expect(wrapper.text()).toContain('AI automation OFF')
 await wrapper.get('[aria-label="Toggle automatic AI trading"]').trigger('click');await flushPromises()
 const call=fetch.mock.calls.find(([,o])=>o?.method==='POST')
 expect(JSON.parse(call[1].body)).toEqual({enabled:true,symbol:'AAPL',interval:'1m'})
 await wrapper.setProps({replay:true});expect(wrapper.get('[aria-label="Toggle automatic AI trading"]').element.disabled).toBe(true)
})
it('separates model agreement from actual order/fill and shows failures',async()=>{
 vi.stubGlobal('fetch',vi.fn(async()=>({ok:true,json:async()=>({...state,enabled:true,latest_ai_review:{recommendation:'BUY',combined_decision:'HOLD',validation_status:'rejected',reason:'provider_timeout'},last_action:{status:'skipped',reason:'provider_timeout',quantity:0}})})))
 wrapper=mount(AITradingPanel,{props:{symbol:'AAPL',interval:'1m'}});await flushPromises()
 expect(wrapper.text()).toContain('Combined decision: HOLD')
 expect(wrapper.text()).toContain('provider timeout')
 expect(wrapper.text()).toContain('order #— · fill #—')
})
it('explains a waiting live bot and offers a separate demo without enabling trading',async()=>{
 vi.stubGlobal('fetch',vi.fn(async()=>({ok:true,json:async()=>({...state,enabled:true,reason:'historical_revision_not_reexecuted',last_signal:null})})))
 wrapper=mount(AITradingPanel,{props:{symbol:'MSFT',interval:'5m',replay:true}});await flushPromises()
 expect(wrapper.text()).toContain('Watching for the next completed-candle crossover')
 expect(wrapper.get('[aria-label="Toggle automatic AI trading"]').element.disabled).toBe(true)
 expect(wrapper.get('[aria-label="Run bot demo"]').element.disabled).toBe(false)
 expect(fetch.mock.calls.every(([url,options])=>url==='/api/ai-strategy/status'&&!options?.method)).toBe(true)
})
