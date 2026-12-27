// npm prepare installs the notice. Exports request only the PNGs they use.
const fs = require("node:fs");
const path = require("node:path");
const home = path.dirname(require.resolve("lucide-static/package.json"));
const args = process.argv.slice(2);
const missing = args[0] === "--missing";
fs.mkdirSync("icons", {recursive:true});
if (!missing || !fs.existsSync("icons/LICENSE.txt"))
  fs.copyFileSync(path.join(home,"LICENSE"),"icons/LICENSE.txt");

const names = missing ? args.slice(1) : fs.readdirSync("icons")
  .filter(file => file.endsWith(".png")).map(file => file.slice(0,-4));
for (const name of new Set(names)) {
  if (!/^[a-z0-9-]+$/.test(name)) throw Error("Invalid icon name");
  const file = path.join("icons",name+".png");
  if (missing && fs.existsSync(file)) continue;
  const source = path.join(home,"icons",name+".svg");
  if (!missing && !fs.existsSync(source)) continue;
  const svg = fs.readFileSync(source,"utf8").replace("currentColor","#111111")
    .replace('stroke-width="2"', 'stroke-width="1.7"');
  const {Resvg} = require("@resvg/resvg-js");
  const temp = file+"."+process.pid+".tmp";
  fs.writeFileSync(temp,new Resvg(svg,{fitTo:{mode:"width",value:96}}).render().asPng());
  fs.renameSync(temp,file);
}
