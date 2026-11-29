import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

const target = process.env.API_PROXY_TARGET || 'http://127.0.0.1:8000';
const proxy = {
  '/api/v1': { target },
  '/api/health': {
    target,
    rewrite: () => '/health',
  },
};

export default defineConfig({
  plugins: [react()],
  server: { port: 5173, strictPort: true, proxy },
  preview: { port: 4173, strictPort: true, proxy },
});
