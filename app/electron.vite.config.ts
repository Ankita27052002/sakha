import { defineConfig, externalizeDepsPlugin } from 'electron-vite';

// Defaults: main = src/main/index.ts, preload = src/preload/index.ts, renderer = src/renderer.
export default defineConfig({
  main: { plugins: [externalizeDepsPlugin()] },
  preload: { plugins: [externalizeDepsPlugin()] },
  renderer: {},
});
