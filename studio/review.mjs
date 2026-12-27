// Bundle only trusted code. User data stays in a separate, inert JSON block.
import fs from "node:fs";
import { build } from "esbuild";

const source = JSON.parse(fs.readFileSync(0, "utf8"));
const assets = {};
for (const nodes of Object.values(source.pages)) {
  for (const node of nodes) {
    if (node.kind !== "icon" || Object.hasOwn(assets, node.icon)) continue;
    if (!/^[a-z0-9-]+$/.test(node.icon)) throw Error("Invalid icon");
    assets[node.icon] = "data:image/png;base64," + fs.readFileSync("icons/" + node.icon + ".png", "base64");
  }
}
const {outputFiles} = await build({
  entryPoints: ["studio/review.tsx"], outdir: "review", bundle: true,
  platform: "browser", target: "es2022", jsx: "automatic", write: false,
  minify: true, legalComments: "inline", define: {"process.env.NODE_ENV": '"production"'},
});
const file = ext => outputFiles.find(f => f.path.endsWith(ext)).text;
const notices = ["react","react-dom","scheduler"].map(name =>
  fs.readFileSync("node_modules/" + name + "/LICENSE","utf8"));
if (Object.keys(assets).length) notices.push(fs.readFileSync("icons/LICENSE.txt","utf8"));
const data = JSON.stringify({source, assets, notices}).replaceAll("<", "\\u003c");
process.stdout.write(`<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:">
<title>ProtoAgent · 原型评审</title><style>${file(".css")}</style></head>
<body><div id="root"></div><script type="application/json" id="project">${data}</script>
<script>${file(".js").replace(/<\/script/gi, "<\\/script")}</script></body></html>`);
