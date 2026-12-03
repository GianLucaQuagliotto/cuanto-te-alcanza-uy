// 05 Conclusión — «¿Cuánto te alcanza hoy?». Todas las cifras, el titular y los signos salen de conclusion.json
// (armado por exportar_web.py con claves de los cuatro capítulos y controlado en chequeos.py). Acá solo se da formato.
import { indice, mes, pct, pctSigno, pesos } from "./formato";
import type { DatosConclusion, FilaConclusion } from "./tipos";

const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;
const entero = (v: number) => new Intl.NumberFormat("es-UY", { maximumFractionDigits: 0 }).format(v);
const unDec = (v: number) => new Intl.NumberFormat("es-UY", { minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(v);
const masMenos = (v: number) => (v >= 0 ? "más" : "menos");

function valorHoy(h: NonNullable<FilaConclusion["hoy"]>) {
  switch (h.unidad) {
    case "indice": return indice(h.valor);
    case "pesos": return pesos(h.valor);
    case "litros": return `${entero(h.valor)} L`;
    case "horas": return `${unDec(h.valor)} h`;
    case "fraccion_pct": return pct(h.valor);
  }
}

export async function capituloConclusion() {
  const d: DatosConclusion = await (await fetch(`${import.meta.env.BASE_URL}data/conclusion.json`)).json();
  const F = Object.fromEntries(d.filas.map((f) => [f.id, f])) as Record<string, FilaConclusion>;
  const x = d.extra;
  const ventana = `${mes(d.ventana_reciente.desde)} a ${mes(d.ventana_reciente.hasta)}`;
  const comp = (id: string, i: number) => F[id].comp[i]!;
  const v = (id: string, i: number) => comp(id, i).var_pct;
  const anio = (id: string, i: number) => comp(id, i).anio;

  // ---- titular y bajada
  $("conclusion-titulo").textContent = d.titular;
  $("conclusion-bajada").textContent =
    `Hoy es el promedio de ${ventana}. Seis datos para resumir los cuatro capítulos y, abajo, todos los indicadores frente al año que elijas.`;

  // ---- 6 tarjetas «Lo que muestran los datos» (cifras de conclusion.json; color = mejora o pérdida)
  const L = F.litros_smn, ch = F.canasta_horas;
  const smMas = v("smn_real", 0) > v("salario_real", 0);
  const tarjeta = (cifra: string, mejora: boolean, texto: string, ancla: string, cap: string) =>
    `<li class="tarjeta"><p class="tarjeta__cifra ${mejora ? "sube" : "baja"}">${cifra}</p>` +
    `<p class="tarjeta__texto">${texto}</p><a class="tarjeta__enlace" href="#${ancla}">Capítulo ${cap}</a></li>`;
  const frente2 = (id: string) => `Frente a ${anio(id, 1)}: ${pctSigno(v(id, 1))}.`;
  $("conclusion-tarjetas").innerHTML = [
    tarjeta(pctSigno(v("salario_real", 0)), comp("salario_real", 0).mejora,
      `Salario real promedio frente a ${anio("salario_real", 0)}: lo que se puede comprar con el sueldo promedio. ${frente2("salario_real")}`,
      "salario", "01"),
    tarjeta(pctSigno(v("smn_real", 0)), comp("smn_real", 0).mejora,
      `Salario mínimo real frente a ${anio("smn_real", 0)}${smMas ? ": subió más que el salario promedio" : ""}. ${frente2("smn_real")}`,
      "salario", "01"),
    tarjeta(`${entero(L.hoy!.valor)} L`, comp("litros_smn", 0).mejora,
      `De nafta súper por mes con un salario mínimo: ${pct(v("litros_smn", 0))} ${masMenos(v("litros_smn", 0))} que en ` +
      `${anio("litros_smn", 0)} (${entero(comp("litros_smn", 0).valor_anio!)} L). Frente a ${anio("litros_smn", 1)}: ${pctSigno(v("litros_smn", 1))}.`,
      "nafta", "02"),
    tarjeta(pctSigno(v("alquiler_poder", 0)), comp("alquiler_poder", 0).mejora,
      `Alquiler que paga el salario promedio frente a ${anio("alquiler_poder", 0)} (índice del IPC). ${frente2("alquiler_poder")} ` +
      `Un alquiler con garantía registrada es el ${pct(F.alquiler_garantia.hoy!.valor, 0)} de un salario mínimo (${mes(x.panel_ultimo_mes)}).`,
      "alquiler", "03"),
    tarjeta(`${unDec(ch.hoy!.valor)} h`, comp("canasta_horas", 0).mejora,
      `De trabajo con salario mínimo para la canasta básica de alimentos de una persona en Montevideo. En ` +
      `${anio("canasta_horas", 0)} eran ${unDec(comp("canasta_horas", 0).valor_anio!)} h y en ${anio("canasta_horas", 1)}, ` +
      `${unDec(comp("canasta_horas", 1).valor_anio!)} h.`, "canasta", "04"),
    tarjeta(pctSigno(v("alimentos_poder", 0)), comp("alimentos_poder", 0).mejora,
      `Comida que paga el salario promedio frente a ${anio("alimentos_poder", 0)} (IPC de alimentos). ${frente2("alimentos_poder")}`,
      "canasta", "04"),
  ].join("");

  // ---- vista única: todos los indicadores frente al año elegido
  const sel = d.selector;
  const selAnio = $<HTMLSelectElement>("sel-conclusion");
  selAnio.replaceChildren(...[...sel.anios].reverse().map((a) => new Option(String(a), String(a), a === sel.inicial, a === sel.inicial)));
  const atajos = $("conclusion-atajos");
  atajos.innerHTML = sel.atajos.map((a) => `<button type="button" class="boton boton--sec" data-anio="${a}" aria-pressed="false">${a}</button>`).join("");
  // Primer año completo de cada indicador (sale de los datos): explica el «—» en la propia fila.
  const desde = (id: string) => Math.min(...Object.keys(sel.indicadores.find((i) => i.id === id)!.var_pct).map(Number));
  const unidadHoy = (f: FilaConclusion) => (f.hoy ? valorHoy(f.hoy) : `<span class="sin-dato">solo variación</span>`);
  function tabla() {
    const a = selAnio.value;
    const cols = ["Indicador", `Hoy (${ventana})`, `Frente a ${a}`];
    const filas = sel.indicadores.map((ind) => {
      const f = F[ind.id];
      const vp = ind.var_pct[a];
      const celda = vp === undefined
        ? `<span class="sin-dato">—</span><span class="chico">Disponible desde ${desde(ind.id)}</span>`
        : `<span class="conc-celda"><span class="conc-var conc-var--grande ${ind.mejora[a] ? "sube" : "baja"}">` +
          `<span class="flecha" aria-hidden="true">${vp >= 0 ? "↑" : "↓"}</span>${pctSigno(vp)}</span>` +
          `<span class="visual-oculto">${ind.mejora[a] ? " (mejora)" : " (empeora)"}</span></span>`;
      return `<tr><th scope="row"><a href="#${f.ancla}">${f.indicador}</a><span class="chico">${f.detalle}</span></th>` +
        `<td data-et="${cols[1]}">${unidadHoy(f)}</td><td data-et="${cols[2]}">${celda}</td></tr>`;
    }).join("");
    $("tabla-conclusion").innerHTML =
      `<thead><tr>${cols.map((c) => `<th scope="col">${c}</th>`).join("")}</tr></thead><tbody>${filas}</tbody>`;
    for (const b of atajos.querySelectorAll<HTMLButtonElement>("button")) b.setAttribute("aria-pressed", String(b.dataset.anio === a));
  }
  selAnio.addEventListener("change", tabla);
  atajos.addEventListener("click", (ev) => {
    const b = (ev.target as HTMLElement).closest<HTMLButtonElement>("button[data-anio]");
    if (b) { selAnio.value = b.dataset.anio!; tabla(); }
  });
  tabla();
  $("conclusion-leyenda").innerHTML =
    `<span class="flecha-ley sube">↑↓</span> verde: mejora del poder de compra · ` +
    `<span class="flecha-ley baja">↑↓</span> rojo: pérdida. En horas de trabajo, bajar es mejora. ` +
    `«—»: ese indicador no tiene datos de los 12 meses del año elegido.`;
  $("conclusion-fuente").textContent = "Fuente: INE, ANCAP e IMPO; elaboración propia.";
}
