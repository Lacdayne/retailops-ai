// Package only the self-contained dashboard and the two captioned recordings.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { copyFile, readFile, readdir, writeFile } from "node:fs/promises";

const out = "dist-pages";
const file = out + "/index.html";
const html = await readFile(file, "utf8");
assert.deepEqual(await readdir(out), ["index.html"]);
for (const forbidden of [
  "/api/v1/",
  "Bearer ",
  "Mã phiên",
  'type:"password"',
  "fetch(",
  "Kết nối API cục bộ",
  "LARK_APP_SECRET",
  "GEMINI_API_KEY",
]) {
  assert(
    !html.includes(forbidden),
    "Local-only feature in public output: " + forbidden,
  );
}
for (const item of [
  "BAG-BLK",
  "https://github.com/Lacdayne/retailops-ai",
  "portfolio.mp4",
  "approval.mp4",
]) {
  assert(html.includes(item), "Missing demo content: " + item);
}

// Hash the actual inline Vite module and disallow all API and form requests.
const code = html.match(/<script type="module"[^>]*>([\s\S]*?)<\/script>/);
assert(code && html.split("</script>").length === 2);
const hash = createHash("sha256").update(code[1]).digest("base64");
const policy = [
  "default-src 'none'",
  "base-uri 'none'",
  "form-action 'none'",
  "connect-src 'none'",
  "script-src 'sha256-" + hash + "'",
  "style-src 'unsafe-inline'",
  "font-src data:",
  "img-src data:",
  "media-src 'self'",
].join("; ");
const marker = '<meta charset="UTF-8" />';
assert(html.includes(marker));
const ready = html.replace(
  marker,
  marker +
    '\n    <meta http-equiv="Content-Security-Policy" content="' +
    policy +
    '" />',
);
await writeFile(file, ready);
for (const file of ["portfolio.mp4", "approval.mp4"]) {
  await copyFile("../docs/media/" + file, out + "/" + file);
}
await writeFile(out + "/.nojekyll", "");
console.log("Static demo verified", await readdir(out));
