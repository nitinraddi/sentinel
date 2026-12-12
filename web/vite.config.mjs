import { fileURLToPath } from 'node:url';

export default {
  build: {
    outDir: fileURLToPath(new URL('../src/sentinel/web/', import.meta.url)),
    emptyOutDir: true,
  },
};
