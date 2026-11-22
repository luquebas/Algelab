import { fileURLToPath } from "node:url";
import react from "@astrojs/react";
import { defineConfig } from "astro/config";
import dotenv from "dotenv";

// O .env fica na raiz do repositório (um nível acima de site/).
const root = fileURLToPath(new URL("..", import.meta.url));
dotenv.config({ path: `${root}.env`, quiet: true });
process.env.ALGELAB_ROOT ??= root;

export default defineConfig({
  integrations: [react()],
  trailingSlash: "ignore",
  vite: { envDir: root },
});
