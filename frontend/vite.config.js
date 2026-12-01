import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Vite config. The react plugin enables JSX + hot reload.
// Port 5173 is Vite's default — api.py's CORS list must match it.
export default defineConfig({
  plugins: [react()],
});
