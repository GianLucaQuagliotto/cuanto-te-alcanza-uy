// Íconos de contacto: SVG inline, de un solo color (currentColor), decorativos (aria-hidden).
// El nombre accesible es el texto visible que va al lado.
let n = 0;
const svg = (cuerpo: string) =>
  `<svg class="icono" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false">${cuerpo}</svg>`;

/** Sobre con la «M» (Gmail). */
export const iconoEmail = () =>
  svg(`<path fill="currentColor" d="M2 6.5v11A1.5 1.5 0 0 0 3.5 19h3v-8.8l5.5 4.1 5.5-4.1V19h3a1.5 1.5 0 0 0 1.5-1.5v-11c0-1.9-2.1-2.9-3.6-1.8L12 9.5 5.6 4.7C4.1 3.6 2 4.6 2 6.5z"/>`);

/** Cuadrado redondeado con «in» calado (LinkedIn). */
export const iconoLinkedin = () => {
  const id = `ic-li-${++n}`;
  return svg(`<defs><mask id="${id}"><rect width="24" height="24" fill="#fff"/>` +
    `<circle cx="7" cy="7" r="1.8" fill="#000"/><rect x="5.4" y="9.6" width="3.2" height="9" fill="#000"/>` +
    `<path fill="#000" d="M10.6 9.6h3.1V11c.6-1 1.7-1.7 3.1-1.7 2.4 0 3.3 1.6 3.3 4v5.3h-3.2v-4.7c0-1.1-.4-1.8-1.4-1.8s-1.7.7-1.7 1.8v4.7h-3.2z"/></mask></defs>` +
    `<rect x="1.5" y="1.5" width="21" height="21" rx="3" fill="currentColor" mask="url(#${id})"/>`);
};

/** Marca de GitHub (Octicons mark-github, licencia MIT). */
export const iconoGithub = () =>
  svg(`<path fill="currentColor" transform="scale(1.5)" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/>`);

// ---- Versiones a color (botones de «Sobre mí»), con los colores de cada marca.
const GH_PATH = "M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z";

/** Gmail: sobre blanco con la «M» roja. */
export const logoGmail = () =>
  svg(`<rect x="2.5" y="5" width="19" height="14" rx="1.5" fill="#fff" stroke="#d5d9de" stroke-width=".6"/>` +
    `<path fill="#EA4335" d="M2 6.5v11A1.5 1.5 0 0 0 3.5 19H6v-8l6 4.5 6-4.5v8h2.5a1.5 1.5 0 0 0 1.5-1.5v-11c0-1.3-1.5-2-2.5-1.2L12 11 4.5 5.3C3.5 4.5 2 5.2 2 6.5z"/>`);

/** LinkedIn: cuadrado azul #0A66C2 con «in» blanca. */
export const logoLinkedin = () =>
  svg(`<rect x="1.5" y="1.5" width="21" height="21" rx="3" fill="#0A66C2"/>` +
    `<circle cx="7" cy="7" r="1.8" fill="#fff"/><rect x="5.4" y="9.6" width="3.2" height="9" fill="#fff"/>` +
    `<path fill="#fff" d="M10.6 9.6h3.1V11c.6-1 1.7-1.7 3.1-1.7 2.4 0 3.3 1.6 3.3 4v5.3h-3.2v-4.7c0-1.1-.4-1.8-1.4-1.8s-1.7.7-1.7 1.8v4.7h-3.2z"/>`);

/** GitHub: octocat oscuro (Octicons mark-github, licencia MIT). */
export const logoGithub = () => svg(`<path fill="#1F2328" transform="scale(1.5)" d="${GH_PATH}"/>`);
