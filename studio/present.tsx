import {useLayoutEffect, useRef, useState, useSyncExternalStore} from "react";
import {createRoot} from "react-dom/client";
import {Prototype, type Screens} from "../engine/Prototype.tsx";

type Project = Screens & {name:string; titles:Record<string,string>; portrait?:Screens};
const portrait=matchMedia("(orientation: portrait)");
function watchOrientation(update:()=>void) {
  portrait.addEventListener("change",update);
  return ()=>portrait.removeEventListener("change",update);
}
function subscribe(update:()=>void) {
  window.addEventListener("hashchange",update);
  return ()=>window.removeEventListener("hashchange",update);
}

function Present({source,assets}:{source:Project;assets:Record<string,string>}) {
  const hash=useSyncExternalStore(subscribe,()=>location.hash.slice(1));
  const page=Object.hasOwn(source.pages,hash) ? hash : source.start;
  const narrow=useSyncExternalStore(watchOrientation,()=>portrait.matches);
  const model=narrow && source.portrait ? source.portrait : source;
  const {width,height}=model;
  const paper=model.pages[page].find(a=>a.kind==="rect" && a.fill && !a.x && !a.y && a.w===width && a.h===height);
  const stage=useRef<HTMLElement>(null);
  const frame=useRef<HTMLDivElement>(null);
  const [notice,show]=useState(false);
  const timer=useRef<number>(0);

  useLayoutEffect(()=>{
    // Resize only the frame. Browser pinch zoom and form values stay independent.
    const observer=new ResizeObserver(([{contentRect:r}])=>{
      frame.current!.style.transform="scale("+Math.min(r.width/width,r.height/height)+")";
    });
    observer.observe(stage.current!);
    return ()=>observer.disconnect();
  },[width,height]);
  useLayoutEffect(()=>{
    document.title=source.titles[page]+" · "+source.name;
    stage.current!.focus({preventScroll:true});
    show(false);
    return ()=>window.clearTimeout(timer.current);
  },[source,page]);

  return <main ref={stage} tabIndex={-1} aria-label={source.titles[page]}
    style={{position:"fixed",inset:0,display:"grid",placeContent:"center",overflow:"clip",
      background:paper?.fill ?? "#fff",outline:"none"}}>
    <div ref={frame} style={{width,height,overflow:"hidden"}}>
      <Prototype model={model} page={page} iconData={assets} onNavigate={next=>{location.hash=next;}}
        onAction={a=>{
          if (a.target) return;
          show(true);
          window.clearTimeout(timer.current);
          timer.current=window.setTimeout(()=>show(false),3000);
        }}/>
    </div>
    {notice && <div role="status" style={{position:"absolute",justifySelf:"center",bottom:16,
      padding:"8px 16px",background:"#202020",color:"white",pointerEvents:"none"}}>离线演示，未提交数据</div>}
  </main>;
}

const root = document.getElementById("root")!;
try {
  const data = document.getElementById("project")!;
  const bytes = Uint8Array.from(atob(data.textContent!), c => c.charCodeAt(0));
  data.remove();
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
  const {source, assets} = await new Response(stream).json();
  createRoot(root).render(<Present source={source} assets={assets}/>);
} catch (error) {
  root.textContent = "无法读取文件。请使用新版浏览器打开完整的 HTML 文件。";
  throw error;
}
