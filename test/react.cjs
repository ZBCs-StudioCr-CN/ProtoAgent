// Usage: node test/react.cjs <dev folder>
const {JSDOM}=require("jsdom")
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const dir=path.resolve(process.argv[2])
const dom=new JSDOM('<div id="app"></div>',{url:'http://localhost'})
Object.assign(global,{window:dom.window,document:dom.window.document,HTMLElement:dom.window.HTMLElement,IS_REACT_ACT_ENVIRONMENT:true})
const React=require('react'),{act}=React,{createRoot}=require('react-dom/client')
const code=require('esbuild').transformSync(fs.readFileSync(path.join(dir,'Prototype.tsx'),'utf8'),{loader:'tsx',format:'cjs'}).code
const mod={exports:{}}
new Function('module','require',code)(mod,require)
const model=require(path.join(dir,'screens.json'))
const root=createRoot(document.querySelector('#app'))
const screen=()=>document.querySelector('[data-screen]').dataset.screen
let actions=0,clicks=0,deny=false
const mount=async (key,start)=>act(async()=>root.render(React.createElement(mod.exports.Prototype,{key,start,model,onAction:async a=>{assert(a.action);actions++;return !deny}})))
const node=(page,to)=>model.pages[page].find(a=>a.to===to)
const click=async (a)=>{assert(a);await act(async()=>document.querySelector('[data-widget="'+a.id+'"]').click());clicks++}
;(async()=>{
  for(const [name,flow] of Object.entries(model.flows)){
    await mount(name,flow[0])
    for(const dest of flow.slice(1)){
      await click(node(screen(),dest))
      assert.equal(screen(),dest,name)
    }
  }
  for (const [page,atoms] of Object.entries(model.pages)){
    await mount('test-'+page,page)
    assert.equal(document.querySelectorAll('[data-widget]').length,atoms.length)
  }
  const eventPage=Object.keys(model.pages).find(k=>model.pages[k].some(a=>a.event&&a.to&&a.to!==k))
  if(eventPage){
    await mount('error',eventPage);deny=true
    await click(model.pages[eventPage].find(a=>a.event&&a.to&&a.to!==eventPage))
    assert.equal(screen(),eventPage)
  }
  await act(async()=>root.unmount())
  console.log(JSON.stringify({pages:Object.keys(model.pages).length,flows:Object.keys(model.flows).length,actions,clicks,blockedAction:!!eventPage}))
})().catch(e=>{console.error(e);process.exitCode=1})
