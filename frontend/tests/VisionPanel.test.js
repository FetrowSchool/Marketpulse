import {mount,flushPromises} from '@vue/test-utils'
import {it,expect,vi,afterEach} from 'vitest'
import VisionPanel from '../src/components/VisionPanel.vue'
import {captureChartImage} from '../src/services/chartScreenshot.js'

let wrapper
const providerStatus={configured:true,provider:'mock',model:'test-model',timeout_seconds:1}
const imageResult={status:'complete',interpretation:'Visible rising candles',provider:'mock',model:'vision',error:null}
const accepted={policy:'advisory',recommendation_origin:'model',trading_eligible:false,warnings:[],symbol:'AAPL',interval:'1m',status:'accepted',decision:'BUY',explanation:'Mocked recommendation from stored data',requested_at:'2026-12-02T19:00:04Z',action:'NO_ACTION',execution_enabled:false,context:{market:{data_source:'yahoo_finance',data_mode:'delayed',price:100,source_timestamp:'2026-12-02T19:00:03Z'},source_age_seconds:1,feed:{state:'real_time_unverified'},indicators:{sma20:101,sma50:100.4}}}
const fallback=reason=>({...accepted,status:'rejected',decision:'HOLD',recommendation_origin:'application_fallback',reason,explanation:'No AI recommendation is available; HOLD is the application fallback.'})
function shot(mode='live',symbol='AAPL',interval='1m'){
 return {image:'data:image/png;base64,actual',metadata:{symbol,interval,mode,captured_at:'2026-12-02T19:00:00Z'}}
}
const response=data=>({ok:true,json:async()=>data})
function deferred(){let resolve;const promise=new Promise(r=>{resolve=r});return {promise,resolve}}
async function setup({capture=vi.fn(()=>shot()),selection='AAPL:1m:live',vision=imageResult,decision=accepted,textStatus=providerStatus,visionStatus=providerStatus}={}){
 vi.stubGlobal('fetch',vi.fn(async url=>{
  if(url==='/api/ai/vision/status')return response(visionStatus)
  if(url==='/api/ai/status')return response(textStatus)
  if(url==='/api/ai/vision')return response(vision)
  if(url==='/api/ai/decision')return response(decision)
  throw Error('Unexpected endpoint '+url)
 }))
 wrapper=mount(VisionPanel,{props:{capture,selection}})
 await flushPromises()
 return capture
}
const posts=()=>fetch.mock.calls.filter(([,options])=>options?.method==='POST')
async function analyze(){await wrapper.get('button').trigger('click');await flushPromises()}
afterEach(()=>{wrapper?.unmount();wrapper=undefined;vi.restoreAllMocks();vi.unstubAllGlobals();vi.useRealTimers()})

it('uses actual canvas screenshot pixels and visible range with labels',()=>{
 const context={fillRect:vi.fn(),fillText:vi.fn(),drawImage:vi.fn()}
 vi.spyOn(HTMLCanvasElement.prototype,'getContext').mockReturnValue(context)
 vi.spyOn(HTMLCanvasElement.prototype,'toDataURL').mockReturnValue('data:image/png;base64,actual')
 const source={width:1200,height:600}
 const result=captureChartImage({canvas:source,range:{from:100,to:200}},{symbol:'AAPL',interval:'1m',mode:'replay',source:'yahoo_finance',feed_status:'recorded',labels:'SMA hidden'})
 expect(context.drawImage).toHaveBeenCalledWith(source,0,96,1200,600)
 expect(result.metadata.range_start).toBe(new Date(100000).toISOString())
 expect(result.image).toBe('data:image/png;base64,actual')
 expect(context.fillText.mock.calls[0][0]).toContain('REPLAY')
})

it('combines both stages after one explicit click and separates capture from backend snapshot',async()=>{
 const capture=await setup()
 expect(posts()).toHaveLength(0)
 await analyze()
 expect(capture).toHaveBeenCalledOnce()
 expect(posts().map(([url])=>url)).toEqual(['/api/ai/vision','/api/ai/decision'])
 expect(JSON.parse(posts()[0][1].body)).toEqual(shot())
 const body=JSON.parse(posts()[1][1].body)
 expect(body).toEqual({request_id:expect.any(String),symbol:'AAPL',interval:'1m',mode:'live',policy:'advisory'})
 expect(Object.keys(body)).not.toContain('interpretation')
 expect(wrapper.get('img').attributes('src')).toBe(shot().image)
 expect(wrapper.text()).toContain('Chart Analysis & Decision')
 expect(wrapper.text()).toContain('Visible rising candles')
 expect(wrapper.text()).toContain('BUY')
 expect(wrapper.text()).toContain('Response checks: accepted')
 expect(wrapper.text()).toContain('no simulated trade executed')
 expect(wrapper.text()).toContain('latest saved backend data after image analysis')
 expect(wrapper.text()).toContain('2026-12-02T19:00:00Z')
 expect(wrapper.text()).toContain('2026-12-02T19:00:03Z')
 expect(wrapper.text()).toContain('2026-12-02T19:00:04Z')
 await wrapper.setProps({selection:'MSFT:1m:live'})
 expect(wrapper.find('img').exists()).toBe(false)
 expect(wrapper.find('[aria-label="AI recommendation result"]').exists()).toBe(false)
})

it.each(['BUY','SELL','HOLD'])('renders a validated %s recommendation without a trading request',async decision=>{
 await setup({decision:{...accepted,decision}})
 await analyze()
 expect(wrapper.get('.decision-heading strong').text()).toBe(decision)
 expect(posts().every(([url])=>['/api/ai/vision','/api/ai/decision'].includes(url))).toBe(true)
})

it('waits for successful image analysis before requesting the decision',async()=>{
 await setup()
 const pending=deferred(),original=fetch.getMockImplementation()
 fetch.mockImplementation((url,...args)=>url==='/api/ai/vision'?pending.promise:original(url,...args))
 await analyze()
 expect(wrapper.get('[role="status"]').text()).toContain('Step 1 of 2')
 expect(posts().map(([url])=>url)).toEqual(['/api/ai/vision'])
 pending.resolve(response(imageResult));await flushPromises()
 expect(posts().map(([url])=>url)).toEqual(['/api/ai/vision','/api/ai/decision'])
})

it.each([
 {status:'failed',interpretation:null,error:'provider_timeout'},
 {status:'complete',interpretation:'',error:null},
 {status:'complete',interpretation:'Some text',error:'provider_unavailable'},
 {status:'failed',interpretation:'Partial answer',error:null},
])('does not request a decision after incomplete or failed vision: %j',async vision=>{
 await setup({vision});await analyze()
 expect(posts().map(([url])=>url)).toEqual(['/api/ai/vision'])
 expect(wrapper.find('[role="alert"]').exists()).toBe(true)
 expect(wrapper.find('[aria-label="AI recommendation result"]').exists()).toBe(false)
})

it.each(['recorded','simulated'])('keeps image analysis available for %s without using unrelated backend data',async mode=>{
 await setup({capture:()=>shot(mode),selection:mode==='replay'?'AAPL:1m:replay':'AAPL:1m:live'})
 await analyze()
 expect(wrapper.text()).toContain('Visible rising candles')
 expect(wrapper.text()).toContain('Recorded or simulated chart capture')
 expect(wrapper.get('.decision-heading strong').text()).toBe('HOLD')
 expect(posts()).toHaveLength(1)
})

it('requests an honest backend HOLD fallback even when the decision provider is not configured',async()=>{
 await setup({textStatus:{configured:false},decision:fallback('provider_not_configured')})
 await analyze()
 expect(posts()).toHaveLength(2)
 expect(wrapper.text()).toContain('Application fallback · no AI recommendation')
 expect(wrapper.text()).toContain('provider not configured')
 expect(wrapper.get('.decision-heading strong').text()).toBe('HOLD')
 expect(wrapper.text()).toContain('Visible rising candles')
 expect(wrapper.get('.decision-result button').element.disabled).toBe(false)
})

it('shows an advisory decision with stale input warnings instead of blocking it',async()=>{
 await setup({decision:{...accepted,warnings:['stale_indicators','stale_or_delayed_market_data','feed_unavailable']}})
 await analyze()
 expect(wrapper.get('.decision-heading strong').text()).toBe('BUY')
 expect(wrapper.text()).toContain('AI recommendation · advisory snapshot')
 expect(wrapper.get('[aria-label="Advisory context warnings"]').text()).toContain('stale indicators')
 expect(wrapper.text()).toContain('stale or delayed market data')
 expect(wrapper.text()).toContain('feed unavailable')
 expect(wrapper.text()).toContain('Visible rising candles')
 expect(wrapper.find('.decision-result button').exists()).toBe(false)
})

it('retries an uncertain decision with the same identity without reanalyzing the image',async()=>{
 await setup()
 const original=fetch.getMockImplementation()
 let calls=0
 fetch.mockImplementation((url,...args)=>{
  if(url==='/api/ai/decision'&&++calls===1)return Promise.reject(Error('Connection interrupted'))
  return original(url,...args)
 })
 await analyze()
 expect(wrapper.text()).toContain('Connection interrupted')
 const id=JSON.parse(posts()[1][1].body).request_id
 await wrapper.get('.decision-result button').trigger('click');await flushPromises()
 expect(posts().map(([url])=>url)).toEqual(['/api/ai/vision','/api/ai/decision','/api/ai/decision'])
 expect(JSON.parse(posts()[2][1].body).request_id).toBe(id)
 expect(wrapper.get('.decision-heading strong').text()).toBe('BUY')
})

it.each(['provider_timeout','provider_unavailable','provider_incomplete_response','provider_rate_limited'])('offers an explicit fresh decision after %s without repeating vision',async reason=>{
 const capture=await setup({decision:fallback(reason)})
 await analyze()
 expect(posts()).toHaveLength(2) // Terminal failures never retry automatically.
 const oldId=JSON.parse(posts()[1][1].body).request_id
 expect(wrapper.get('.decision-heading strong').text()).toBe('HOLD')
 expect(wrapper.get('.decision-result button').text()).toBe('Try decision again')
 if(reason==='provider_timeout')expect(wrapper.text()).toContain('did not finish within the 1s request limit. No valid decision was returned.')
 const pending=deferred(),original=fetch.getMockImplementation()
 fetch.mockImplementation((url,...args)=>url==='/api/ai/decision'?pending.promise:original(url,...args))
 await wrapper.get('.decision-result button').trigger('click');await flushPromises()
 const newId=JSON.parse(posts()[2][1].body).request_id
 expect(newId).not.toBe(oldId)
 expect(wrapper.text()).not.toContain('Response checks: rejected')
 expect(wrapper.text()).toContain('Provider deadline: 1s')
 expect(wrapper.find('.decision-result button').exists()).toBe(false)
 expect(wrapper.get('img').attributes('src')).toBe(shot().image)
 expect(wrapper.text()).toContain('Visible rising candles')
 pending.resolve(response(accepted));await flushPromises()
 expect(capture).toHaveBeenCalledOnce()
 expect(posts().map(([url])=>url)).toEqual(['/api/ai/vision','/api/ai/decision','/api/ai/decision'])
 expect(wrapper.get('.decision-heading strong').text()).toBe('BUY')
})

it('keeps the fresh-attempt key when its delivery becomes uncertain',async()=>{
 await setup({decision:fallback('provider_timeout')})
 await analyze()
 const oldId=JSON.parse(posts()[1][1].body).request_id,original=fetch.getMockImplementation()
 fetch.mockImplementation((url,...args)=>url==='/api/ai/decision'?Promise.reject(Error('Connection interrupted')):original(url,...args))
 await wrapper.get('.decision-result button').trigger('click');await flushPromises()
 const newId=JSON.parse(posts()[2][1].body).request_id
 expect(newId).not.toBe(oldId)
 expect(wrapper.get('.decision-result button').text()).toBe('Retry decision')
 fetch.mockImplementation((url,...args)=>url==='/api/ai/decision'?Promise.resolve(response(accepted)):original(url,...args))
 await wrapper.get('.decision-result button').trigger('click');await flushPromises()
 expect(JSON.parse(posts()[3][1].body).request_id).toBe(newId)
 expect(posts().filter(([url])=>url==='/api/ai/vision')).toHaveLength(1)
 expect(wrapper.get('.decision-heading strong').text()).toBe('BUY')
})

it('retains request identity for a pending result that has no selection metadata',async()=>{
 await setup({decision:{status:'pending',decision:null,reason:'request_pending_or_interrupted'}})
 await analyze()
 expect(wrapper.text()).toContain('Response checks: pending')
 const id=JSON.parse(posts()[1][1].body).request_id
 await wrapper.get('.decision-result button').trigger('click');await flushPromises()
 expect(JSON.parse(posts()[2][1].body).request_id).toBe(id)
 expect(posts().filter(([url])=>url==='/api/ai/vision')).toHaveLength(1)
})

it.each([{...accepted,symbol:'MSFT'},{...accepted,interval:'5m'},{...accepted,decision:'PURCHASE'},{status:'accepted',decision:'BUY'}])('does not display a mismatched or invalid accepted result: %j',async decision=>{
 await setup({decision});await analyze()
 expect(wrapper.get('.decision-heading strong').text()).toBe('HOLD')
 expect(wrapper.find('[role="alert"]').exists()).toBe(true)
})

it('does not send requests when capture fails or contradicts the selection',async()=>{
 await setup({capture:()=>{throw Error('No loaded chart')}})
 await analyze()
 expect(wrapper.text()).toContain('No loaded chart');expect(posts()).toHaveLength(0)
 await wrapper.setProps({capture:()=>shot('live','MSFT')})
 await analyze()
 expect(wrapper.text()).toContain('Captured chart does not match')
 expect(posts()).toHaveLength(0)
})

it('aborts a previous selection and ignores its late image response',async()=>{
 await setup()
 const pending=deferred(),original=fetch.getMockImplementation()
 fetch.mockImplementation((url,...args)=>url==='/api/ai/vision'?pending.promise:original(url,...args))
 await analyze()
 const signal=posts()[0][1].signal
 await wrapper.setProps({selection:'MSFT:5m:live',capture:()=>shot('live','MSFT','5m')})
 expect(signal.aborted).toBe(true)
 pending.resolve(response(imageResult));await flushPromises()
 expect(posts()).toHaveLength(1)
 expect(wrapper.find('img').exists()).toBe(false)
 expect(wrapper.find('[aria-label="Vision interpretation"]').exists()).toBe(false)
})

it('aborts and ignores a pending decision after switching symbols',async()=>{
 await setup()
 const pending=deferred(),original=fetch.getMockImplementation()
 fetch.mockImplementation((url,...args)=>url==='/api/ai/decision'?pending.promise:original(url,...args))
 await analyze()
 expect(wrapper.get('[role="status"]').text()).toContain('Step 2 of 2')
 const signal=posts()[1][1].signal
 await wrapper.setProps({selection:'MSFT:1m:live'})
 expect(signal.aborted).toBe(true)
 pending.resolve(response(accepted));await flushPromises()
 expect(wrapper.find('[aria-label="AI recommendation result"]').exists()).toBe(false)
})

it('cleans up an in-flight vision request on unmount and never starts a decision',async()=>{
 vi.useFakeTimers({toFake:['setTimeout','clearTimeout']})
 await setup()
 const pending=deferred(),original=fetch.getMockImplementation()
 fetch.mockImplementation((url,...args)=>url==='/api/ai/vision'?pending.promise:original(url,...args))
 await analyze()
 const signal=posts()[0][1].signal
 wrapper.unmount();wrapper=undefined
 await vi.advanceTimersByTimeAsync(0) // jsdom dispatches the details toggle separately.
 expect(signal.aborted).toBe(true);expect(vi.getTimerCount()).toBe(0)
 pending.resolve(response(imageResult));await flushPromises()
 expect(posts()).toHaveLength(1)
})

it('times out a decision and retries its identity without an extra image request',async()=>{
 vi.useFakeTimers({toFake:['setTimeout','clearTimeout']})
 await setup()
 const original=fetch.getMockImplementation()
 fetch.mockImplementation((url,options)=>url==='/api/ai/decision'?new Promise((resolve,reject)=>{
  options.signal.addEventListener('abort',()=>reject(Object.assign(Error('aborted'),{name:'AbortError'})),{once:true})
 }):original(url,options))
 await analyze()
 const id=JSON.parse(posts()[1][1].body).request_id
 await vi.advanceTimersByTimeAsync(16000);await flushPromises()
 expect(wrapper.text()).toContain('Decision interrupted')
 expect(vi.getTimerCount()).toBe(0)
 fetch.mockImplementation(original)
 await wrapper.get('.decision-result button').trigger('click');await flushPromises()
 expect(JSON.parse(posts()[2][1].body).request_id).toBe(id)
 expect(posts().filter(([url])=>url==='/api/ai/vision')).toHaveLength(1)
})

it('retains an unavailable provider status without issuing any automatic request',async()=>{
 await setup({visionStatus:{configured:false},textStatus:{configured:false}})
 expect(wrapper.get('button').element.disabled).toBe(true)
 expect(wrapper.text()).toContain('Unavailable or not configured')
 expect(posts()).toHaveLength(0)
})

it('keeps vision available when decision status times out and cleans status requests on unmount',async()=>{
 vi.useFakeTimers({toFake:['setTimeout','clearTimeout']})
 let decisionSignal
 vi.stubGlobal('fetch',vi.fn(async(url,options)=>{
  if(url==='/api/ai/status')return new Promise((resolve,reject)=>{
   decisionSignal=options.signal
   options.signal.addEventListener('abort',()=>reject(Object.assign(Error('aborted'),{name:'AbortError'})),{once:true})
  })
  return response(url.endsWith('/status')?providerStatus:url==='/api/ai/vision'?imageResult:accepted)
 }))
 wrapper=mount(VisionPanel,{props:{capture:()=>shot(),selection:'AAPL:1m:live'}});await flushPromises()
 expect(wrapper.get('button').element.disabled).toBe(false)
 await vi.advanceTimersByTimeAsync(10000);await flushPromises()
 expect(decisionSignal.aborted).toBe(true)
 await analyze()
 expect(wrapper.text()).toContain('Visible rising candles')
 expect(wrapper.get('.decision-heading strong').text()).toBe('BUY')
 expect(posts()).toHaveLength(2)
 await wrapper.findAll('button').find(button=>button.text()==='Refresh provider status').trigger('click');await flushPromises()
 const pending=decisionSignal
 wrapper.unmount();wrapper=undefined
 expect(pending.aborted).toBe(true)
 await vi.advanceTimersByTimeAsync(0);await flushPromises()
 expect(vi.getTimerCount()).toBe(0)
})

it.each([false,true])('waits for bounded decision status and respects a selection change while waiting: %s',async changeSelection=>{
 const pending=deferred()
 vi.stubGlobal('fetch',vi.fn(async url=>{
  if(url==='/api/ai/status')return pending.promise
  if(url==='/api/ai/vision/status')return response(providerStatus)
  return response(url==='/api/ai/vision'?imageResult:accepted)
 }))
 wrapper=mount(VisionPanel,{props:{capture:()=>shot(),selection:'AAPL:1m:live'}});await flushPromises()
 await analyze()
 expect(posts().map(([url])=>url)).toEqual(['/api/ai/vision'])
 expect(wrapper.text()).toContain('Visible rising candles')
 if(changeSelection)await wrapper.setProps({selection:'MSFT:1m:live'})
 pending.resolve(response(providerStatus));await flushPromises()
 expect(posts().filter(([url])=>url==='/api/ai/decision')).toHaveLength(changeSelection?0:1)
 if(changeSelection)expect(wrapper.find('[aria-label="AI recommendation result"]').exists()).toBe(false)
 else expect(wrapper.get('.decision-heading strong').text()).toBe('BUY')
})

it('requests replay advice with explicit saved-state limitations and no live mode request',async()=>{
 await setup({capture:()=>shot('replay'),selection:'AAPL:1m:replay',decision:{...accepted,warnings:['replay_saved_snapshot_not_cursor']}})
 await analyze()
 expect(JSON.parse(posts()[1][1].body)).toMatchObject({mode:'replay',policy:'advisory'})
 expect(wrapper.get('.decision-heading strong').text()).toBe('BUY')
 expect(wrapper.text()).toContain('In Replay, the recommendation uses saved backend data, not the playback cursor')
 expect(wrapper.text()).toContain('replay saved snapshot not cursor')
})

it('keeps missing indicator values unavailable alongside a model advisory decision',async()=>{
 await setup({decision:{...accepted,decision:'HOLD',warnings:['missing_indicators'],context:{...accepted.context,indicators:{sma20:null,sma50:null}}}})
 await analyze()
 expect(wrapper.get('.decision-heading strong').text()).toBe('HOLD')
 expect(wrapper.text()).toContain('AI recommendation · advisory snapshot')
 expect(wrapper.text()).toContain('missing indicators')
 expect(wrapper.text()).toContain('Unavailable / Unavailable')
 expect(wrapper.text()).not.toContain('Application fallback · no AI recommendation')
})

it('labels an uncertain network result as application HOLD rather than a model decision',async()=>{
 await setup()
 const original=fetch.getMockImplementation()
 fetch.mockImplementation((url,...args)=>url==='/api/ai/decision'?Promise.reject(Error('Connection interrupted')):original(url,...args))
 await analyze()
 expect(wrapper.get('.decision-heading strong').text()).toBe('HOLD')
 expect(wrapper.text()).toContain('Application fallback · no AI recommendation')
 expect(wrapper.text()).toContain("HOLD is the application's default")
 expect(wrapper.text()).not.toContain('AI recommendation · advisory snapshot')
 expect(wrapper.get('.decision-result button').text()).toBe('Retry decision')
})

it.each([
 {...accepted,policy:'strict'},
 {...accepted,trading_eligible:true},
 {...accepted,execution_enabled:true},
 {...accepted,recommendation_origin:'application_fallback'},
 {...fallback('provider_timeout'),decision:'BUY'},
 {...accepted,warnings:'stale'},
])('does not present invalid advisory metadata as an AI recommendation: %j',async decision=>{
 await setup({decision});await analyze()
 expect(wrapper.get('.decision-heading strong').text()).toBe('HOLD')
 expect(wrapper.text()).toContain('Application fallback · no AI recommendation')
 expect(wrapper.find('[role="alert"]').exists()).toBe(true)
 expect(wrapper.text()).not.toContain('AI recommendation · advisory snapshot')
})
