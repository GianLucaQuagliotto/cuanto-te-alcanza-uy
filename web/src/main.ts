import "@fontsource/source-serif-4/500.css";
import "@fontsource/source-serif-4/600.css";
import "@fontsource/ibm-plex-sans/400.css";
import "@fontsource/ibm-plex-sans/500.css";
import "@fontsource/ibm-plex-sans/600.css";
import "@fontsource/ibm-plex-mono/400.css";
import "./estilos.css";

import { AUTOR, FUENTES_PIE, REPO_PUBLICO } from "./config";
import { iconoEmail, iconoGithub, iconoLinkedin, logoGithub, logoGmail, logoLinkedin } from "./iconos";
import { dia, indice, mes, mesLargo, pct, pctSigno, pesos, sig, subio } from "./formato";
import { graficoSalario } from "./grafico_salario";
import { capituloAlquiler } from "./alquiler";
import { capituloCanasta } from "./canasta";
import { capituloConclusion } from "./conclusion";
import { capituloNafta } from "./nafta";
import { tablaYCsv, type Columna } from "./tabla";
import type { DatosSalario, Fila } from "./tipos";

const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;
const ANIO_REF = "2010"; // año de comparación del titular (debe existir en cifras.comparaciones)
const ANIO_REF_2 = "2020";

async function iniciar() {
  const datos: DatosSalario = await (await fetch(`${import.meta.env.BASE_URL}data/salario_real.json`)).json();
  const { cifras, meta, series } = datos;
  const c = cifras.comparaciones[ANIO_REF];
  const c2 = cifras.comparaciones[ANIO_REF_2];
  const v = cifras.ventana_reciente;
  const ventana = `${mes(v.desde)} a ${mes(v.hasta)}`;
  const cine = cifras.contraste_ine;
  const dec2 = (x: number) => x.toLocaleString("es-UY", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const consultado = dia(meta.fuentes[0].consultado);
  const fuentesTxt = [...new Set(meta.fuentes.map((f) => f.organismo))].join(", ");

  // ---- portada
  $("portada-volanta").textContent = "Uruguay · datos oficiales";
  const tarjetas = [
    { v: c.salario_real_var_pct, et: "Salario real", sub: "lo que se puede comprar con el sueldo", signo: true },
    { v: c.ims_nominal_var_pct, et: "Salarios en pesos", sub: "sin descontar la inflación", signo: false },
    { v: c.ipc_var_pct, et: "Precios al consumo", sub: "IPC", signo: false },
    { v: c.smn_real_var_pct, et: "Salario mínimo real", sub: "cálculo propio", signo: true },
  ];
  $("cifras-portada").innerHTML = tarjetas.map((t) => `
    <div class="cifra">
      <dt><span class="cifra__et">${t.et}</span><span class="cifra__sub">${t.sub}</span></dt>
      <dd class="cifra__valor ${t.signo ? (t.v >= 0 ? "sube" : "baja") : ""}">
        <span aria-hidden="true" class="flecha">${t.v >= 0 ? "↑" : "↓"}</span>${pctSigno(t.v)}
      </dd>
    </div>`).join("");
  // Leyenda de una línea: verde/rojo solo en las cifras reales (poder de compra); azul = dato de referencia.
  const hayBaja = tarjetas.some((t) => t.signo && t.v < 0);
  $("cifras-leyenda").innerHTML =
    `<span class="flecha-ley sube">↑</span> verde: mejora real del poder de compra (descontada la inflación)` +
    (hayBaja ? ` · <span class="flecha-ley baja">↓</span> rojo: pérdida real` : "") +
    ` · <span class="flecha-ley">↑</span> azul: dato de referencia, no indica mejora ni empeoramiento`;
  $("portada-fuente").textContent =
    `Promedio de ${ventana} frente al promedio de ${ANIO_REF}. Fuente: ${fuentesTxt} (consultado el ${consultado}); elaboración propia.`;

  // ---- capítulo 01
  $("salario-titulo").textContent = `Desde ${ANIO_REF}, el salario real ${subio(c.salario_real_var_pct)} ${pct(c.salario_real_var_pct)}`;
  $("salario-bajada").textContent =
    `Promedio de los últimos 12 meses con datos (${ventana}) frente al promedio de ${ANIO_REF}. En ese lapso, los salarios en pesos fueron ${pct(c.ims_nominal_var_pct)} ` +
    `${c.ims_nominal_var_pct >= 0 ? "más altos" : "más bajos"} que en ${ANIO_REF} y los precios ${subio(c.ipc_var_pct, false)} ` +
    `${pct(c.ipc_var_pct)}. Frente a ${ANIO_REF_2}, el salario real ${subio(c2.salario_real_var_pct)} ${pct(c2.salario_real_var_pct)}.`;
  $("salario-texto-smn").innerHTML =
    `La línea celeste es el <strong>salario mínimo nacional</strong>, que vale ${pesos(cifras.smn_vigente.importe)} ` +
    `desde ${mesLargo(cifras.smn_vigente.desde)}. Para compararlo en el tiempo se lo expresa en pesos de ` +
    `${mesLargo(meta.pesos_de)} con el IPC (cálculo propio): en los últimos doce meses promedió ` +
    `${pesos(cifras.smn_real_prom_reciente)} de ${mes(meta.pesos_de)}, ${pct(c.smn_real_var_pct)} ` +
    `${c.smn_real_var_pct >= 0 ? "más" : "menos"} que en ${ANIO_REF} en términos reales.`;
  $("salario-fuente").textContent =
    `Fuente: INE, Índice Medio de Salarios (salario real), Salario Mínimo Nacional e IPC (consultado el ${consultado}). ` +
    `Salario mínimo real: elaboración propia.`;

  graficoSalario(datos, {
    lienzo: $("lienzo-salario"), tooltip: $("tooltip"), selBase: $<HTMLSelectElement>("sel-base"),
    rango: $<HTMLInputElement>("rango-anio"), salidaAnio: $<HTMLOutputElement>("salida-anio"),
    btnPlay: $<HTMLButtonElement>("btn-play"), btnCompleta: $<HTMLButtonElement>("btn-completa"),
    nota: $("salario-nota-grafico"),
  });

  // ---- tabla y CSV
  const cols: Columna<Fila>[] = [
    ["Mes", (f) => mes(f.mes), (f) => f.mes],
    ["Salario real (jul-2008 = 100)", (f) => indice(f.salario_real), (f) => f.salario_real],
    ["Salario mínimo ($ del mes)", (f) => (f.smn_nominal == null ? "—" : pesos(f.smn_nominal)), (f) => f.smn_nominal ?? ""],
    [`Salario mínimo real ($ de ${mes(meta.pesos_de)})`, (f) => (f.smn_real == null ? "—" : pesos(f.smn_real)), (f) => f.smn_real ?? ""],
    ["IMS nominal (jul-2008 = 100)", (f) => sig(f.ims_nominal), (f) => f.ims_nominal],
    ["IPC (oct-2022 = 100)", (f) => sig(f.ipc), (f) => f.ipc],
  ];
  tablaYCsv(series, cols, $("tabla-salario"), $("btn-csv"), "salario_real_uruguay.csv");

  // ---- límites (fechas y meses salen de los datos)
  $("limite-smn").innerHTML =
    `<strong>El salario mínimo real es un cálculo propio.</strong> En cada mes se toma el último ajuste vigente y se ` +
    `lo divide por el IPC de ese mes. El último ajuste publicado rige desde ${mesLargo(cifras.smn_vigente.desde)} y se ` +
    `supone vigente hasta ${mesLargo(cifras.ultimo_mes)}, el último mes con IPC.`;
  $("limite-smn-desde").innerHTML =
    `<strong>Salario mínimo desde ${cifras.smn_desde.slice(0, 4)}.</strong> La serie anterior no se muestra hasta ` +
    `contrastarla con una segunda fuente.`;

  $("ipc-base").textContent = mesLargo(meta.ipc_base_actual);

  // ---- metodología
  $("metodo-calculos").innerHTML =
    `<strong>Salario real:</strong> serie publicada por el INE (julio 2008 = 100) en todos los meses menos dos. ` +
    `Como control, se la recalculó con el índice medio de salarios (IMS) nominal y el IPC, los dos del INE: ` +
    `<span class="formula">salario real = (IMS del mes ÷ IMS de julio 2008) ÷ (IPC del mes ÷ IPC de julio 2008) × 100</span>. ` +
    `Coincide en ${cine.coinciden} de ${cine.meses} meses (diferencia máxima ${pct(cine.dif_max_resto_pct, 2)}, por redondeo). ` +
    `En ${cine.diferencias.map((d) => mesLargo(d.mes)).join(" y ")} no coincide: en esos meses la variación del IMS y la del IPC ` +
    `que publica el INE son las mismas que salen de sus índices, y al mes siguiente la serie del INE vuelve a coincidir con el cálculo. ` +
    `En esos dos meses se usa IMS ÷ IPC (tabla «Diferencias conocidas»). ` +
    `<strong>Salario mínimo real:</strong> importe ` +
    `vigente en cada mes × IPC de ${mesLargo(meta.pesos_de)} ÷ IPC del mes. <strong>Variaciones:</strong> promedio de ` +
    `los últimos doce meses con datos (${ventana}) contra el promedio de un año calendario completo; comparar ciclos de ` +
    `doce meses evita el efecto de los meses de ajuste salarial. <strong>Año base:</strong> cada curva se divide por su ` +
    `promedio en el año elegido y se multiplica por 100. Datos generados el ${dia(meta.generado)}.`;
  $("tabla-diferencias").innerHTML = cine.diferencias.map((d) => `
    <tr><td>${mes(d.mes)}</td><td>${dec2(d.ine)}</td><td>${dec2(d.recalculado)}</td>
    <td>${d.dif >= 0 ? "+" : "−"}${dec2(Math.abs(d.dif))} (${pctSigno(d.dif_pct, 2)})</td></tr>`).join("");
  $("tabla-fuentes").innerHTML = meta.fuentes.map((f) => `
    <tr><td>${f.organismo}</td><td><a href="${encodeURI(f.url)}" rel="noopener">${f.titulo}</a></td>
    <td class="chico">${f.archivo}</td><td class="chico">${dia(f.consultado)}</td></tr>`).join("");


  // ---- capítulo 02 (después de la tabla de fuentes: le agrega sus filas)
  await capituloNafta(ANIO_REF, ANIO_REF_2).catch((e) => {
    console.error(e);
    $("nafta-titulo").textContent = "No se pudieron cargar los datos de la nafta.";
  });
  await capituloAlquiler().catch((e) => {
    console.error(e);
    $("alquiler-titulo").textContent = "No se pudieron cargar los datos del alquiler.";
  });
  await capituloCanasta().catch((e) => {
    console.error(e);
    $("canasta-titulo").textContent = "No se pudieron cargar los datos de la canasta.";
  });
  await capituloConclusion().catch((e) => {
    console.error(e);
    $("conclusion-titulo").textContent = "No se pudieron cargar los datos de la conclusión.";
  });
  // Con todos los textos puestos (y las fuentes cargadas), los gráficos recalculan su alto.
  await document.fonts.ready;
  window.dispatchEvent(new Event("pagina-lista"));
  // Si se entró con #capítulo, el navegador saltó antes de armar la página: se vuelve a ubicar.
  if (location.hash.length > 1) document.getElementById(location.hash.slice(1))?.scrollIntoView();
}

iniciar().catch((e) => {
  console.error(e);
  $("salario-titulo").textContent = "No se pudieron cargar los datos.";
});

// ---- Sobre mí y pie (textos de config.ts; no dependen de los datos)
function autorYPie() {
  const foto = $<HTMLImageElement>("autor-foto");
  foto.src = AUTOR.foto;
  foto.alt = AUTOR.fotoAlt;
  $("autor-nombre").textContent = AUTOR.nombre;
  $("autor-sub").textContent = AUTOR.subtitulo;
  $("autor-bio").textContent = AUTOR.texto;
  // Botones: ícono decorativo + texto visible (que es el nombre accesible).
  const boton = (id: string, href: string, icono: string, texto: string) => {
    const a = $<HTMLAnchorElement>(id);
    a.href = href;
    a.innerHTML = `${icono}<span>${texto}</span>`;
  };
  boton("autor-email", `mailto:${AUTOR.email}`, logoGmail(), AUTOR.email);
  boton("autor-linkedin", AUTOR.linkedin, logoLinkedin(), "LinkedIn");
  boton("autor-github", AUTOR.github, logoGithub(), "GitHub");
  // Pie: píldoras con ícono + texto; el botón GitHub lleva al repositorio del código.
  $("pie-autor").textContent = `Proyecto de ${AUTOR.nombre}`;
  boton("pie-email", `mailto:${AUTOR.email}`, iconoEmail(), AUTOR.email);
  boton("pie-linkedin", AUTOR.linkedin, iconoLinkedin(), "LinkedIn");
  boton("pie-github", AUTOR.github, iconoGithub(), "GitHub"); // perfil (el repo va en «Código en GitHub»)
  if (REPO_PUBLICO) {
    boton("pie-repo", AUTOR.repo, iconoGithub(), "Código en GitHub");
    $("pie-codigo").hidden = false;
  }
  $("pie-fuentes").innerHTML =
    `Datos oficiales: ${FUENTES_PIE.join(" · ")}. Elaboración propia. <a href="#metodologia">Ver todas las fuentes</a>`;
}
autorYPie();

// ---- Barra de progreso de lectura (decorativa): sigue el scroll sin retraso, una actualización por cuadro.
function progresoLectura() {
  const barra = $("progreso-barra");
  let pendiente = false;
  const actualizar = () => {
    pendiente = false;
    const total = document.documentElement.scrollHeight - window.innerHeight;
    const p = total > 0 ? Math.min(1, Math.max(0, window.scrollY / total)) : 0;
    barra.style.transform = `scaleX(${p})`;
  };
  const pedir = () => {
    if (!pendiente) { pendiente = true; requestAnimationFrame(actualizar); }
  };
  window.addEventListener("scroll", pedir, { passive: true });
  window.addEventListener("resize", pedir);
  window.addEventListener("pagina-lista", pedir);
  new ResizeObserver(pedir).observe(document.body); // el alto cambia cuando se arman los gráficos
  pedir();
}
progresoLectura();
