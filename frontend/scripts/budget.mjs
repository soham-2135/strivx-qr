import { readFileSync, statSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
const manifest = JSON.parse(readFileSync('dist/.vite/manifest.json', 'utf8'));
const visited = new Set();
let size = 0;
function visit(key) { if (visited.has(key)) return; visited.add(key); const item = manifest[key]; if (item.file.endsWith('.js')) size += gzipSync(readFileSync(`dist/${item.file}`)).length; for (const dependency of item.imports || []) visit(dependency); }
for (const [key, item] of Object.entries(manifest)) if (item.isEntry) visit(key);
const customerKey = Object.keys(manifest).find(key => key.endsWith('/customer/Customer.tsx'));
if (!customerKey) throw new Error('Customer route missing from bundle manifest');
visit(customerKey);
console.log(`Customer route JavaScript gzip (entry + route + shared imports): ${size} bytes / 153600 byte budget`);
if (size > 153600) throw new Error('Customer bundle budget exceeded');
statSync('dist/index.html');
