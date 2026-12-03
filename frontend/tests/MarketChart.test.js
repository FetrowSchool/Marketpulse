import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { candle } from './chartFixture.js'
const mocks = vi.hoisted(() => ({ apply: vi.fn(), fit: vi.fn(), remove: vi.fn(), capture:vi.fn(()=>({canvas:{}})), screenshot:vi.fn((shot,metadata)=>({image:'mock-image',metadata})) }))
vi.mock('../src/services/chartRenderer.js', () => ({ createChartRenderer: () => mocks }))
vi.mock('../src/services/chartScreenshot.js', () => ({captureChartImage:mocks.screenshot}))
import MarketChart from '../src/components/MarketChart.vue'
let wrapper
afterEach(() => { wrapper?.unmount(); vi.clearAllMocks() })
it.each([
 ['live',['simulated'],'simulated'],
 ['live',['recorded'],'recorded'],
 ['live',['delayed'],'live'],
 ['live',['live','simulated'],'simulated'],
 ['replay',['simulated'],'replay'],
])('captures %s workspace with %j provenance as %s', (workspace,modes,expected)=>{
 wrapper=mount(MarketChart,{props:{symbol:'AAPL',interval:'1m',candles:modes.map(data_mode=>candle({data_mode}))}})
 const host=wrapper.get('[data-testid="chart-canvas"]').element
 Object.defineProperties(host,{clientWidth:{value:1000},clientHeight:{value:600}})
 const shot=wrapper.vm.capture({mode:workspace,source:'yahoo_finance',feed_status:'unavailable'})
 expect(shot.metadata.mode).toBe(expected)
 expect(shot.metadata.labels).toContain(`Provenance: ${modes.join('/')}`)
 expect(shot.metadata.feed_status).toBe('unavailable')
 expect(mocks.capture).toHaveBeenCalledOnce()
})
describe('reusable chart component', () => {
  it('renders unavailable volume honestly and forwards revisions to the renderer', async () => {
    wrapper = mount(MarketChart, { props: { symbol: 'AAPL', interval: '1m', candles: [candle()] } })
    expect(wrapper.text()).toContain('Volume unavailable')
    expect(wrapper.find('a').attributes('href')).toBe('https://www.tradingview.com/')
    await wrapper.setProps({ candles: [candle({ id: 3, revision: 2, candle_complete: true })] })
    expect(mocks.apply).toHaveBeenLastCalledWith(expect.arrayContaining([expect.objectContaining({ revision: 2 })]), 'AAPL:1m', { loading: false })
    wrapper.unmount()
    expect(mocks.remove).toHaveBeenCalledOnce()
    wrapper = undefined
  })
  it('reports only reliable supplied volume and keeps an honest empty state', async () => {
    wrapper = mount(MarketChart, { props: { symbol: 'MSFT', interval: '5m', candles: [], loading: true } })
    expect(wrapper.text()).toContain('Loading saved candles')
    await wrapper.setProps({ loading: false })
    expect(wrapper.text()).toContain('No saved candles')
    await wrapper.setProps({ candles: [candle({ volume: 42, metadata: { volume_reliable: true } })] })
    expect(wrapper.text()).toContain('Only reliable interval volume')
  })
})

it('passes automatic zoom and follow settings to the renderer', async () => {
  mocks.focus=vi.fn()
  wrapper=mount(MarketChart,{props:{symbol:'AAPL',interval:'1m',candles:[candle()],visibleCandles:25,followLatest:true}})
  expect(mocks.focus).toHaveBeenLastCalledWith(25,true)
  await wrapper.setProps({visibleCandles:10,followLatest:false})
  expect(mocks.focus).toHaveBeenLastCalledWith(10,false)
  delete mocks.focus
})

it('forwards indicator snapshots and visibility changes without replacing price candles',async()=>{
  mocks.indicators=vi.fn()
  const points={points:[{sma20:100}],signals:[]}
  wrapper=mount(MarketChart,{props:{symbol:'AAPL',interval:'1m',candles:[candle()],indicators:points}})
  expect(mocks.indicators).toHaveBeenLastCalledWith(points,true,[],{showSignals:true,showFills:true})
  await wrapper.setProps({showIndicators:false})
  expect(mocks.indicators).toHaveBeenLastCalledWith(points,false,[],{showSignals:true,showFills:true})
  expect(mocks.apply).toHaveBeenCalled()
  delete mocks.indicators
})


it('shows selected confirmed signal details without inventing executions and clears scope changes',async()=>{
 const row=candle({candle_complete:true}),point={...row,signal:'BUY',signal_id:'confirmed-buy',confirmed:true,sma20:101,sma50:100.4}
 wrapper=mount(MarketChart,{props:{symbol:'AAPL',interval:'1m',candles:[row],indicators:{points:[point],signals:[point]}}})
 await wrapper.get('[aria-label="Select crossover signal"]').setValue('confirmed-buy')
 expect(wrapper.get('[data-testid="selected-signal-details"]').text()).toContain('101 / 100.4')
 expect(wrapper.get('[data-testid="selected-signal-details"]').text()).toContain('No matching execution')
 await wrapper.setProps({strategyFills:[{id:3,symbol:'AAPL',interval:'1m',side:'BUY',quantity:16,execution_price:'125',source_timestamp:'2026-01-06T15:01:01Z',signal_candle_open_timestamp:row.candle_open_timestamp,signal_direction:'BUY'}]})
 expect(wrapper.get('[data-testid="selected-signal-details"]').text()).toContain('Executed')
 expect(wrapper.get('[data-testid="selected-signal-details"]').text()).toContain('16 shares')
 await wrapper.setProps({symbol:'MSFT',candles:[]})
 expect(wrapper.find('[data-testid="selected-signal-details"]').exists()).toBe(false)
})
