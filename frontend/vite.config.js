import react from '@vitejs/plugin-react'
import tailwind from '@tailwindcss/vite'
const api = 'http://localhost:8000'
export default { base: '/console/', plugins: [react(), tailwind()], server: { proxy: { '/admin': api, '/login': api } } }
