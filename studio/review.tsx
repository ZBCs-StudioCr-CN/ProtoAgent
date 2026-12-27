import React, {useEffect, useMemo, useRef, useState} from "react";
import {createRoot} from "react-dom/client";
import {Prototype, type Atom, type Screens} from "../engine/Prototype.tsx";
import {Present} from "./present.tsx";
import "./review.css";

// esbuild removes the inactive view, including the editing and feedback code.
declare const PROTO_PRESENT:boolean;
type Item = Atom & {field?:number};
type Project = Omit<Screens,"pages"> & {
  pages:Record<string,Item[]>; order:string[]; name:string;
  revision:string; titles:Record<string,string>;
};
type Change = {page:string;node:string;before:string;after:string};
type Note = {page:string;node?:string;body:string};
async function loadProject():Promise<{source:Project;assets:Record<string,string>}> {
  const data=document.getElementById("project")!;
  const bytes=Uint8Array.from(atob(data.textContent!),c=>c.charCodeAt(0));
  data.remove();
  const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
  return new Response(stream).json();
}
const {source,assets}=await loadProject().catch(error=>{
  document.getElementById("root")!.textContent="无法读取文件。请使用新版浏览器打开完整的 HTML 文件。";
  throw error;
});
const users = new Map<number,{pages:Set<string>;count:number}>();
if (!PROTO_PRESENT) {
  document.title = source.name+" · ProtoAgent 评审";
  for (const p of source.order) for (const a of source.pages[p]) {
    if (a.field===undefined) continue;
    const usage=users.get(a.field) ?? {pages:new Set<string>(),count:0};
    usage.pages.add(p);
    usage.count++;
    users.set(a.field,usage);
  }
}

function Stage({children,zoom}:{children:React.ReactNode;zoom:boolean}) {
  const box=useRef<HTMLDivElement>(null);
  const [fit,setFit]=useState(1);
  const scale=zoom?1:fit;
  useEffect(()=>{
    const obs=new ResizeObserver(([e])=>{
      setFit(Math.min(e.contentRect.width/source.width,e.contentRect.height/source.height,1));
    });
    obs.observe(box.current!);
    return ()=>obs.disconnect();
  },[]);
  return <div className="stage" ref={box}>
    <div className="frame" style={{width:source.width*scale,height:source.height*scale}}>
      <div style={{transform:"scale("+scale+")",transformOrigin:"0 0"}}>{children}</div>
    </div>
  </div>;
}

function Review(){
  const [page,setPage]=useState(source.start);
  const [editing,setMode]=useState(false);
  const [zoom,setZoom]=useState(false);
  const [selected,select]=useState<Item>();
  const [edits,setEdits]=useState(new Map<number,Change>());
  const [notes,setNotes]=useState<Note[]>([]);
  const [message,setMessage]=useState("");
  const [draft,setDraft]=useState("");
  const [original,compare]=useState(false);
  const [drafts,setDrafts]=useState<Record<string,string>>({});
  const note=Object.hasOwn(drafts,page) ? drafts[page] : "";
  const setNote=(value:string)=>setDrafts(prev=>({...prev,[page]:value}));
  const index=source.order.indexOf(page);
  const count=edits.size+notes.length;
  const field=selected?.field;
  const usage=field===undefined ? undefined : users.get(field);
  const refs=Array.from(usage?.pages ?? []);
  const invalid=!draft.trim() || /^[=$~]/.test(draft) || /[\r\n\u2028\u2029]/.test(draft);
  const active=useMemo(()=>{
    if (!edits.size || original) return source;
    const nodes=source.pages[page].map(a=>{
      const change=a.field===undefined ? undefined : edits.get(a.field);
      return change ? {...a,label:change.after} : a;
    });
    return {...source,pages:{...source.pages,[page]:nodes}};
  },[page,edits,original]);
  function go(key:string){
    setPage(key);select(undefined);setMessage("");compare(false);
  }
  function pick(item:Item){
    if(item.field===undefined) return;
    select(item);compare(false);setMessage("");
    setDraft(edits.get(item.field)?.after ?? item.label);
  }
  function save(){
    if(!selected || field===undefined || invalid) return;
    const next=new Map(edits);
    if(draft===selected.label) next.delete(field);
    else next.set(field,{page,node:selected.id,before:selected.label,after:draft});
    setEdits(next);select(undefined);compare(false);
  }
  function download(){
    const value={kind:"protoagent.review/1",revision:source.revision,changes:[...edits.values()],notes};
    const link=document.createElement("a");
    link.href=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:"application/json"}));
    link.download="review-"+source.revision+".json";
    link.click();setTimeout(()=>URL.revokeObjectURL(link.href),5000);
  }
  const mode = (value:boolean)=>{setMode(value);select(undefined);compare(false);setMessage("");};
  // Typing a draft or adding a note must not redraw every widget on the page.
  const board=useMemo(()=>(
    <Prototype model={active} page={page} iconData={assets} onNavigate={go}
      onAction={a=>{if(!a.target)setMessage("此操作需要连接业务服务。");}}
      render={!editing ? undefined : (_,a,view)=>{
        const item=a as Item;
        if(item.field===undefined || original) return <span inert>{view}</span>;
        return <><span inert>{view}</span><button className="target" aria-pressed={selected?.id===item.id}
          data-edited={edits.has(item.field)} onClick={()=>pick(source.pages[page].find(n=>n.id===item.id)!)}
          style={{left:item.x,top:item.y,width:item.w,height:item.h}} aria-label={"修改 "+item.label}/></>;
      }}/>
  ),[active,page,editing,original,selected,edits]);
  return <>
    <header>
      <div className="brand"><svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true">
        <rect width="26" height="26" rx="6" fill="#253b35"/>
        <path d="M7 19V7h7a4 4 0 0 1 0 8h-3V11h3" fill="none" stroke="#fff" strokeWidth="2.3"/>
      </svg>ProtoAgent</div>
      <strong className="name">{source.name}</strong>
      <div className="switch">{["演示","评审"].map((v,i)=>
        <button key={v} aria-pressed={editing===!!i} onClick={()=>mode(!!i)}>{v}</button>)}</div>
      <button className="primary download" onClick={download} disabled={!count}>导出反馈{count ? " · "+count : ""}</button>
    </header>
    <main className={editing?"editing":""}>
      <section className="desk">
        <Stage zoom={zoom}>{board}</Stage>
        <footer>
          <button aria-label="上一页" disabled={!index} onClick={()=>go(source.order[index-1])}>‹</button>
          <select aria-label="切换页面" value={page} onChange={e=>go(e.target.value)}>
            {source.order.map((k,i)=><option key={k} value={k}>{i+1} / {source.order.length}　{source.titles[k]}</option>)}
          </select>
          <button aria-label="下一页" disabled={index===source.order.length-1} onClick={()=>go(source.order[index+1])}>›</button>
          <button onClick={()=>setZoom(!zoom)} title="切换画板缩放">{zoom?"适应窗口":"原尺寸"}</button>
          {editing && edits.size>0 && <button onClick={()=>compare(!original)}>{original?"看修改稿":"对照原稿"}</button>}
          <span role="status">{message}</span>
        </footer>
      </section>
      {editing && <aside>
        <h2>评审意见</h2>
        <p className="muted">{source.titles[page]}</p>
        {selected ? <section className="editor">
          <h3>修改文字</h3>
          <p className="before">{selected.label}</p>
          <input aria-label="修改后的文字" autoFocus maxLength={800} value={draft} onChange={e=>setDraft(e.target.value)}/>
          {invalid && <p role="alert">请填写单行文字，开头不能使用 $、~ 或 =。</p>}
          <p className="scope">{usage && usage.count>1
            ? "共享文字 · 影响 "+refs.length+" 页，共 "+usage.count+" 处"
            : "仅修改这一处"}</p>
          {refs.length>1 && <details><summary>查看受影响页面</summary>{refs.map(k=><p key={k}>{source.titles[k]}</p>)}</details>}
          <div className="actions"><button onClick={()=>select(undefined)}>取消</button>
          <button className="primary" disabled={invalid || (!edits.has(field!) && (edits.size>=250 || draft===selected.label))} onClick={save}>{edits.has(field!) && draft===selected.label?"撤销修改":"加入反馈"}</button></div>
        </section> : <p className="hint">{original?"正在显示原稿。切回修改稿即可编辑。":"点选画板上的文字提出修改，或给当前页面留言。"}</p>}
        <section>
          <h3>页面留言</h3>
          <textarea value={note} onChange={e=>setNote(e.target.value)} aria-label="页面留言" placeholder="记录需要调整的地方…" rows={3} maxLength={1500}/>
          <div className="actions"><button disabled={!note.trim() || notes.length>=250} onClick={()=>{
            setNotes([...notes,{page,body:note.trim()}]);setNote("");
          }}>添加留言</button></div>
        </section>
        <section><h3>待交付 · {count}</h3>
          {[...edits].map(([id,c])=><article key={id}>
            <button onClick={()=>{go(c.page);pick(source.pages[c.page].find(n=>n.id===c.node)!);}}>{source.titles[c.page]}</button>
            <button onClick={()=>{const next=new Map(edits);next.delete(id);setEdits(next);select(undefined);compare(false);}}>撤销</button>
            <p><del>{c.before}</del> → {c.after}</p>
          </article>)}
          {notes.map((n,i)=><article key={i}>
            <button onClick={()=>go(n.page)}>{source.titles[n.page]}</button>
            <button onClick={()=>setNotes(notes.filter((_,j)=>i!==j))}>移除</button>
            <p>{n.body}</p>
          </article>)}
          <p className="muted">关闭前请导出反馈。原工程将保留原样。</p>
        </section>
      </aside>}
    </main>
  </>;
}
createRoot(document.getElementById("root")!).render(
  PROTO_PRESENT ? <Present source={source} assets={assets}/> : <Review/>
);
