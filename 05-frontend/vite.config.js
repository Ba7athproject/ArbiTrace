import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5174, // Force le port 5174
    strictPort: true, // Échoue si le 5174 est déjà pris (ne cherche pas le 5175)
  }
})