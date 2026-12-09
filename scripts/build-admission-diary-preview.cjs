const { createHash } = require('node:crypto');
const { mkdirSync, readFileSync, writeFileSync } = require('node:fs');
const { dirname, join } = require('node:path');

const publicDir = join(__dirname, '../frontend/public');
const sourceDir = join(publicDir, 'preview/admission-diary');
const outputFile = process.argv[2];
if (!outputFile) throw new Error('Specify the destination HTML file');

const readSource = name => readFileSync(join(sourceDir, name), 'utf8').replace(/\r\n?/g, '\n');
const hash = source => `'sha256-${createHash('sha256').update(source).digest('base64')}'`;

const css = readSource('diary.css').replace(
  /\/manual\/assets\/fonts\/(onest-(?:cyrillic|latin)\.woff2)/g,
  (_, name) => {
    const font = readFileSync(join(publicDir, 'manual/assets/fonts', name));
    return `data:font/woff2;base64,${font.toString('base64')}`;
  },
);
const mkbFile = join(__dirname, '../backend/sql/seed/ref/ref_mkb10.csv');
const mkbCsv = readFileSync(mkbFile, 'utf8').replace(/^\uFEFF/, '');
const mkbRows = [];
// The project seed uses comma-separated fields, with embedded commas and
// doubled quotes in quoted diagnosis names.
const csvField = /(?:"((?:[^"]|"")*)"|([^,"\r\n]*))(,|\r?\n|$)/gy;
let row = [];
let consumed = 0;
for (const match of mkbCsv.matchAll(csvField)) {
  if (!match[0]) continue;
  consumed += match[0].length;
  row.push(match[1]?.replace(/""/g, '"') ?? match[2]);
  if (match[3] === ',') continue;
  if (row.length !== 9) throw new Error('Unexpected МКБ-10 seed row');
  const [, , , code, label, , , actual] = row;
  if (actual === '1' && /^[A-Z]\d{2}(?:\.[0-9A-Z]{1,4})?$/.test(code) && label) {
    mkbRows.push(`${code} — ${label}`);
  }
  row = [];
}
if (consumed !== mkbCsv.length || row.length || mkbRows.length < 1000) throw new Error('Incomplete МКБ-10 catalog');
const mkbSource = `const mkbDiagnoses = ${JSON.stringify(mkbRows)};\n`;
const script = mkbSource + ['scales.js', 'fields.js', 'pickers.js', 'diary.js'].map(readSource).join('\n');
if (/<\/style/i.test(css) || /<\/script/i.test(script)) {
  throw new Error('Unexpected HTML closing tag in a diary asset');
}

const html = readSource('index.html')
  .replace("script-src 'self'; style-src 'self'; font-src 'self'", `script-src ${hash(script)}; style-src ${hash(css)}; font-src data:`)
  .replace('  <link rel="stylesheet" href="/preview/admission-diary/diary.css?v=2">', () => `  <style>${css}</style>`)
  .replace(/^\s*<script src="\/preview\/admission-diary\/(?:scales|fields|pickers|diary)\.js\?v=2" defer><\/script>$/gm, '')
  .replace('</body>', () => `  <script>${script}</script>\n</body>`);
if (/<(?:script|link)\b[^>]+(?:src|href)=/.test(html) || !html.includes(`script-src ${hash(script)}`)) {
  throw new Error('The diary template no longer matches the packaging script');
}

mkdirSync(dirname(outputFile), { recursive: true });
writeFileSync(outputFile, html);
