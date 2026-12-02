import { defineConfig } from "vite";
import { NOMBRE_PAGINA, DESCRIPCION } from "./src/config";

// Reemplaza %NOMBRE_PAGINA% y %DESCRIPCION% en index.html con los valores de src/config.ts,
// así el nombre se cambia en un solo lugar.
export default defineConfig({
  plugins: [
    {
      name: "datos-de-config",
      transformIndexHtml: (html) =>
        html.replaceAll("%NOMBRE_PAGINA%", NOMBRE_PAGINA).replaceAll("%DESCRIPCION%", DESCRIPCION),
    },
  ],
});
