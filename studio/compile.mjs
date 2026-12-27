import fs from "node:fs";
import path from "node:path";
import { build } from "esbuild";
import { validateProject, catalogEntries, customComponent, componentDefinitions } from "./catalog.mts";

const [mode, folder] = process.argv.slice(2);
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const data = ["component","components"].includes(mode) ? null : validateProject(input);
if (mode === "components") {
  const items = input.map((value) => {
    const parsed = customComponent.safeParse(value);
    if (!parsed.success) return null;
    try {
      componentDefinitions([parsed.data]);
      return parsed.data;
    } catch {
      return null;
    }
  });
  console.log(JSON.stringify(items));
} else if (mode === "component") {
  const component = customComponent.parse(input);
  componentDefinitions([component]);
  console.log(JSON.stringify(component));
} else if (mode === "check") {
  console.log(JSON.stringify(catalogEntries(data.custom)));
} else if (mode === "build") {
  const { outputFiles, metafile } = await build({
    entryPoints: ["studio/workspace.tsx"],
    outdir: folder,
    platform: "browser",
    target: "es2022",
    jsx: "automatic",
    bundle: true,
    minify: true,
    write: false,
    metafile: true,
    legalComments: "inline",
    define: {
      PROTO_PROJECT: JSON.stringify(data),
      "process.env.NODE_ENV": '"production"',
    },
  });
  const asset = (ext) => outputFiles.find((f) => f.path.endsWith(ext)).text;
  const head =
    '<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">' +
    "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:\">" +
    "<title>知识库 · ProtoAgent</title>";
  const html =
    '<!doctype html><html lang="zh-CN"><head>' +
    head +
    "<style>:root{--accent:" +
    data.theme.accent +
    "}" +
    asset(".css") +
    '</style></head><body><div id="studio"></div><script>' +
    asset(".js").replace(/<\/script/gi, "<\\/script") +
    "</script></body></html>";
  const notices = [];
  const packages = new Set();
  for (const file of Object.keys(metafile.inputs)) {
    const match = file.match(/^(.*node_modules\/(?:@[^/]+\/)?[^/]+)\//);
    if (!match || packages.has(match[1])) continue;
    const dir = match[1];
    const meta = JSON.parse(fs.readFileSync(path.join(dir, "package.json")));
    const docs = fs
      .readdirSync(dir)
      .filter((n) => /^(licen[cs]e|notice)(\.(md|txt))?$/i.test(n));
    if (meta.name === "is-mobile" && !docs.length) {
      const license = fs
        .readFileSync(path.join(dir, "README.md"), "utf8")
        .split("## License")[1];
      if (!license?.includes("Copyright"))
        throw Error("Missing README license");
      notices.push(
        meta.name +
          "@" +
          meta.version +
          "\n" +
          license.replaceAll("&lt;", "<").replaceAll("&gt;", ">"),
      );
      packages.add(dir);
      continue;
    }
    if (meta.name === "@ant-design/icons-svg" && !docs.length)
      docs.push("../icons/LICENSE");
    if (!docs.some((n) => /^licen/i.test(path.basename(n))))
      throw Error("Missing license: " + meta.name);
    packages.add(dir);
    notices.push(
      [
        meta.name + "@" + meta.version,
        ...docs.map((n) => fs.readFileSync(path.join(dir, n), "utf8")),
      ].join("\n"),
    );
  }
  fs.mkdirSync(folder, { recursive: true });
  fs.writeFileSync(
    path.join(folder, "THIRD-PARTY.txt"),
    notices.sort().join("\n\n"),
  );
  fs.writeFileSync(path.join(folder, "index.html"), html);
} else throw Error("Unknown operation");
