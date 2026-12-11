import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'
import { macroLayoutPersistPlugin } from './vite.layout-plugin.ts'

export default defineConfig({
  plugins: [vue(), macroLayoutPersistPlugin()],
})
