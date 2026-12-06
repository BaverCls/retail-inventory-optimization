import react from '@vitejs/plugin-react';
import { defineConfig, loadEnv } from 'vite';

export default defineConfig(({ mode }) => {
  const { API_PROXY_TARGET } = loadEnv(mode, process.cwd(), 'API_PROXY_TARGET');
  const target = API_PROXY_TARGET || 'http://127.0.0.1:8000';
  const proxy = {
    '/api/v1': { target },
    '/api/health': {
      target,
      rewrite: () => '/health',
    },
  };

  return {
    plugins: [react()],
    server: { port: 5173, strictPort: true, proxy },
    preview: { port: 4173, strictPort: true, proxy },
  };
});
