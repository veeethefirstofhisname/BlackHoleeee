// Bundles src/ and three.js into one self-contained index.html.
//   npm install && npm run build
import { build } from 'esbuild';
import { readFile, writeFile } from 'node:fs/promises';

const here = (p) => new URL(p, import.meta.url);
const out = await build({
  entryPoints: [here('./src/main.js').pathname],
  bundle: true,
  minify: true,
  format: 'iife',
  target: 'es2022',
  write: false,
  legalComments: 'inline',
});
const js = out.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
const css = await readFile(here('./src/style.css'), 'utf8');
const html = (await readFile(here('./src/template.html'), 'utf8'))
  .replace('/*STYLE*/', () => css)
  .replace('/*SCRIPT*/', () => js);
await writeFile(here('./index.html'), html);
console.log(`index.html  ${(html.length / 1024).toFixed(0)} KB`);
