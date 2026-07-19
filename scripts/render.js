import { mkdir, readFile, readdir, rm, writeFile } from "node:fs/promises";
import path from "node:path";
import process from "node:process";
import { renderTextToImages } from "pxpipe-proxy";

const [inputPath, outputDir, profileFlag] = process.argv.slice(2);
if (!inputPath || !outputDir) {
  console.error("Usage: node scripts/render.js INPUT_PATH OUTPUT_DIR [--readable]");
  process.exit(2);
}
if (profileFlag && profileFlag !== "--readable") {
  throw new Error(`Unknown render profile: ${profileFlag}`);
}

const source = await readFile(inputPath, "utf8");
const readable = profileFlag === "--readable";
const text = readable
  ? source
  : [
      'COMPACT INDENT: each leading ">" means four spaces; "^N " means N spaces.',
      ...source.split("\n").map((line) => {
        const spaces = line.match(/^ +/)?.[0].length ?? 0;
        if (!spaces) return line;
        const content = line.slice(spaces);
        return spaces % 4 === 0
          ? ">".repeat(spaces / 4) + content
          : `^${spaces} ${content}`;
      }),
    ].join("\n");
await mkdir(outputDir, { recursive: true });
const existingPages = await readdir(outputDir);
await Promise.all(
  existingPages
    .filter((name) => /^page_\d+\.png$/.test(name))
    .map((name) => rm(path.join(outputDir, name))),
);

const result = await renderTextToImages(
  text,
  readable
    ? {
        cols: 250,
        reflow: false,
        style: { font: "jetbrains-mono-10", aa: true },
      }
    : { reflow: true },
);
if (!result.pages.length) {
  throw new Error("pxpipe-proxy returned no rendered pages");
}
if (result.droppedChars) {
  throw new Error(
    `pxpipe-proxy could not render ${result.droppedChars} character(s)`,
  );
}

const paths = [];
for (const [index, page] of result.pages.entries()) {
  const pagePath = path.resolve(outputDir, `page_${index + 1}.png`);
  await writeFile(pagePath, page.png);
  paths.push(pagePath);
}
console.log(JSON.stringify(paths));
