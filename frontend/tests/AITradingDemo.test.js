import {mount,flushPromises} from '@vue/test-utils'
import {afterEach,beforeEach,it,expect,vi} from 'vitest'
import AITradingDemo from '../src/components/AITradingDemo.vue'

let wrapper
const candle={id:51,symbol:'AAPL',candle_interval:'1m',data_mode:'simulated',candle_open_timestamp:'2026-01-06T15:50:00.000000Z'}
function example(){
 const initial={step:1,title:'Warmup candles',explanation:'Synthetic prices initialize the moving averages.',sma_signal:'HOLD',ai_recommendation:null,validation_status:'not_requested',combined_decision:'HOLD',action:'waiting',quantity:0,execution_price:null,account:{cash:'10000',equity:'10000',realized_pl:'0',unrealized_pl:'0',positions:[]},candles:[candle],indicators:{points:[],signals:[]},orders:[],fills:[]}
 const fill={id:1,order_id:1,symbol:'AAPL',side:'BUY',quantity:16,execution_price:'125',interval:'1m',source_timestamp:'2026-01-06T15:51:01.000000Z'}
 return {mode:'DEMO',market_data:'synthetic',model_behavior:'scripted',notice:'Isolated synthetic example',symbol:'AAPL',interval:'1m',starting_cash:'10000',frames:[initial,{...initial,step:2,title:'SMA and AI agree',sma_signal:'BUY',ai_recommendation:'BUY',validation_status:'accepted',combined_decision:'BUY'}, {...initial,step:3,title:'Later quote fills the order',sma_signal:'BUY',ai_recommendation:'BUY',validation_status:'accepted',combined_decision:'BUY',action:'executed',quantity:16,execution_price:'125',account:{cash:'8000',equity:'10000',realized_pl:'0',unrealized_pl:'0',positions:[{symbol:'AAPL',quantity:16}]},orders:[{id:1}],fills:[fill]}]}
}
function setup(){wrapper=mount(AITradingDemo,{global:{stubs:{MarketChart:true}}})}
async function start(){await wrapper.get('[aria-label="Run bot demo"]').trigger('click');await flushPromises()}
beforeEach(()=>{vi.useFakeTimers({toFake:['setTimeout','clearTimeout']});vi.stubGlobal('fetch',vi.fn(async()=>({ok:true,json:async()=>example()})))})
afterEach(()=>{wrapper?.unmount();wrapper=undefined;vi.useRealTimers();vi.unstubAllGlobals()})

it('starts explicitly, labels provenance throughout, and calls only the isolated demo endpoint',async()=>{
 setup();expect(fetch).not.toHaveBeenCalled()
 await start()
 expect(fetch).toHaveBeenCalledTimes(1)
 expect(fetch.mock.calls[0][0]).toBe('/api/ai-strategy/demo')
 expect(fetch.mock.calls[0][1].method).toBe('POST')
 expect(wrapper.text()).toContain('SYNTHETIC PRICES · SCRIPTED AI REPLIES')
 expect(wrapper.text()).toContain('Separate $10,000 demo account')
 expect(wrapper.text()).toContain('live bot keeps its existing settings')
 const chart=wrapper.findComponent({name:'MarketChart'})
 expect(chart.props('symbol')).toBe('AAPL');expect(chart.props('context')).toBe('isolated-ai-demo')
 expect(chart.props('candles')[0].data_mode).toBe('simulated')
 await vi.advanceTimersByTimeAsync(4000)
 expect(wrapper.text()).toContain('Demo complete')
 expect(wrapper.text()).toContain('$8,000.00')
 expect(wrapper.text()).toContain('16 AAPL')
 expect(wrapper.text()).toContain('Fill #1')
 expect(wrapper.text()).toContain('SCRIPTED AI REPLIES')
 expect(chart.props('strategyFills')).toHaveLength(1)
 expect(fetch).toHaveBeenCalledTimes(1)
})

it('pauses, resumes and restarts saved animation without making new orders or requests',async()=>{
 setup();await start();await vi.advanceTimersByTimeAsync(2000)
 expect(wrapper.text()).toContain('SMA and AI agree')
 await wrapper.get('[aria-label="Pause or resume bot demo"]').trigger('click')
 await vi.advanceTimersByTimeAsync(10000)
 expect(wrapper.text()).toContain('Paused · Step 2 of 3')
 await wrapper.get('[aria-label="Pause or resume bot demo"]').trigger('click')
 await vi.advanceTimersByTimeAsync(2000)
 expect(wrapper.text()).toContain('Demo complete')
 await wrapper.get('[aria-label="Restart bot demo"]').trigger('click')
 expect(wrapper.text()).toContain('Warmup candles')
 expect(wrapper.text()).toContain('Playing · Step 1 of 3')
 expect(fetch).toHaveBeenCalledTimes(1)
 await wrapper.get('[aria-label="Close bot demo"]').trigger('click')
 expect(vi.getTimerCount()).toBe(0)
 expect(wrapper.find('[aria-label="Run bot demo"]').exists()).toBe(true)
})

it('cancels loading and ignores a late response after closing',async()=>{
 let resolve
 fetch.mockImplementation(()=>new Promise(r=>{resolve=r}))
 setup();await wrapper.get('[aria-label="Run bot demo"]').trigger('click')
 expect(wrapper.text()).toContain('Preparing the isolated')
 const signal=fetch.mock.calls[0][1].signal
 await wrapper.get('[aria-label="Close bot demo"]').trigger('click')
 expect(signal.aborted).toBe(true)
 resolve({ok:true,json:async()=>example()});await flushPromises()
 expect(wrapper.find('[aria-label="Isolated AI trading demonstration"]').exists()).toBe(false)
 expect(vi.getTimerCount()).toBe(0)
})

it('shows backend failures and rejects incorrectly labeled demo results',async()=>{
 fetch.mockResolvedValueOnce({ok:false})
 setup();await start()
 expect(wrapper.get('[role="alert"]').text()).toContain('Demo unavailable')
 fetch.mockResolvedValueOnce({ok:true,json:async()=>({...example(),market_data:'live'})})
 await wrapper.get('[role="alert"] button').trigger('click');await flushPromises()
 expect(wrapper.get('[role="alert"]').text()).toContain('Demo response was invalid')
 expect(wrapper.findComponent({name:'MarketChart'}).exists()).toBe(false)
 expect(fetch.mock.calls.every(([url])=>url==='/api/ai-strategy/demo')).toBe(true)
})

it('releases playback timers on unmount',async()=>{
 setup();await start();expect(vi.getTimerCount()).toBe(1)
 wrapper.unmount();wrapper=undefined
 expect(vi.getTimerCount()).toBe(0)
})
