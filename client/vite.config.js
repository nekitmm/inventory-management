import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 3000,
    // The project sits on a Windows drive (/mnt/c) mounted into WSL, where file-change
    // events from other processes are not delivered. Without polling, the dev server
    // keeps serving stale modules and edits never show up in the browser.
    watch: {
      usePolling: true,
      interval: 300
    }
  }
})
