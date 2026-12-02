import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [vue(), tailwindcss()],
  server: {
    port: 5173,
    // O navegador fala só com :5173; o Vite repassa /api para o Django. Assim os cookies funcionam sem CORS.
    proxy: { '/api': 'http://127.0.0.1:8000' },
  },
})
