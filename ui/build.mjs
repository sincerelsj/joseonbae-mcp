import { build } from "esbuild";
import { mkdir, readFile, writeFile } from "node:fs/promises";

const css = await readFile("ui/style.css", "utf8");
await mkdir("build", { recursive: true });
for (const [entry, name] of [["host", "project-room"], ["preview", "preview"]]) {
  const { outputFiles } = await build({
    entryPoints: ["ui/" + entry + ".jsx"], bundle: true, write: false, minify: true,
    define: { "process.env.NODE_ENV": '"production"' }, jsx: "automatic", target: "es2022",
    legalComments: "inline",
  });
  const js = outputFiles[0].text.replace(/<\/script/gi, "<\\/script");
  await writeFile("build/" + name + ".html", '<!doctype html><html lang="ko"><head><meta charset="utf-8">' +
    '<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light">' +
    '<title>조선배 · 팀 프로젝트</title><style>' + css + '</style></head><body><div id="root"></div>' +
    '<script type="module">' + js + '</script></body></html>');
}
