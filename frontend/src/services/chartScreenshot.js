// Capture rendered pixels and axes, then add labels that live outside the chart canvas.
export function captureChartImage({canvas,range},metadata){
 if(!canvas?.width||!canvas?.height)throw Error('Chart screenshot unavailable.')
 const image=document.createElement('canvas')
 const scale=Math.min(1,2048/canvas.width,1800/canvas.height)
 image.width=Math.max(64,Math.round(canvas.width*scale));image.height=Math.round(canvas.height*scale)+96
 const ctx=image.getContext('2d');if(!ctx)throw Error('Chart image capture unavailable.')
 const captured_at=new Date().toISOString()
 const toISO=value=>typeof value==='number'?new Date(value*1000).toISOString():null
 const result={...metadata,captured_at,range_start:toISO(range?.from),range_end:toISO(range?.to)}
 ctx.fillStyle='#101923';ctx.fillRect(0,0,image.width,image.height)
 ctx.fillStyle='#e5edf7';ctx.font='bold 16px sans-serif'
 ctx.fillText(`MarketPulse · ${metadata.symbol} · ${metadata.interval} · ${metadata.mode.toUpperCase()}`,12,24,image.width-24)
 ctx.font='12px sans-serif'
 ctx.fillText(metadata.labels,12,46,image.width-24)
 ctx.fillText(`${metadata.source} · ${metadata.feed_status} · captured ${captured_at}`,12,66,image.width-24)
 ctx.fillText('AI visual interpretation only · not a verified trading signal',12,85,image.width-24)
 ctx.drawImage(canvas,0,96,image.width,image.height-96)
 const data=image.toDataURL('image/png')
 if(data.length>2800000)throw Error('Chart image is too large. Reduce the chart size and retry.')
 return {image:data,metadata:result}
}
