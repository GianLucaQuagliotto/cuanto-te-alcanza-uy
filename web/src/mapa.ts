// Mapa por departamento (capítulo 03): coroplético con hover (tooltip), click o Enter (ficha del
// departamento) y un ranking en barras al lado, que sirve también como alternativa al mapa.
// Polígonos: límites departamentales de la IDE (ver scripts/exportar_web.py, mapa_web).
import { max, min } from "d3-array";
import { geoMercator, geoPath } from "d3-geo";
import { scaleLinear, scaleLog } from "d3-scale";
import { select } from "d3-selection";
import type { DeptoAlquiler } from "./tipos";

export type MetricaMapa = { clave: keyof DeptoAlquiler; nombre: string; fmt: (v: number) => string; log?: boolean };
type Geo = { type: "FeatureCollection"; features: { type: "Feature"; properties: { codigo_depto: string; departamento: string }; geometry: GeoJSON.Polygon }[] };

// Escala secuencial de la paleta (celeste claro -> marino), sin grises.
const COLORES = ["#dce8f6", "#87abdb", "#1f5fa8", "#0b1f3a"];

export function mapaDepartamentos(geo: Geo, datos: DeptoAlquiler[], el: {
  lienzo: HTMLElement; ranking: HTMLElement; ficha: HTMLElement; leyenda: HTMLElement; tooltip: HTMLElement;
  selMetrica: HTMLSelectElement; metricas: Record<string, MetricaMapa>;
  textoFicha: (d: DeptoAlquiler) => string; textoTotal: string;
}) {
  const porCod = new Map(datos.map((d) => [d.codigo_depto, d]));
  let metrica = el.metricas[el.selMetrica.value];
  let elegido: string | null = null;

  const svg = select(el.lienzo).append("svg").attr("role", "group").attr("aria-label", "Mapa de Uruguay por departamento");
  const gDeptos = svg.append("g");

  function escala() {
    const vals = datos.filter((d) => d.codigo_depto !== "00").map((d) => +d[metrica.clave]);
    const dom = [min(vals)!, max(vals)!];
    const paso = (i: number) => (metrica.log ? dom[0] * (dom[1] / dom[0]) ** (i / 3) : dom[0] + ((dom[1] - dom[0]) * i) / 3);
    const s = (metrica.log ? scaleLog() : scaleLinear()).domain([0, 1, 2, 3].map(paso)).range(COLORES as never[]).clamp(true);
    return { color: (v: number) => s(v) as unknown as string, dom };
  }

  function elegir(cod: string | null) {
    elegido = cod;
    gDeptos.selectAll<SVGPathElement, Geo["features"][number]>("path").classed("depto--elegido", (f) => f.properties.codigo_depto === cod);
    el.ranking.querySelectorAll<HTMLButtonElement>("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.cod === cod)));
    const d = cod ? porCod.get(cod) : null;
    el.ficha.innerHTML = d ? el.textoFicha(d) : el.textoTotal;
  }

  function tooltip(ev: MouseEvent | null, cod: string | null) {
    if (!ev || !cod) { el.tooltip.hidden = true; return; }
    const d = porCod.get(cod)!;
    el.tooltip.innerHTML = `<p class="tt-mes">${d.departamento}</p><p>${metrica.nombre}: <strong>${metrica.fmt(+d[metrica.clave])}</strong></p>`;
    el.tooltip.hidden = false;
    el.tooltip.style.left = `${ev.pageX + 14}px`;
    el.tooltip.style.top = `${ev.pageY + 14}px`;
  }

  function dibujar() {
    const ancho = el.lienzo.clientWidth;
    const alto = Math.round(ancho * 0.92);
    svg.attr("viewBox", `0 0 ${ancho} ${alto}`).attr("width", ancho).attr("height", alto);
    const proy = geoMercator().fitExtent([[8, 8], [ancho - 8, alto - 8]], geo as never);
    const camino = geoPath(proy);
    const { color, dom } = escala();
    gDeptos.selectAll<SVGPathElement, Geo["features"][number]>("path")
      .data(geo.features, (f) => f.properties.codigo_depto)
      .join((e) => e.append("path").attr("class", "depto").attr("tabindex", 0).attr("role", "button")
        .on("pointermove", (ev: PointerEvent, f) => tooltip(ev, f.properties.codigo_depto))
        .on("pointerleave", () => tooltip(null, null))
        .on("click", (_, f) => elegir(elegido === f.properties.codigo_depto ? null : f.properties.codigo_depto))
        .on("keydown", (ev: KeyboardEvent, f) => {
          if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); elegir(f.properties.codigo_depto); }
          if (ev.key === "Escape") elegir(null);
        }))
      .attr("d", (f) => camino(f as never))
      .attr("fill", (f) => color(+porCod.get(f.properties.codigo_depto)![metrica.clave]))
      .attr("aria-label", (f) => {
        const d = porCod.get(f.properties.codigo_depto)!;
        return `${d.departamento}: ${metrica.nombre.toLowerCase()} ${metrica.fmt(+d[metrica.clave])}`;
      })
      .classed("depto--elegido", (f) => f.properties.codigo_depto === elegido);

    // Leyenda: degradé con los extremos reales de los 19 departamentos.
    el.leyenda.innerHTML = `<span class="leyenda-mapa__titulo">${metrica.nombre}</span>
      <span class="leyenda-mapa__barra" style="background:linear-gradient(90deg,${COLORES.join(",")})"></span>
      <span class="leyenda-mapa__ext"><span>${metrica.fmt(dom[0])}</span><span>${metrica.fmt(dom[1])}</span></span>
      ${metrica.log ? `<span class="leyenda-mapa__nota">Escala logarítmica: Montevideo concentra la mayoría de los contratos.</span>` : ""}`;

    // Ranking (de mayor a menor), con barra proporcional al valor.
    const orden = datos.filter((d) => d.codigo_depto !== "00").sort((a, b) => +b[metrica.clave] - +a[metrica.clave]);
    const tope = +orden[0][metrica.clave];
    el.ranking.innerHTML = `<ol>${orden.map((d) => `
      <li><button type="button" data-cod="${d.codigo_depto}" aria-pressed="${d.codigo_depto === elegido}">
        <span class="rk__nombre">${d.departamento}</span>
        <span class="rk__barra"><span style="width:${(+d[metrica.clave] / tope) * 100}%;background:${color(+d[metrica.clave])}"></span></span>
        <span class="rk__valor">${metrica.fmt(+d[metrica.clave])}</span>
      </button></li>`).join("")}</ol>`;
    el.ranking.querySelectorAll<HTMLButtonElement>("button").forEach((b) => {
      b.addEventListener("click", () => elegir(elegido === b.dataset.cod ? null : b.dataset.cod!));
      b.addEventListener("mouseenter", () => gDeptos.selectAll<SVGPathElement, Geo["features"][number]>("path").classed("depto--foco", (f) => f.properties.codigo_depto === b.dataset.cod));
      b.addEventListener("mouseleave", () => gDeptos.selectAll("path").classed("depto--foco", false));
    });
  }

  el.selMetrica.addEventListener("change", () => { metrica = el.metricas[el.selMetrica.value]; dibujar(); });
  new ResizeObserver(() => dibujar()).observe(el.lienzo);
  dibujar();
  elegir(null);
}
