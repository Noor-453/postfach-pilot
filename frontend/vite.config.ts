import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    // Accept connections from outside the container
    host: true,
    proxy: {
      // Forward all API requests to the backend container
      '/api': {
        target: 'http://backend:8000',
        changeOrigin: true,
      },
    },
  },
})