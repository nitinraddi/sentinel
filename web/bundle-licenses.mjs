import { readFileSync, writeFileSync } from 'node:fs';

const packages = ['react', 'react-dom', 'scheduler', 'cytoscape', '@fontsource-variable/instrument-sans', '@fontsource/ibm-plex-mono'];
const text = packages.map((name) => {
  const license = readFileSync(new URL(`./node_modules/${name}/LICENSE`, import.meta.url), 'utf8');
  return `${name}\n${license.trim()}`;
}).join('\n\n');
writeFileSync(new URL('../src/sentinel/web/assets/THIRD-PARTY-LICENSES.txt', import.meta.url), `${text}\n`);
