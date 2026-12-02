// Gráfico principal del capítulo 01: salario real y salario mínimo real,
// reindexados al año base que elige el usuario, con línea de tiempo y "play".
// Por defecto muestra desde 2010; "Ver serie completa" extiende solo el salario real
// (el salario mínimo se publica desde cifras.smn_desde).
import { bisector, extent, max, mean, min } from "d3-array";
import { axisBottom, axisLeft } from "d3-axis";
import { scaleLinear, scaleUtc } from "d3-scale";
import { pointer, select, type Selection } from "d3-selection";
import { line } from "d3-shape";
import { alCambiarAlto, altoGrafico } from "./alto";
import { indice, mes, pesos } from "./formato";
import type { DatosSalario, Fila } from "./tipos";

type Punto = { fecha: Date; f: Fila; sr: number; smn: number | null };
type SVG = Selection<SVGSVGElement, unknown, null, undefined>;

const fecha = (m: string) => new Date(Date.UTC(+m.slice(0, 4), +m.slice(5, 7) - 1, 1));
const entero = (v: number) => new Intl.NumberFormat("es-UY", { maximumFractionDigits: 0 }).format(v);
const SERIES = [
  { clave: "sr", nombre: ["Salario", "real"], clase: "serie-sr" },
  { clave: "smn", nombre: ["Salario mínimo", "real"], clase: "serie-smn" },
] as const;

export function graficoSalario(datos: DatosSalario, el: {
  lienzo: HTMLElement; tooltip: HTMLElement; selBase: HTMLSelectElement; rango: HTMLInputElement;
  salidaAnio: HTMLOutputElement; btnPlay: HTMLButtonElement; btnCompleta: HTMLButtonElement;
  nota: HTMLElement; notaMarcados: HTMLElement;
}) {
  const filas = datos.series;
  const anioIni = +filas[0].mes.slice(0, 4);
  const anioFin = +filas[filas.length - 1].mes.slice(0, 4);
  const anioSmn = +datos.cifras.smn_desde.slice(0, 4);
  const reducido = matchMedia("(prefers-reduced-motion: reduce)").matches;

  let completa = false;
  let base = anioSmn;
  let hasta = anioFin;
  let puntos: Punto[] = [];
  let foco: number | null = null;
  let timer: number | null = null;
  const desde = () => (completa ? anioIni : anioSmn);
  const conSmn = () => base >= anioSmn; // sin promedio del año base no se puede reindexar

  const svg: SVG = select(el.lienzo).append("svg").attr("role", "img").attr("tabindex", 0)
    .attr("aria-label", "Gráfico de líneas: salario real y salario mínimo real. Con las flechas se recorren los meses.");
  const capas = ["base", "ejes", "series", "etq", "foco"].map(() => svg.append("g"));
  const [gBase, gEjes, gSeries, gEtq, gFoco] = capas;
  const overlay = svg.append("rect").attr("fill", "transparent");

  function opcionesBase() {
    const anios = completa ? datos.cifras.anios_base_sr : datos.cifras.anios_base;
    if (!anios.includes(base)) base = anioSmn;
    el.selBase.replaceChildren(...anios.map((a) => new Option(String(a), String(a), a === base, a === base)));
    el.rango.min = String(desde()); el.rango.max = String(anioFin); el.rango.step = "1";
    setHasta(Math.max(hasta, desde()), false);
  }

  function recalcular() {
    const enBase = filas.filter((f) => +f.mes.slice(0, 4) === base);
    const bSr = mean(enBase, (f) => f.salario_real)!;
    const bSmn = conSmn() ? mean(enBase, (f) => f.smn_real ?? undefined)! : NaN;
    puntos = filas.filter((f) => +f.mes.slice(0, 4) >= desde()).map((f) => ({
      fecha: fecha(f.mes), f,
      sr: (f.salario_real / bSr) * 100,
      smn: f.smn_real == null || !conSmn() ? null : (f.smn_real / bSmn) * 100,
    }));
    el.nota.textContent =
      `Índices mensuales; el promedio del año base vale 100. El salario mínimo se muestra desde ${anioSmn}` +
      (conSmn() ? "." : `: con un año base anterior no se dibuja.`);
    el.notaMarcados.hidden = !completa;
  }

  function dibujar() {
    const ancho = el.lienzo.clientWidth;
    const angosto = ancho < 640;
    const alto = altoGrafico(el.lienzo, angosto);
    const m = { t: 40, r: angosto ? 108 : 176, b: 30, l: angosto ? 38 : 48 };
    svg.attr("viewBox", `0 0 ${ancho} ${alto}`).attr("width", ancho).attr("height", alto);

    const x = scaleUtc().domain(extent(puntos, (p) => p.fecha) as [Date, Date]).range([m.l, ancho - m.r]);
    const ys = puntos.flatMap((p) => (p.smn == null ? [p.sr] : [p.sr, p.smn]));
    const y = scaleLinear().domain([Math.min(min(ys)!, 100), Math.max(max(ys)!, 100)]).nice().range([alto - m.b, m.t]);
    const visibles = puntos.filter((p) => p.fecha.getUTCFullYear() <= hasta);

    // banda del año base y línea de referencia en 100
    gBase.selectAll("*").remove();
    const x0 = x(fecha(`${base}-01`)), x1 = x(fecha(`${base + 1}-01`));
    if (base >= desde()) gBase.append("rect").attr("class", "banda-base").attr("x", x0).attr("width", x1 - x0)
      .attr("y", m.t).attr("height", alto - m.b - m.t);
    gBase.append("line").attr("class", "linea-100").attr("x1", m.l).attr("x2", ancho - m.r).attr("y1", y(100)).attr("y2", y(100));

    // ejes: el 100 siempre es una marca y va destacado a la izquierda, fuera de las líneas
    gEjes.selectAll("*").remove();
    gEjes.append("text").attr("class", "titulo-eje").attr("x", 0).attr("y", 14).text("Índice (año base = 100)");
    gEjes.append("g").attr("class", "eje").attr("transform", `translate(0,${alto - m.b})`)
      .call(axisBottom(x).ticks(angosto ? 5 : 10).tickSizeOuter(0));
    const marcas = y.ticks(5).filter((v) => Math.abs(y(v) - y(100)) > 14).concat(100);
    gEjes.append("g").attr("class", "eje eje--y").attr("transform", `translate(${m.l},0)`)
      .call(axisLeft(y).tickValues(marcas).tickSize(-(ancho - m.l - m.r)).tickFormat((v) => entero(+v)))
      .call((g) => g.select(".domain").remove())
      .call((g) => g.selectAll<SVGGElement, number>(".tick").filter((v) => v === 100).classed("tick-100", true));

    // series: líneas sólidas
    gSeries.selectAll("*").remove();
    const val = (p: Punto, clave: string) => (clave === "sr" ? p.sr : p.smn);
    for (const s of SERIES) {
      const gen = line<Punto>().defined((p) => val(p, s.clave) != null).x((p) => x(p.fecha)).y((p) => y(val(p, s.clave)!));
      gSeries.append("path").datum(visibles).attr("class", `serie ${s.clase}`).attr("d", gen);
    }

    // etiquetas directas con valor, en el margen derecho (no se pisan con las líneas)
    gEtq.selectAll("*").remove();
    const etq = SERIES.flatMap((s) => {
      const ult = [...visibles].reverse().find((p) => val(p, s.clave) != null);
      return ult ? [{ s, v: val(ult, s.clave)!, y: y(val(ult, s.clave)!) }] : [];
    }).sort((a, b) => a.y - b.y);
    const sep = angosto ? 36 : 20;
    for (let i = 1; i < etq.length; i++) if (etq[i].y - etq[i - 1].y < sep) etq[i].y = etq[i - 1].y + sep;
    const xe = ancho - m.r + 10;
    for (const e of etq) {
      const t = gEtq.append("text").attr("class", `etq-serie ${e.s.clase}`).attr("x", xe)
        .attr("y", e.y + (angosto ? -4 : 4));
      if (angosto) {
        t.append("tspan").text(e.s.nombre[0]);
        t.append("tspan").attr("x", xe).attr("dy", "1.2em").text(`${e.s.nombre[1]} `);
      } else t.append("tspan").text(`${e.s.nombre.join(" ")} `);
      t.append("tspan").attr("class", "etq-valor").text(entero(e.v));
    }

    // tooltip con mouse, dedo o teclado
    overlay.attr("x", m.l).attr("y", m.t).attr("width", ancho - m.l - m.r).attr("height", alto - m.b - m.t)
      .on("pointermove", (ev: PointerEvent) => mostrar(bisector((p: Punto) => p.fecha).center(visibles, x.invert(pointer(ev, svg.node())[0]))))
      .on("pointerleave", () => mostrar(null));

    function mostrar(i: number | null) {
      foco = i;
      gFoco.selectAll("*").remove();
      if (i == null || !visibles[i]) { el.tooltip.hidden = true; return; }
      const p = visibles[i];
      const cx = x(p.fecha);
      gFoco.append("line").attr("class", "linea-foco").attr("x1", cx).attr("x2", cx).attr("y1", m.t).attr("y2", alto - m.b);
      gFoco.append("circle").attr("class", "punto-foco serie-sr").attr("cx", cx).attr("cy", y(p.sr)).attr("r", 4.5);
      if (p.smn != null) gFoco.append("circle").attr("class", "punto-foco serie-smn").attr("cx", cx).attr("cy", y(p.smn)).attr("r", 4.5);
      el.tooltip.innerHTML = `
        <p class="tt-mes">${mes(p.f.mes)}</p>
        <p><span class="tt-marca serie-sr"></span>Salario real <strong>${indice(p.sr)}</strong></p>
        ${p.smn != null ? `<p><span class="tt-marca serie-smn"></span>Salario mínimo real <strong>${indice(p.smn)}</strong></p>
        <p class="tt-chico">Salario mínimo: ${pesos(p.f.smn_nominal!)} de ese mes = ${pesos(p.f.smn_real!)} de ${mes(datos.meta.pesos_de)}</p>` : ""}
        ${p.f.nota ? `<p class="tt-chico">Mes [sin verificar]: el valor oficial no coincide con índice de salarios ÷ IPC.</p>` : ""}
        <p class="tt-chico">Índice, promedio ${base} = 100</p>`;
      el.tooltip.hidden = false;
      const caja = el.lienzo.getBoundingClientRect();
      const tw = el.tooltip.offsetWidth;
      const izq = cx + 14 + tw > ancho ? cx - tw - 14 : cx + 14;
      el.tooltip.style.left = `${Math.max(8, caja.left + window.scrollX + izq)}px`;
      el.tooltip.style.top = `${caja.top + window.scrollY + m.t + 8}px`;
    }

    svg.on("keydown", (ev: KeyboardEvent) => {
      const n = visibles.length;
      const mov: Record<string, number> = { ArrowLeft: -1, ArrowRight: 1, PageDown: -12, PageUp: 12 };
      if (ev.key in mov) foco = Math.min(n - 1, Math.max(0, (foco ?? n - 1) + mov[ev.key]));
      else if (ev.key === "Home") foco = 0;
      else if (ev.key === "End") foco = n - 1;
      else if (ev.key === "Escape") foco = null;
      else return;
      ev.preventDefault();
      mostrar(foco);
    });
    // Foco con teclado: en vez de un recuadro, se muestra el marcador (último mes o el elegido antes).
    svg.on("focus", () => { if ((svg.node() as Element).matches(":focus-visible")) mostrar(foco ?? visibles.length - 1); });
    svg.on("blur", () => mostrar(null));
  }

  // ---- línea de tiempo
  function setHasta(a: number, redibujar = true) {
    hasta = a; el.rango.value = String(a); el.salidaAnio.value = String(a);
    if (redibujar) dibujar();
  }
  function parar() {
    if (timer != null) clearInterval(timer);
    timer = null;
    el.btnPlay.setAttribute("aria-pressed", "false");
    el.btnPlay.querySelector(".boton__icono")!.textContent = "▶";
    el.btnPlay.querySelector(".boton__texto")!.textContent = "Reproducir";
  }
  function reproducir() {
    if (reducido) { setHasta(anioFin); return; } // sin animación automática
    if (hasta >= anioFin) setHasta(desde() + 1);
    el.btnPlay.setAttribute("aria-pressed", "true");
    el.btnPlay.querySelector(".boton__icono")!.textContent = "❚❚";
    el.btnPlay.querySelector(".boton__texto")!.textContent = "Pausar";
    timer = window.setInterval(() => (hasta >= anioFin ? parar() : setHasta(hasta + 1)), completa ? 140 : 450);
  }

  el.btnPlay.addEventListener("click", () => (timer != null ? parar() : reproducir()));
  el.rango.addEventListener("input", () => { parar(); setHasta(+el.rango.value); });
  el.selBase.addEventListener("change", () => { base = +el.selBase.value; recalcular(); dibujar(); });
  el.btnCompleta.addEventListener("click", () => {
    parar();
    completa = !completa;
    el.btnCompleta.setAttribute("aria-pressed", String(completa));
    el.btnCompleta.textContent = completa ? `Ver desde ${anioSmn}` : "Ver serie completa";
    opcionesBase(); recalcular(); dibujar();
  });
  new ResizeObserver(() => dibujar()).observe(el.lienzo);
  alCambiarAlto(dibujar);

  opcionesBase();
  recalcular();
  dibujar();
}
