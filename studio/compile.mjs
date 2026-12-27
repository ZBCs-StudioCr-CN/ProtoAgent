import fs from "node:fs";
import path from "node:path";
import { gzipSync } from "node:zlib";
import { build } from "esbuild";
import { validateProject, catalogEntries, customComponent, componentDefinitions } from "./catalog.mts";

function component(value) {
  const item = customComponent.parse(value);
  componentDefinitions([item]);
  return item;
}

function notice(dir) {
  const read = file => fs.readFileSync(path.join(dir,file),"utf8");
  const {name,version} = JSON.parse(read("package.json"));
  const docs = fs.readdirSync(dir).filter(n => /^(licen[cs]e|notice)(\.(md|txt))?$/i.test(n));
  const title = name+"@"+version+"\n";
  if (name === "is-mobile" && !docs.length) {
    const text = read("README.md").split("## License")[1];
    if (!text?.includes("Copyright")) throw Error("Missing README license");
    return title+text.replaceAll("&lt;","<").replaceAll("&gt;",">");
  }
  if (name === "@ant-design/icons-svg" && !docs.length) docs.push("../icons/LICENSE");
  if (!docs.some(n => /^licen/i.test(path.basename(n)))) throw Error("Missing license: "+name);
  return title+docs.map(read).join("\n");
}

async function bundle(source, folder, mode) {
  const board = mode !== "build";
  const present = mode === "present";
  const {outputFiles,metafile} = await build({
    entryPoints: [board ? "studio/review.tsx" : "studio/workspace.tsx"],
    outdir: folder ?? mode, platform:"browser", target:"es2022", jsx:"automatic",
    format:board ? "esm" : "iife", bundle:true, minify:true, write:false,
    metafile:true, legalComments:"inline",
    define: {"process.env.NODE_ENV":'"production"',...(board
      ? {PROTO_PRESENT:String(present)} : {PROTO_PROJECT:JSON.stringify(source)})},
  });
  const asset = ext => outputFiles.find(f => f.path.endsWith(ext)).text;
  const packages = new Set();
  for (const file of Object.keys(metafile.inputs)) {
    const dir = file.match(/^(.*node_modules\/(?:@[^/]+\/)?[^/]+)\//)?.[1];
    if (dir) packages.add(dir);
  }
  const notices = Array.from(packages,notice).sort();
  let data = "";
  if (board) {
    const assets = {};
    for (const nodes of Object.values(source.pages)) for (const a of nodes) {
      if (a.kind !== "icon" || Object.hasOwn(assets,a.icon)) continue;
      if (!/^[a-z0-9-]+$/.test(a.icon)) throw Error("Invalid icon");
      assets[a.icon] = "data:image/png;base64,"+fs.readFileSync("icons/"+a.icon+".png","base64");
    }
    if (Object.keys(assets).length) notices.push(fs.readFileSync("icons/LICENSE.txt","utf8"));
    // Only inert data is compressed. Keep all attribution readable in the HTML.
    const payload = gzipSync(JSON.stringify({source,assets})).toString("base64");
    data = '<script type="application/octet-stream" id="project">'+payload+'</script>'+
      '<script type="application/json" id="licenses">'+JSON.stringify(notices).replaceAll("<","\\u003c")+'</script>';
  }
  const html = `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:">
<title>${present ? "" : (board ? "原型评审" : "知识库")+" · ProtoAgent"}</title>
<style>${board ? "" : ":root{--accent:"+source.theme.accent+"}"}${present ? "body{margin:0}" : asset(".css")}</style></head>
<body><div id="${board ? "root" : "studio"}"></div>${data}
<script${board ? ' type="module"' : ""}>${asset(".js").replace(/<\/script/gi,"<\\/script")}</script></body></html>`;
  if (board) return process.stdout.write(html);
  fs.mkdirSync(folder,{recursive:true});
  fs.writeFileSync(path.join(folder,"THIRD-PARTY.txt"),notices.join("\n\n"));
  fs.writeFileSync(path.join(folder,"index.html"),html);
}

const [mode,folder] = process.argv.slice(2);
const input = JSON.parse(fs.readFileSync(0,"utf8"));
if (mode === "review" || mode === "present") await bundle(input,folder,mode);
else if (mode === "build") await bundle(validateProject(input),folder,mode);
else if (mode === "check") console.log(JSON.stringify(catalogEntries(validateProject(input).custom)));
else if (mode === "component") console.log(JSON.stringify(component(input)));
else if (mode === "components") console.log(JSON.stringify(input.map(item => {
  try { return component(item); } catch { return null; }
})));
else throw Error("Unknown operation");
