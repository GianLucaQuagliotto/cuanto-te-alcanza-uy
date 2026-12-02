// Gráfico de líneas genérico (capítulo 03): una o varias series mensuales, cada una con sus propios
// meses (las series del panel del INE no se unen: cada una se dibuja por separado). Mismo esquema
// visual que los gráficos de los capítulos 01 y 02: ejes, etiqueta directa con valor, tooltip,
// teclado (flechas, Inicio, Fin, Esc) y línea de tiempo con "play" opcional.
import { bisector, extent, max, merge, min } from "d3-array";
import { axisBottom, axisLeft } from "d3-axis";
import { scaleLinear, scaleUtc } from "d3-scale";
import { pointer, select } from "d3-selection";
import { line } from "d3-shape";
import { alCambiarAlto, altoGrafico } from "./alto";
import { mes } from "./formato";

export type SerieLinea = { id: string; nombre: string; clase: string; puntos: { mes: string; v: number }[] };
export type ConfigLineas = {
  series: SerieLinea[];
  eje: string;
  fmt: (v: number) => string;
  fmtEje?: (v: number) => string;
  ref100?: boolean; // índice: eje alrededor de 100 y línea de referencia
  desdeCero?: boolean;
  extraTooltip?: (m: string) => string;
  descripcion: string; // aria-label
};
type Elementos = {
  lienzo: HTMLElement; tooltip: HTMLElement;
  rango?: HTMLInputElement; salidaAnio?: HTMLOutputElement; btnPlay?: HTMLButtonElement;
};

// Parte un texto en renglones de hasta n caracteres (por palabras).
const partir = (texto: string, n: number) => texto.split(" ").reduce<string[]>((rs, p) => {
  const u = rs.length - 1;
  if (u >= 0 && (rs[u] + " " + p).length <= n) rs[u] += " " + p; else rs.push(p);
  return rs;
}, []);
const fecha = (m: string) => new Date(Date.UTC(+m.slice(0, 4), +m.slice(5, 7) - 1, 1));

export function graficoLineas(el: Elementos, inicial: ConfigLineas) {
  let cfg = inicial;
  let hasta = Infinity;
  let foco: number | null = null;
  let timer: number | null = null;
  const reducido = matchMedia("(prefers-reduced-motion: reduce)").matches;

  const svg = select(el.lienzo).append("svg").attr("role", "img").attr("tabindex", 0);
  const [gBase, gEjes, gSerie, gEtq, gFoco] = ["base", "ejes", "series", "etq", "foco"].map(() => svg.append("g"));
  const overlay = svg.append("rect").attr("fill", "transparent");

  const anios = () => {
    const ms = merge<{ mes: string }>(cfg.series.map((s) => s.puntos)).map((p) => +p.mes.slice(0, 4));
    return [min(ms)!, max(ms)!];
  };

  function dibujar() {
    const ancho = el.lienzo.clientWidth;
    const angosto = ancho < 640;
    const alto = altoGrafico(el.lienzo, angosto);
    const mg = { t: 40, r: angosto ? 92 : 150, b: 30, l: angosto ? 44 : 54 };
    svg.attr("viewBox", `0 0 ${ancho} ${alto}`).attr("width", ancho).attr("height", alto)
      .attr("aria-label", `${cfg.descripcion} Con las flechas se recorren los meses.`);

    const todos = merge<{ mes: string; v: number }>(cfg.series.map((s) => s.puntos));
    const x = scaleUtc().domain(extent(todos, (p) => fecha(p.mes)) as [Date, Date]).range([mg.l, ancho - mg.r]);
    // Sin ref100 ni desdeCero, el eje se ajusta a los datos con un pequeño respiro arriba y abajo.
    const vMin = min(todos, (p) => p.v)!, vMax = max(todos, (p) => p.v)!, aire = (vMax - vMin) * 0.06;
    const lo = cfg.ref100 ? Math.min(vMin, 100) : cfg.desdeCero ? 0 : vMin - aire;
    const hi = cfg.ref100 ? Math.max(vMax, 100) : cfg.desdeCero ? vMax : vMax + aire;
    const y = scaleLinear().domain([lo, hi]).range([alto - mg.b, mg.t]);
    if (cfg.ref100 || cfg.desdeCero) y.nice();
    const vis = cfg.series.map((s) => ({ ...s, puntos: s.puntos.filter((p) => +p.mes.slice(0, 4) <= hasta) }));
    const mesesVis = [...new Set(merge<{ mes: string }>(vis.map((s) => s.puntos)).map((p) => p.mes))].sort();

    gBase.selectAll("*").remove();
    if (cfg.ref100) gBase.append("line").attr("class", "linea-100").attr("x1", mg.l).attr("x2", ancho - mg.r).attr("y1", y(100)).attr("y2", y(100));

    gEjes.selectAll("*").remove();
    gEjes.append("text").attr("class", "titulo-eje").attr("x", 0).attr("y", 14).text(cfg.eje);
    gEjes.append("g").attr("class", "eje").attr("transform", `translate(0,${alto - mg.b})`)
      .call(axisBottom(x).ticks(angosto ? 4 : 8).tickSizeOuter(0));
    gEjes.append("g").attr("class", "eje eje--y").attr("transform", `translate(${mg.l},0)`)
      .call(axisLeft(y).ticks(5).tickSize(-(ancho - mg.l - mg.r)).tickFormat((v) => (cfg.fmtEje ?? cfg.fmt)(+v)))
      .call((g) => g.select(".domain").remove())
      .call((g) => g.selectAll<SVGGElement, number>(".tick").filter((v) => !!cfg.ref100 && v === 100).classed("tick-100", true));

    gSerie.selectAll("*").remove();
    gEtq.selectAll("*").remove();
    // Etiqueta directa: último valor visible + nombre, en el margen derecho. Se ordenan por altura y se
    // separan lo justo para no pisarse; si una queda lejos de su punto, una línea guía las une.
    const INTERLINEA = 17;
    const xEtq = ancho - mg.r + 10;
    const etiquetas = vis.filter((s) => s.puntos.length).map((s) => {
      gSerie.append("path").datum(s.puntos).attr("class", `serie ${s.clase}`)
        .attr("d", line<{ mes: string; v: number }>().x((p) => x(fecha(p.mes))).y((p) => y(p.v)));
      const ult = s.puntos[s.puntos.length - 1];
      // En pantallas angostas el margen no alcanza para el mes (está en el tooltip) y el nombre se parte en renglones.
      const largo = `${s.nombre} · ${mes(ult.mes)}`;
      const nombre = angosto ? partir(s.nombre, 12) : largo.length <= 22 ? [largo] : [s.nombre, mes(ult.mes)];
      return { s, ult, py: y(ult.v), renglones: [cfg.fmt(ult.v), ...nombre], arriba: 0 };
    }).sort((a, b) => a.py - b.py);
    let piso = mg.t - 12;
    for (const e of etiquetas) { e.arriba = Math.max(e.py - 12, piso); piso = e.arriba + e.renglones.length * INTERLINEA + 6; }
    const exceso = piso - 6 - (alto - mg.b);
    if (exceso > 0) for (const e of etiquetas) e.arriba -= exceso;
    for (const e of etiquetas) {
      const ty = e.arriba + 12; // línea de base del valor
      const t = gEtq.append("text").attr("class", `etq-serie ${e.s.clase}`).attr("x", xEtq).attr("y", ty);
      e.renglones.forEach((r, i) => t.append("tspan").attr("class", i === 0 ? "etq-valor" : null)
        .attr("x", xEtq).attr("dy", i === 0 ? 0 : INTERLINEA).text(r));
      const px = x(fecha(e.ult.mes));
      if (px < ancho - mg.r - 4 || Math.abs(ty - 4 - e.py) > 6) {
        gEtq.append("line").attr("class", "linea-guia").attr("x1", px).attr("x2", xEtq - 4).attr("y1", e.py).attr("y2", ty - 4);
      }
    }

    overlay.attr("x", mg.l).attr("y", mg.t).attr("width", ancho - mg.l - mg.r).attr("height", alto - mg.b - mg.t)
      .on("pointermove", (ev: PointerEvent) => {
        const f = x.invert(pointer(ev, svg.node())[0]);
        mostrar(bisector((m: string) => fecha(m)).center(mesesVis, f));
      })
      .on("pointerleave", () => mostrar(null));

    function mostrar(i: number | null) {
      foco = i;
      gFoco.selectAll("*").remove();
      if (i == null || !mesesVis[i]) { el.tooltip.hidden = true; return; }
      const m = mesesVis[i];
      const cx = x(fecha(m));
      gFoco.append("line").attr("class", "linea-foco").attr("x1", cx).attr("x2", cx).attr("y1", mg.t).attr("y2", alto - mg.b);
      const filas = vis.map((s) => ({ s, p: s.puntos.find((p) => p.mes === m) })).filter((d) => d.p);
      for (const { s, p } of filas) gFoco.append("circle").attr("class", `punto-foco ${s.clase}`).attr("cx", cx).attr("cy", y(p!.v)).attr("r", 4.5);
      el.tooltip.innerHTML = `<p class="tt-mes">${mes(m)}</p>` +
        filas.map(({ s, p }) => `<p><span class="tt-marca ${s.clase}"></span>${s.nombre} <strong>${cfg.fmt(p!.v)}</strong></p>`).join("") +
        (cfg.extraTooltip ? cfg.extraTooltip(m) : "");
      el.tooltip.hidden = false;
      const caja = el.lienzo.getBoundingClientRect();
      const tw = el.tooltip.offsetWidth;
      const izq = cx + 14 + tw > ancho ? cx - tw - 14 : cx + 14;
      el.tooltip.style.left = `${Math.max(8, caja.left + window.scrollX + izq)}px`;
      el.tooltip.style.top = `${caja.top + window.scrollY + mg.t + 8}px`;
    }

    svg.on("keydown", (ev: KeyboardEvent) => {
      const n = mesesVis.length;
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
    svg.on("focus", () => { if ((svg.node() as Element).matches(":focus-visible")) mostrar(foco ?? mesesVis.length - 1); });
    svg.on("blur", () => mostrar(null));
  }

  // ---- línea de tiempo (opcional)
  function setHasta(a: number) {
    hasta = a;
    if (el.rango) el.rango.value = String(a);
    if (el.salidaAnio) el.salidaAnio.value = String(a);
    dibujar();
  }
  function parar() {
    if (timer != null) clearInterval(timer);
    timer = null;
    if (!el.btnPlay) return;
    el.btnPlay.setAttribute("aria-pressed", "false");
    el.btnPlay.querySelector(".boton__icono")!.textContent = "▶";
    el.btnPlay.querySelector(".boton__texto")!.textContent = "Reproducir";
  }
  function reproducir() {
    const [a0, a1] = anios();
    if (reducido) { setHasta(a1); return; }
    if (hasta >= a1) setHasta(a0 + 1);
    el.btnPlay!.setAttribute("aria-pressed", "true");
    el.btnPlay!.querySelector(".boton__icono")!.textContent = "❚❚";
    el.btnPlay!.querySelector(".boton__texto")!.textContent = "Pausar";
    timer = window.setInterval(() => (hasta >= a1 ? parar() : setHasta(hasta + 1)), 450);
  }
  function configurarRango() {
    const [a0, a1] = anios();
    if (el.rango) { el.rango.min = String(a0 + 1); el.rango.max = String(a1); el.rango.step = "1"; }
    setHasta(a1);
  }
  el.btnPlay?.addEventListener("click", () => (timer != null ? parar() : reproducir()));
  el.rango?.addEventListener("input", () => { parar(); setHasta(+el.rango!.value); });
  new ResizeObserver(() => dibujar()).observe(el.lienzo);
  alCambiarAlto(dibujar);
  configurarRango();

  return {
    actualizar(nueva: ConfigLineas) { parar(); cfg = nueva; configurarRango(); },
  };
}
