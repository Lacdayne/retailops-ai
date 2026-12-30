import { defineConfig } from "vite";
import { viteSingleFile } from "vite-plugin-singlefile";
export default defineConfig(({ mode }) => ({
  plugins: [viteSingleFile()],
  build: mode === "pages" ? { modulePreload: false } : {},
}));
