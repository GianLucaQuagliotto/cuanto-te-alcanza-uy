// Gráfico principal del capítulo 01: salario real y salario mínimo real,
// reindexados al año base que elige el usuario, con línea de tiempo y "play".
import { bisector, extent, max, mean, min } from "d3-array";
import { axisBottom, axisLeft } from "d3-axis";
import { scaleLinear, scaleUtc } from "d3-scale";
import { pointer, select, type Selection } from "d3-selection";
import { line } from "d3-shape";
import { indice, mes, pesos } from "./formato";
import type { DatosSalario, Fila } from "./tipos";

type Punto = { fecha: Date; f: Fila; sr: number; smn: number | null };
type SVG = Selection<SVGSVGElement, unknown, null, undefined>;

const fecha = (m: string) => new Date(Date.UTC(+m.slice(0, 4), +m.slice(5, 7) - 1, 1));
const SERIES = [
  { clave: "sr", nombre: "Salario real", detalle: "INE", clase: "serie-sr" },
  { clave: "smn", nombre: "Salario mínimo real", detalle: "cálculo propio", clase: "serie-smn" },
] as const;

export function graficoSalario(datos: DatosSalario, opciones: {
  lienzo: HTMLElement; tooltip: HTMLElement; selBase: HTMLSelectElement;
  rango: HTMLInputElement; salidaAnio: HTMLOutputElement; btnPlay: HTMLButtonElement;
  baseInicial: number;
}) {
  const { lienzo, tooltip, selBase, rango, salidaAnio, btnPlay } = opciones;
  const filas = datos.series;
  const anio0 = +filas[0].mes.slice(0, 4);
  const anio1 = +filas[filas.length - 1].mes.slice(0, 4);
  const reducido = matchMedia("(prefers-reduced-motion: reduce)").matches;

  let base = opciones.baseInicial;
  let hasta = anio1; // último año dibujado
  let puntos: Punto[] = [];
  let foco: number | null = null; // índice del mes con tooltip
  let timer: number | null = null;

  // ---- controles
  for (const a of datos.cifras.anios_base) selBase.add(new Option(String(a), String(a), a === base, a === base));
  rango.min = String(anio0); rango.max = String(anio1); rango.step = "1"; rango.value = String(hasta);
  salidaAnio.value = String(hasta);

  const svg: SVG = select(lienzo).append("svg")
    .attr("role", "img").attr("tabindex", 0)
    .attr("aria-label", "Gráfico de líneas: salario real y salario mínimo real. Con las flechas se recorren los meses.");
  const gBase = svg.append("g"), gEjes = svg.append("g"), gSeries = svg.append("g"), gAnot = svg.append("g"), gFoco = svg.append("g");
  const overlay = svg.append("rect").attr("fill", "transparent");

  // ---- datos reindexados: promedio del año base = 100
  function recalcular() {
    const enBase = filas.filter((f) => +f.mes.slice(0, 4) === base);
    const bSr = mean(enBase, (f) => f.salario_real)!;
    const bSmn = mean(enBase, (f) => f.smn_real ?? undefined)!;
    puntos = filas.map((f) => ({
      fecha: fecha(f.mes), f,
      sr: (f.salario_real / bSr) * 100,
      smn: f.smn_real == null ? null : (f.smn_real / bSmn) * 100,
    }));
  }

  function dibujar() {
    const ancho = lienzo.clientWidth;
    const angosto = ancho < 640;
    const alto = angosto ? 340 : 440;
    const m = { t: 16, r: angosto ? 12 : 150, b: 30, l: 40 };
    svg.attr("viewBox", `0 0 ${ancho} ${alto}`).attr("width", ancho).attr("height", alto);

    const x = scaleUtc().domain(extent(puntos, (p) => p.fecha) as [Date, Date]).range([m.l, ancho - m.r]);
    const ys = puntos.flatMap((p) => (p.smn == null ? [p.sr] : [p.sr, p.smn]));
    const y = scaleLinear().domain([Math.min(min(ys)!, 100), Math.max(max(ys)!, 100)]).nice().range([alto - m.b, m.t]);
    const visibles = puntos.filter((p) => p.fecha.getUTCFullYear() <= hasta);

    // banda del año base y línea de 100
    gBase.selectAll("*").remove();
    gBase.append("rect").attr("class", "banda-base")
      .attr("x", x(fecha(`${base}-01`))).attr("width", x(fecha(`${base + 1}-01`)) - x(fecha(`${base}-01`)))
      .attr("y", m.t).attr("height", alto - m.b - m.t);
    gBase.append("line").attr("class", "linea-100").attr("x1", m.l).attr("x2", ancho - m.r).attr("y1", y(100)).attr("y2", y(100));
    gBase.append("text").attr("class", "etq-mono").attr("x", m.l + 4).attr("y", y(100) - 6).text(`Promedio ${base} = 100`);

    // ejes
    gEjes.selectAll("*").remove();
    gEjes.append("g").attr("class", "eje").attr("transform", `translate(0,${alto - m.b})`)
      .call(axisBottom(x).ticks(angosto ? 5 : 10).tickSizeOuter(0));
    gEjes.append("g").attr("class", "eje eje--y").attr("transform", `translate(${m.l},0)`)
      .call(axisLeft(y).ticks(6).tickSize(-(ancho - m.l - m.r)).tickFormat((v) => indice(+v).replace(",0", "")))
      .call((g) => g.select(".domain").remove());

    // series
    gSeries.selectAll("*").remove();
    const etiquetas: { y: number; x: number; s: (typeof SERIES)[number] }[] = [];
    for (const s of SERIES) {
      const val = (p: Punto) => (s.clave === "sr" ? p.sr : p.smn);
      const gen = line<Punto>().defined((p) => val(p) != null).x((p) => x(p.fecha)).y((p) => y(val(p)!));
      gSeries.append("path").datum(visibles).attr("class", `serie ${s.clase}`).attr("d", gen);
      const ult = [...visibles].reverse().find((p) => val(p) != null);
      if (ult) etiquetas.push({ x: x(ult.fecha), y: y(val(ult)!), s });
    }
    // etiquetado directo, sin superponerse
    etiquetas.sort((a, b) => a.y - b.y);
    for (let i = 1; i < etiquetas.length; i++) if (etiquetas[i].y - etiquetas[i - 1].y < 34) etiquetas[i].y = etiquetas[i - 1].y + 34;
    for (const e of etiquetas) {
      const t = gSeries.append("text").attr("class", `etq-serie ${e.s.clase}`)
        .attr("x", angosto ? e.x - 4 : e.x + 8).attr("y", angosto ? e.y - 22 : e.y - 4)
        .attr("text-anchor", angosto ? "end" : "start");
      t.append("tspan").text(e.s.nombre);
      t.append("tspan").attr("class", "etq-detalle").attr("x", angosto ? e.x - 4 : e.x + 8).attr("dy", "1.15em").text(e.s.detalle);
    }

    // anotaciones verificables: máximo, mínimo y meses marcados de la serie oficial
    gAnot.selectAll("*").remove();
    const anot = [
      { m: datos.cifras.salario_real_max.mes, txt: "Máximo de la serie", arriba: true },
      { m: datos.cifras.salario_real_min.mes, txt: "Mínimo de la serie", arriba: false },
    ];
    for (const a of anot) {
      const p = puntos.find((q) => q.f.mes === a.m);
      if (!p || p.fecha.getUTCFullYear() > hasta) continue;
      const cx = x(p.fecha), cy = y(p.sr);
      gAnot.append("circle").attr("class", "punto-anot").attr("cx", cx).attr("cy", cy).attr("r", 3.5);
      const t = gAnot.append("text").attr("class", "etq-mono").attr("x", cx + 7).attr("y", a.arriba ? cy - 6 : cy + 16);
      t.text(`${a.txt}: ${mes(a.m)}`);
    }
    for (const p of visibles.filter((q) => q.f.nota)) {
      gAnot.append("circle").attr("class", "punto-marcado").attr("cx", x(p.fecha)).attr("cy", y(p.sr)).attr("r", 4)
        .append("title").text(`${mes(p.f.mes)}: ${p.f.nota}`);
    }

    // interacción: tooltip con el mouse, el dedo o el teclado
    overlay.attr("x", m.l).attr("y", m.t).attr("width", ancho - m.l - m.r).attr("height", alto - m.b - m.t)
      .on("pointermove", (ev: PointerEvent) => {
        const [px] = pointer(ev, svg.node());
        const i = bisector((p: Punto) => p.fecha).center(visibles, x.invert(px));
        mostrar(i);
      })
      .on("pointerleave", () => mostrar(null));

    function mostrar(i: number | null) {
      foco = i;
      gFoco.selectAll("*").remove();
      if (i == null || !visibles[i]) { tooltip.hidden = true; return; }
      const p = visibles[i];
      const cx = x(p.fecha);
      gFoco.append("line").attr("class", "linea-foco").attr("x1", cx).attr("x2", cx).attr("y1", m.t).attr("y2", alto - m.b);
      gFoco.append("circle").attr("class", "punto-foco serie-sr").attr("cx", cx).attr("cy", y(p.sr)).attr("r", 4.5);
      if (p.smn != null) gFoco.append("circle").attr("class", "punto-foco serie-smn").attr("cx", cx).attr("cy", y(p.smn)).attr("r", 4.5);
      const pesosDe = mes(datos.meta.pesos_de);
      tooltip.innerHTML = `
        <p class="tt-mes">${mes(p.f.mes)}</p>
        <p><span class="tt-marca serie-sr"></span>Salario real <strong>${indice(p.sr)}</strong></p>
        ${p.smn != null ? `<p><span class="tt-marca serie-smn"></span>Salario mínimo real <strong>${indice(p.smn)}</strong></p>
        <p class="tt-chico">Salario mínimo: ${pesos(p.f.smn_nominal!)} de ese mes = ${pesos(p.f.smn_real!)} de ${pesosDe}</p>` : ""}
        ${p.f.nota ? `<p class="tt-nota">Mes marcado: el valor oficial no coincide con el cálculo índice de salarios ÷ IPC [sin verificar].</p>` : ""}
        <p class="tt-chico">Índice, promedio ${base} = 100</p>`;
      tooltip.hidden = false;
      const caja = lienzo.getBoundingClientRect();
      const tw = tooltip.offsetWidth;
      let left = caja.left + window.scrollX + cx + 14;
      if (cx + 14 + tw > ancho) left = caja.left + window.scrollX + cx - tw - 14;
      tooltip.style.left = `${Math.max(8, left)}px`;
      tooltip.style.top = `${caja.top + window.scrollY + m.t + 8}px`;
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
    svg.on("blur", () => mostrar(null));
  }

  // ---- play
  function setHasta(a: number) {
    hasta = a; rango.value = String(a); salidaAnio.value = String(a);
    dibujar();
  }
  function parar() {
    if (timer != null) clearInterval(timer);
    timer = null;
    btnPlay.setAttribute("aria-pressed", "false");
    btnPlay.querySelector(".boton__icono")!.textContent = "▶";
    btnPlay.querySelector(".boton__texto")!.textContent = "Reproducir";
  }
  function reproducir() {
    if (reducido) { setHasta(anio1); return; } // sin animación automática
    if (hasta >= anio1) setHasta(anio0 + 1);
    btnPlay.setAttribute("aria-pressed", "true");
    btnPlay.querySelector(".boton__icono")!.textContent = "❚❚";
    btnPlay.querySelector(".boton__texto")!.textContent = "Pausar";
    timer = window.setInterval(() => (hasta >= anio1 ? parar() : setHasta(hasta + 1)), 140);
  }

  btnPlay.addEventListener("click", () => (timer != null ? parar() : reproducir()));
  rango.addEventListener("input", () => { parar(); setHasta(+rango.value); });
  selBase.addEventListener("change", () => { base = +selBase.value; recalcular(); dibujar(); });
  new ResizeObserver(() => dibujar()).observe(lienzo);

  recalcular();
  dibujar();
}
