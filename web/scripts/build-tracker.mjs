import { build } from 'esbuild';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const root = resolve(__dirname, '..');

await build({
  entryPoints: [resolve(root, 'src/tracker-entry.ts')],
  outfile: resolve(root, 'dist/tracker.js'),
  bundle: true,
  minify: true,
  format: 'iife',
  target: ['es2019'],
});

console.log('Built dist/tracker.js (real rrweb recorder bundle)');
