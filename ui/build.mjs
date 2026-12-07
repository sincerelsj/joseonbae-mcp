import { build } from "esbuild";
import { mkdir, readFile, readdir, writeFile } from "node:fs/promises";

// The MCP host receives a single HTML file, so every shipped bundle needs its own notices.
async function thirdPartyNotices(metafile) {
  const dirs = new Set();
  for (const output of Object.values(metafile.outputs)) {
    for (const [path, input] of Object.entries(output.inputs)) {
      const dir = path.match(/^(.+\/node_modules\/|node_modules\/)(?:@[^/]+\/)?[^/]+/);
      if (dir && input.bytesInOutput > 0) dirs.add(dir[0]);
    }
  }
  const notices = [];
  for (const dir of [...dirs].sort()) {
    const pkg = JSON.parse(await readFile(dir + "/package.json", "utf8"));
    const files = (await readdir(dir)).filter(name => /^(licen[sc]e|notice)(\.(txt|md))?$/i.test(name)).sort();
    const sections = await Promise.all(files.map(name => readFile(dir + "/" + name, "utf8")));
    if (!sections.length && pkg.name === "tiny-case" && pkg.version === "1.0.3" && pkg.license === "MIT") {
      // tiny-case declares MIT and its author in package.json but ships no license file.
      const mit = await readFile("node_modules/property-expr/LICENSE.txt", "utf8");
      sections.push(mit.replace(/^Copyright[^\n]+/m, "Copyright (c) " + pkg.author));
    }
    if (!sections.length) throw new Error("Missing third-party notice for " + pkg.name);
    notices.push(pkg.name + " " + pkg.version + " (" + pkg.license + ")\n" + sections.join("\n").trim());
  }
  return notices.join("\n\n").replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
}

const css = await readFile("ui/style.css", "utf8");
await mkdir("build", { recursive: true });
for (const [entry, name] of [["host", "project-room"], ["preview", "preview"]]) {
  const { outputFiles, metafile } = await build({
    entryPoints: ["ui/" + entry + ".jsx"], bundle: true, write: false, minify: true,
    define: { "process.env.NODE_ENV": '"production"' }, jsx: "automatic", target: "es2022",
    legalComments: "inline", metafile: true,
  });
  const notices = await thirdPartyNotices(metafile);
  const js = outputFiles[0].text.replace(/<\/script/gi, "<\\/script");
  await writeFile("build/" + name + ".html", '<!doctype html><html lang="ko"><head><meta charset="utf-8">' +
    '<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light">' +
    '<title>조선배 · 팀 프로젝트</title><style>' + css + '</style></head><body><div id="root"></div>' +
    '<details class="oss-notices"><summary>오픈소스 라이선스</summary><pre>' + notices + '</pre></details>' +
    '<script type="module">' + js + '</script></body></html>');
}
