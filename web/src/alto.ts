// Alto de los gráficos según la ventana: que el encabezado (número + título + bajada del capítulo, o el
// subtítulo del bloque), los controles y el gráfico entren juntos en un pantallazo, con un mínimo legible.
const MIN = { angosto: 260, ancho: 280 };
const MAX = { angosto: 380, ancho: 520 };
const MARGEN_ABAJO = 16;

export function altoGrafico(lienzo: HTMLElement, angosto: boolean): number {
  const min = angosto ? MIN.angosto : MIN.ancho, max = angosto ? MAX.angosto : MAX.ancho;
  const figura = lienzo.closest("figure");
  const seccion = lienzo.closest<HTMLElement>(".capitulo");
  if (!figura || !seccion) return min;
  // Primer gráfico del capítulo: se mide desde el comienzo de la sección; los siguientes, desde su subtítulo.
  const primero = seccion.querySelector("figure") === figura;
  const previo = figura.previousElementSibling;
  const inicio = primero ? seccion : previo?.matches(".subtitulo") ? previo : seccion;
  const nav = document.querySelector(".nav")?.getBoundingClientRect().height ?? 0;
  const encima = lienzo.getBoundingClientRect().top - inicio.getBoundingClientRect().top;
  const disponible = window.innerHeight - nav - encima - MARGEN_ABAJO;
  return Math.round(Math.max(min, Math.min(max, disponible)));
}

// Redibuja cuando cambia el alto de la ventana o cuando termina de armarse la página (textos y fuentes).
export function alCambiarAlto(dibujar: () => void) {
  let ultimo = window.innerHeight;
  window.addEventListener("resize", () => { if (window.innerHeight !== ultimo) { ultimo = window.innerHeight; dibujar(); } });
  window.addEventListener("pagina-lista", dibujar);
}
