const fs = require("fs"),
  path = require("path");
const { Resvg } = require("@resvg/resvg-js");
const home = path.dirname(require.resolve("lucide-static/package.json"));
fs.mkdirSync("icons", { recursive: true });
const names =
  `book-open book-open-text panel-left bot search message-circle-more graduation-cap library folder-open folder folder-closed folder-plus sparkles settings briefcase-business workflow chart-column users-round user-round file file-text image circle-help database network bell plus star ellipsis chevron-right chevron-down x arrow-left arrow-up arrow-right circle-check check circle-plus clock pencil trash-2 play download upload inbox cloud save file-search copy layers lightbulb volume-2 headphones computer blocks globe wrench box file-code file-question-mark file-spreadsheet presentation paperclip at-sign zap mouse-pointer-2 square-mouse-pointer monitor cog funnel brackets shield-check key-round share-2 lock-keyhole info code list-filter link external-link refresh-cw messages-square message-square sticky-note calendar clock-3 book-marked school square-pen circle-play hard-drive sliders-horizontal files paperclip layout-grid list folder-input send circle-user-round shield puzzle square-stack tag book audio-lines clipboard-list shapes scan-text file-up clipboard inbox minimize-2 maximize-2 eye package panels-top-left lectern briefcase circle-dashed hexagon chart-no-axes-combined gauge cpu combine file-box book-user cable history brain`.split(
    " ",
  );
for (const n of new Set(names)) {
  if (
    process.argv.includes("--missing") &&
    fs.existsSync("icons/" + n + ".png")
  )
    continue;
  let src = path.join(home, "icons", n + ".svg");
  if (!fs.existsSync(src)) {
    console.log(n);
    continue;
  }
  let svg = fs
    .readFileSync(src, "utf8")
    .replace("currentColor", "#111111")
    .replace('stroke-width="2"', 'stroke-width="1.7"');
  fs.writeFileSync(
    "icons/" + n + ".png",
    new Resvg(svg, { fitTo: { mode: "width", value: 96 } }).render().asPng(),
  );
}
if (!process.argv.includes("--missing") || !fs.existsSync("icons/LICENSE.txt"))
  fs.copyFileSync(path.join(home, "LICENSE"), "icons/LICENSE.txt");
