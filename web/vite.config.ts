import { defineConfig } from "vite";
import { NOMBRE_PAGINA, TITULO, DESCRIPCION, SITIO_URL } from "./src/config";

// Reemplaza %NOMBRE_PAGINA%, %TITULO%, %DESCRIPCION% y %SITIO_URL% en index.html con los valores de
// src/config.ts, así cada texto se cambia en un solo lugar.
export default defineConfig({
  plugins: [
    {
      name: "datos-de-config",
      transformIndexHtml: (html) =>
        html
          .replaceAll("%NOMBRE_PAGINA%", NOMBRE_PAGINA)
          .replaceAll("%TITULO%", TITULO)
          .replaceAll("%DESCRIPCION%", DESCRIPCION)
          .replaceAll("%SITIO_URL%", SITIO_URL),
    },
  ],
});
