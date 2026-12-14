import { defineConfig, rspack } from '@rsbuild/core';
import { pluginReact } from '@rsbuild/plugin-react';

export default defineConfig({
  plugins: [pluginReact()],
  server: {
    base: '/ligre_lemmabank/',
    publicDir: { name: '../build', watch: false },
  },
  tools: {
    rspack: {
      module: { rules: [{ test: /\.rq$/, type: 'asset/source' }] },
      plugins: [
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
