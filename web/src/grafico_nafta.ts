// Gráfico del capítulo 02: una métrica de la nafta por vez (precio real, litros por salario
// mínimo o poder de compra del salario medio), con línea de tiempo y "play".
// Mismo esquema visual que el gráfico del capítulo 01 (ejes, etiqueta directa, tooltip, teclado).
import { bisector, extent, max, mean, min } from "d3-array";
import { axisBottom, axisLeft } from "d3-axis";
import { scaleLinear, scaleUtc } from "d3-scale";
import { pointer, select } from "d3-selection";
import { line } from "d3-shape";
import { alCambiarAlto, altoGrafico } from "./alto";
import { indice, mes, pesos, pesosLitro } from "./formato";
import type { DatosNafta, FilaNafta } from "./tipos";

export type Metrica = "precio_real" | "litros_smn" | "poder";
type Punto = { fecha: Date; f: FilaNafta; v: number };

const fecha = (m: string) => new Date(Date.UTC(+m.slice(0, 4), +m.slice(5, 7) - 1, 1));
const entero = (v: number) => new Intl.NumberFormat("es-UY", { maximumFractionDigits: 0 }).format(v);

export function graficoNafta(datos: DatosNafta, anioRef: number, el: {
  lienzo: HTMLElement; tooltip: HTMLElement; selMetrica: HTMLSelectElement; rango: HTMLInputElement;
  salidaAnio: HTMLOutputElement; btnPlay: HTMLButtonElement; btnCompleta: HTMLButtonElement;
  nota: HTMLElement; rotulo: HTMLElement;
}) {
  const filas = datos.series;
  const pesosDe = mes(datos.meta.pesos_de);
  const anioFin = +filas[filas.length - 1].mes.slice(0, 4);
  const reducido = matchMedia("(prefers-reduced-motion: reduce)").matches;
  // Por defecto el gráfico arranca en DESDE_CORTO (desde ahí el precio se contrasta con el IPC);
  // "Ver serie completa" muestra desde el primer año de ANCAP, una sola fuente.
  const anioIni = +filas[0].mes.slice(0, 4);
  const DESDE_CORTO = +datos.cifras.contraste_ipc.desde.slice(0, 4);
  // Poder de compra del salario medio en nafta = salario real ÷ precio real. Misma definición que las
  // cifras (cociente de promedios): base = promedio del salario real de anioRef ÷ promedio del precio real.
  const enRef = filas.filter((f) => +f.mes.slice(0, 4) === anioRef);
  const basePoder = mean(enRef, (f) => f.salario_real)! / mean(enRef, (f) => f.precio_real)!;

  const METRICAS: Record<Metrica, {
    nombre: string; eje: string; valor: (f: FilaNafta) => number | null; fmt: (v: number) => string;
    largo: boolean; ref100: boolean; nota: string;
  }> = {
    precio_real: {
      nombre: "Precio real", eje: `$ por litro, en pesos de ${pesosDe}`, valor: (f) => f.precio_real,
      fmt: (v) => pesos(v), largo: true, ref100: false,
      nota: `Nafta súper de ANCAP, promedio de cada mes, llevada a pesos de ${pesosDe} con el IPC del INE (cálculo propio).`,
    },
    litros_smn: {
      nombre: "Litros", eje: "Litros por salario mínimo", valor: (f) => f.litros_smn, fmt: (v) => entero(v),
      largo: false, ref100: false,
      nota: `Salario mínimo nacional vigente en el mes ÷ precio del litro de nafta súper (cálculo propio). Se muestra desde ${datos.cifras.smn_desde.slice(0, 4)}.`,
    },
    poder: {
      nombre: "Poder de compra", eje: `Índice (${anioRef} = 100)`, valor: (f) => (f.salario_real / f.precio_real / basePoder) * 100,
      fmt: (v) => indice(v), largo: true, ref100: true,
      nota: `Salario real del INE ÷ precio real de la nafta súper (cálculo propio): cuánta nafta compra el salario promedio. Por encima de 100, compra más litros que en ${anioRef}.`,
    },
  };

  let metrica: Metrica = el.selMetrica.value as Metrica;
  let hasta = anioFin;
  let puntos: Punto[] = [];
  let foco: number | null = null;
  let timer: number | null = null;
  let completa = false;
  const desde = () => (completa && METRICAS[metrica].largo ? anioIni : DESDE_CORTO);

  const svg = select(el.lienzo).append("svg").attr("role", "img").attr("tabindex", 0);
  const [gBase, gEjes, gSerie, gEtq, gFoco] = ["base", "ejes", "series", "etq", "foco"].map(() => svg.append("g"));
  const overlay = svg.append("rect").attr("fill", "transparent");

  function recalcular() {
    const m = METRICAS[metrica];
    puntos = filas.filter((f) => +f.mes.slice(0, 4) >= desde() && m.valor(f) != null)
      .map((f) => ({ fecha: fecha(f.mes), f, v: m.valor(f)! }));
    el.nota.textContent = m.nota;
    el.btnCompleta.hidden = !m.largo;
    el.rotulo.hidden = !(completa && m.largo);
    svg.attr("aria-label", `Gráfico de líneas: ${m.eje}. Con las flechas se recorren los meses.`);
    el.rango.min = String(desde()); el.rango.max = String(anioFin); el.rango.step = "1";
    setHasta(Math.max(hasta, desde() + 1), false);
  }

  function dibujar() {
    const m = METRICAS[metrica];
    const ancho = el.lienzo.clientWidth;
    const angosto = ancho < 640;
    const alto = altoGrafico(el.lienzo, angosto);
    const mg = { t: 40, r: angosto ? 84 : 132, b: 30, l: angosto ? 44 : 54 };
    svg.attr("viewBox", `0 0 ${ancho} ${alto}`).attr("width", ancho).attr("height", alto);

    const x = scaleUtc().domain(extent(puntos, (p) => p.fecha) as [Date, Date]).range([mg.l, ancho - mg.r]);
    // Magnitudes absolutas (pesos, litros) desde 0; el índice, alrededor de 100.
    const lo = m.ref100 ? Math.min(min(puntos, (p) => p.v)!, 100) : 0;
    const hi = m.ref100 ? Math.max(max(puntos, (p) => p.v)!, 100) : max(puntos, (p) => p.v)!;
    const y = scaleLinear().domain([lo, hi]).nice().range([alto - mg.b, mg.t]);
    const visibles = puntos.filter((p) => p.fecha.getUTCFullYear() <= hasta);

    gBase.selectAll("*").remove();
    if (m.ref100) gBase.append("line").attr("class", "linea-100").attr("x1", mg.l).attr("x2", ancho - mg.r).attr("y1", y(100)).attr("y2", y(100));

    gEjes.selectAll("*").remove();
    gEjes.append("text").attr("class", "titulo-eje").attr("x", 0).attr("y", 14).text(m.eje);
    gEjes.append("g").attr("class", "eje").attr("transform", `translate(0,${alto - mg.b})`)
      .call(axisBottom(x).ticks(angosto ? 5 : 10).tickSizeOuter(0));
    gEjes.append("g").attr("class", "eje eje--y").attr("transform", `translate(${mg.l},0)`)
      .call(axisLeft(y).ticks(5).tickSize(-(ancho - mg.l - mg.r)).tickFormat((v) => entero(+v)))
      .call((g) => g.select(".domain").remove())
      .call((g) => g.selectAll<SVGGElement, number>(".tick").filter((v) => m.ref100 && v === 100).classed("tick-100", true));

    gSerie.selectAll("*").remove();
    gSerie.append("path").datum(visibles).attr("class", "serie serie-sr")
      .attr("d", line<Punto>().x((p) => x(p.fecha)).y((p) => y(p.v)));

    gEtq.selectAll("*").remove();
    const ult = visibles[visibles.length - 1];
    if (ult) {
      const t = gEtq.append("text").attr("class", "etq-serie serie-sr").attr("x", ancho - mg.r + 10).attr("y", y(ult.v) + 4);
      t.append("tspan").attr("class", "etq-valor").text(m.fmt(ult.v));
      t.append("tspan").attr("x", ancho - mg.r + 10).attr("dy", "1.3em").text(mes(ult.f.mes));
    }

    overlay.attr("x", mg.l).attr("y", mg.t).attr("width", ancho - mg.l - mg.r).attr("height", alto - mg.b - mg.t)
      .on("pointermove", (ev: PointerEvent) => mostrar(bisector((p: Punto) => p.fecha).center(visibles, x.invert(pointer(ev, svg.node())[0]))))
      .on("pointerleave", () => mostrar(null));

    function mostrar(i: number | null) {
      foco = i;
      gFoco.selectAll("*").remove();
      if (i == null || !visibles[i]) { el.tooltip.hidden = true; return; }
      const p = visibles[i];
      const cx = x(p.fecha);
      gFoco.append("line").attr("class", "linea-foco").attr("x1", cx).attr("x2", cx).attr("y1", mg.t).attr("y2", alto - mg.b);
      gFoco.append("circle").attr("class", "punto-foco serie-sr").attr("cx", cx).attr("cy", y(p.v)).attr("r", 4.5);
      const nominal = p.f.precio_nominal >= 1 ? pesosLitro(p.f.precio_nominal) : `$${p.f.precio_nominal.toLocaleString("es-UY", { maximumSignificantDigits: 3 })}`;
      el.tooltip.innerHTML = `
        <p class="tt-mes">${mes(p.f.mes)}</p>
        <p><span class="tt-marca serie-sr"></span>${m.eje.split(",")[0]} <strong>${m.fmt(p.v)}</strong></p>
        <p class="tt-chico">Litro de nafta súper: ${nominal} de ese mes = ${pesosLitro(p.f.precio_real)} de ${pesosDe}</p>
        ${p.f.litros_smn != null ? `<p class="tt-chico">Un salario mínimo compraba ${entero(p.f.litros_smn)} litros</p>` : ""}
        ${p.f.nota && metrica === "poder" ? `<p class="tt-chico">Mes [sin verificar]: el salario real oficial no coincide con índice de salarios ÷ IPC.</p>` : ""}`;
      el.tooltip.hidden = false;
      const caja = el.lienzo.getBoundingClientRect();
      const tw = el.tooltip.offsetWidth;
      const izq = cx + 14 + tw > ancho ? cx - tw - 14 : cx + 14;
      el.tooltip.style.left = `${Math.max(8, caja.left + window.scrollX + izq)}px`;
      el.tooltip.style.top = `${caja.top + window.scrollY + mg.t + 8}px`;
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
    if (reducido) { setHasta(anioFin); return; }
    if (hasta >= anioFin) setHasta(desde() + 1);
    el.btnPlay.setAttribute("aria-pressed", "true");
    el.btnPlay.querySelector(".boton__icono")!.textContent = "❚❚";
    el.btnPlay.querySelector(".boton__texto")!.textContent = "Pausar";
    const paso = anioFin - desde() > 30 ? 160 : 450;
    timer = window.setInterval(() => (hasta >= anioFin ? parar() : setHasta(hasta + 1)), paso);
  }

  el.btnPlay.addEventListener("click", () => (timer != null ? parar() : reproducir()));
  el.rango.addEventListener("input", () => { parar(); setHasta(+el.rango.value); });
  el.selMetrica.addEventListener("change", () => { parar(); metrica = el.selMetrica.value as Metrica; recalcular(); dibujar(); });
  el.btnCompleta.addEventListener("click", () => {
    parar();
    completa = !completa;
    el.btnCompleta.setAttribute("aria-pressed", String(completa));
    el.btnCompleta.textContent = completa ? `Ver desde ${DESDE_CORTO}` : `Ver serie completa (desde ${anioIni})`;
    recalcular(); dibujar();
  });
  el.btnCompleta.textContent = `Ver serie completa (desde ${anioIni})`;
  new ResizeObserver(() => dibujar()).observe(el.lienzo);
  alCambiarAlto(dibujar);

  recalcular();
  dibujar();
}
