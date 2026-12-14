import { defineConfig, rspack } from '@rsbuild/core';
import { pluginReact } from '@rsbuild/plugin-react';

export default defineConfig({
  plugins: [pluginReact()],
  server: {
    base: '/ligre_lemmabank/',
    // ligre.rete and the Turtle files, written by scripts/build.py site, are served next to the page.
    publicDir: { name: '../build', watch: false },
  },
  tools: {
    rspack: {
      module: { rules: [{ test: /\.rq$/, type: 'asset/source' }] },
      plugins: [
        // rete-graph uses these modules only in Node.js; in the browser it uses fetch and XMLHttpRequest.
        new rspack.NormalModuleReplacementPlugin(
          /^node:/,
          'data:text/javascript,export const MessageChannel = null, Worker = null, receiveMessageOnPort = null;',
        ),
      ],
    },
  },
  html: {
    title: 'LiGre Query Interface',
    favicon: './src/favicon.svg',
  },
});
