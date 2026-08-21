import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  // The frontend talks to the backend via an absolute URL
  // (VITE_API_BASE_URL, see .env.example) rather than a dev-server proxy,
  // so this config intentionally stays plain.
});
