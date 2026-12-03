// Textos que decide el autor. Cambiarlos acá: se usan en toda la página.
export const NOMBRE_PAGINA = "¿Cuánto te alcanza?";
// Título de la pestaña y de la vista previa al compartir en redes.
export const TITULO = `${NOMBRE_PAGINA} Salarios y precios en Uruguay`;
export const DESCRIPCION =
  "¿Rendía más la plata antes? Salario, nafta, alquiler y canasta básica comparados en el tiempo, " +
  "solo con datos oficiales de Uruguay.";
// Dirección pública del sitio (las redes necesitan la URL completa de la imagen de vista previa).
export const SITIO_URL = "https://cuanto-te-alcanza-uy.vercel.app";

// Datos públicos del autor (sección «Sobre mí» y pie de página).
export const AUTOR = {
  nombre: "Gian Luca Quagliotto",
  subtitulo: "Estudiante de Ciencia de Datos para Negocios y Finanzas · Universidad de Montevideo",
  foto: "/foto-autor.jpg",
  fotoAlt: "Foto de Gian Luca Quagliotto, autor del proyecto",
  texto:
    "Me apasionan la estadística y los datos, y me gusta usarlos para entender cosas de todos los días. " +
    "Este proyecto nació de " +
    "una pregunta simple: ¿la plata rinde más o menos que antes? Quise responderla solo con datos oficiales de " +
    "Uruguay, mostrando de dónde sale cada número y cómo se calcula, para que cualquiera pueda comprobarlo.",
  email: "gianlucaquagliotto@gmail.com",
  linkedin: "https://www.linkedin.com/in/gianlucaquagliotto",
  github: "https://github.com/GianLucaQuagliotto",
  // Repositorio del código. Es privado hasta la Fase 7d: el enlace «Código en GitHub» del pie solo se
  // muestra con REPO_PUBLICO = true (activarlo al hacer público el repo, para no mostrar un enlace roto).
  repo: "https://github.com/GianLucaQuagliotto/cuanto-te-alcanza-uy",
};
export const REPO_PUBLICO = false;

// Fuentes de los datos para el pie (los enlaces verificados están en la tabla de fuentes de Metodología).
export const FUENTES_PIE = [
  "Instituto Nacional de Estadística (INE)",
  "ANCAP",
  "IMPO",
  "IDE Uruguay",
  "Censo 2023 (INE)",
];
