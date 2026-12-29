import * as React from 'react'
export type Atom = {
  id:string; kind:'text'|'button'|'input'|'select'|'check'|'rect'|'icon'
  x:number; y:number; w:number; h:number; color:string; fill?:string; stroke?:string
  size:number; radius:number; bold:boolean; align:'left'|'center'|'right'
  label:string; icon?:string; to?:string; hint:string; bind?:string; event?:string
  options:string[]; checked:boolean; controlColor?:string; hintColor?:string
}
export type Screens = {
  version:1; width:number; height:number; start:string
  pages:Record<string, Atom[]>; events:Record<string,string>
}
type Values = Record<string, Record<string, boolean|string>>
export type Action = {page:string; widget:string; action:string; target?:string; values:Values}
type Props = {
  model:Screens; start?:string; page?:string; icons?:string
  iconData?:Record<string,string>
  onAction?:(a:Action)=>void|false|Promise<void|false>
  onNavigate?:(page:string)=>void
  render?:(page:string,node:Atom,view:React.ReactNode)=>React.ReactNode
}
export function Prototype({model, start, page:controlledPage, icons='./icons/', iconData, onAction, onNavigate, render}:Props){
  const [current,setPage]=React.useState(start??model.start)
  const page=controlledPage??current
  const [values,set]=React.useState<Values>({})
  const [error,setError]=React.useState('')
  const busy=React.useRef(false)
  if(!Object.hasOwn(model.pages,page))throw Error('Missing screen '+page)
  async function activate(a:Atom) {
    if (busy.current) return
    busy.current=true
    setError('')
    try {
      if(a.event && onAction){
        const ok=await onAction({page,widget:a.id,action:model.events[a.event],target:a.to,values})
        if(ok===false) return
      }
      if(a.to) {if(controlledPage===undefined)setPage(a.to);onNavigate?.(a.to)}
    } catch {setError('操作没有完成，请重试。')}
    finally{busy.current=false}
  }
  function draw(a:Atom){
    const act=Boolean(a.to||a.event), bind=a.bind||a.id
    const value=values[page]?.[bind]
    const write=(v:boolean|string)=>set(prev=>({...prev,[page]:{...prev[page],[bind]:v}}))
    const aria=a.label||a.hint||a.bind||a.icon||a.to||a.id
    const style:React.CSSProperties={position:'absolute',boxSizing:'border-box',margin:0,
      display:'flex',alignItems:'center',justifyContent:({left:'flex-start',right:'flex-end',center:'center'})[a.align],
      overflow:'hidden',whiteSpace:'nowrap',left:a.x,top:a.y,width:a.w,height:a.h,
      color:a.color,background:a.fill||'transparent',fontSize:a.size,
      fontWeight:a.bold?700:400,fontFamily:'inherit',lineHeight:1.25,
      border:a.stroke?'1px solid '+a.stroke:'none',borderRadius:a.radius,padding:0,
      cursor:act?'pointer':undefined}
    const props={style,'aria-label':aria,'data-widget':a.id}
    if(a.kind==='input') return <input {...props} style={{...style,paddingInline:10,'--pa-hint':a.hintColor??a.color} as React.CSSProperties} value={String(value??a.label)} placeholder={a.hint} onChange={e=>write(e.target.value)}/>
    if(a.kind==='select') return <select {...props} style={{...style,paddingInline:8}} value={String(value??a.options[0])} onChange={e=>write(e.target.value)}>{a.options.map(o=><option key={o}>{o}</option>)}</select>
    if(a.kind==='check') return <label {...props}><input type="checkbox" style={{margin:'0 8px 0 0',accentColor:a.controlColor??a.color}} checked={Boolean(value??a.checked)} onChange={e=>write(e.target.checked)}/>{a.label}</label>
    if(a.kind==='icon'){
      const mask='url("'+(iconData?.[a.icon!] ?? icons+a.icon+'.png')+'") center / contain no-repeat'
      Object.assign(style,{background:a.color,mask,WebkitMask:mask})
    }
    return act?<button type="button" {...props} onClick={()=>activate(a)}>{a.label}</button>:<div style={{...style,pointerEvents:'none'}} data-widget={a.id}>{a.label}</div>
  }
  return <div data-screen={page} style={{position:'relative',isolation:'isolate',fontFamily:'Microsoft YaHei, sans-serif',width:model.width,height:model.height,background:'#fff'}}>
    <style>{'[data-screen] input[data-widget]::placeholder{color:var(--pa-hint);opacity:1}'}</style>
    {model.pages[page].map(a=><React.Fragment key={page+'/'+a.id}>{render?render(page,a,draw(a)):draw(a)}</React.Fragment>)}
    {error && <div role="alert" style={{position:'absolute',bottom:16,left:24,background:'white',color:'#ac2d45',padding:10}}>{error}</div>}
  </div>
}
