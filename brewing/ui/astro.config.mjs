// @ts-check
import { defineConfig } from 'astro/config';

// https://astro.build/config
export default defineConfig({
  site: 'https://uncode.it',
  base: '/brewing/app',
  output: 'static',
  vite: {
    assetsInclude: [],
  },
});
