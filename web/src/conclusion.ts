// 05 Conclusión — «¿Cuánto te alcanza hoy?». Todas las cifras, el titular y los signos salen de conclusion.json
// (armado por exportar_web.py con claves de los cuatro capítulos y controlado en chequeos.py). Acá solo se da formato.
import { indice, mes, mesLargo, pct, pctSigno, pesos } from "./formato";
import type { CompConclusion, DatosConclusion, FilaConclusion } from "./tipos";

const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;
const entero = (v: number) => new Intl.NumberFormat("es-UY", { maximumFractionDigits: 0 }).format(v);
const unDec = (v: number) => new Intl.NumberFormat("es-UY", { minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(v);
const mayor = (v: number) => (v >= 0 ? "mayor" : "menor");
const masMenos = (v: number) => (v >= 0 ? "más" : "menos");
const lista = (xs: string[]) => (xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} y ${xs[xs.length - 1]}`);

function valorHoy(h: NonNullable<FilaConclusion["hoy"]>) {
  switch (h.unidad) {
    case "indice": return indice(h.valor);
    case "pesos": return pesos(h.valor);
    case "litros": return `${entero(h.valor)} L`;
    case "horas": return `${unDec(h.valor)} h`;
    case "fraccion_pct": return pct(h.valor);
  }
}
const valorAnio = (f: FilaConclusion, c: CompConclusion) =>
  c.valor_anio === null ? "" : f.hoy?.unidad === "litros" ? `${entero(c.valor_anio)} L` : `${unDec(c.valor_anio)} h`;

export async function capituloConclusion() {
  const d: DatosConclusion = await (await fetch(`${import.meta.env.BASE_URL}data/conclusion.json`)).json();
  const F = Object.fromEntries(d.filas.map((f) => [f.id, f])) as Record<string, FilaConclusion>;
  const x = d.extra;
  const ventana = `${mes(d.ventana_reciente.desde)} a ${mes(d.ventana_reciente.hasta)}`;
  // Años de las dos columnas (el de la primera puede ser 2011 o 2016 según el capítulo: se aclara en la celda).
  const [A1, A2] = [0, 1].map((i) => Math.min(...d.filas.flatMap((f) => (f.comp[i] ? [f.comp[i]!.anio] : []))));
  const v = (id: string, i: number) => F[id].comp[i]!.var_pct;
  const anio = (id: string, i: number) => F[id].comp[i]!.anio;

  // ---- titular y bajada
  $("conclusion-titulo").textContent = d.titular;
  $("conclusion-bajada").textContent =
    `Las cifras centrales de los cuatro capítulos: el promedio de ${ventana} frente al promedio de ${A1} y al de ${A2}. ` +
    `Alquiler y comida se comparan desde ${anio("alquiler_poder", 0)}, el primer año completo de esos índices, y la ` +
    `canasta en horas desde ${anio("canasta_horas", 0)}, el primer año de su serie.`;

  // ---- tabla (una fila por indicador; en el celular cada fila se apila con sus rótulos)
  const cols = ["Indicador", `Hoy (${ventana})`, `Frente a ${A1}`, `Frente a ${A2}`, "Capítulo"];
  const celdaComp = (f: FilaConclusion, c: CompConclusion | null, anioCol: number, et: string) => {
    if (!c) return `<td data-et="${et}"><span class="sin-dato">—</span></td>`;
    const desde = c.anio !== anioCol ? `<span class="chico">frente a ${c.anio}</span>` : "";
    const va = c.valor_anio !== null ? `<span class="chico">${valorAnio(f, c)} en ${c.anio}</span>` : "";
    return `<td data-et="${et}"><span class="conc-var ${c.mejora ? "sube" : "baja"}">` +
      `<span class="flecha" aria-hidden="true">${c.var_pct >= 0 ? "↑" : "↓"}</span>${pctSigno(c.var_pct)}</span>` +
      `<span class="visual-oculto">${c.mejora ? " (mejora)" : " (empeora)"}</span>${desde}${va}</td>`;
  };
  const filas = d.filas.map((f) => {
    const hoy = f.hoy
      ? `${valorHoy(f.hoy)}${f.hoy.periodo.mes ? `<span class="chico">${mes(f.hoy.periodo.mes)}, un solo mes</span>` : ""}`
      : `<span class="sin-dato">solo variación</span>`;
    return `<tr>
      <th scope="row"><a href="#${f.ancla}">${f.indicador}</a><span class="chico">${f.detalle}</span></th>
      <td data-et="${cols[1]}">${hoy}</td>
      ${celdaComp(f, f.comp[0], A1, cols[2])}
      ${celdaComp(f, f.comp[1], A2, cols[3])}
      <td data-et="${cols[4]}"><a href="#${f.ancla}">${f.cap}</a></td></tr>`;
  }).join("");
  $("tabla-conclusion").innerHTML =
    `<thead><tr>${cols.map((c) => `<th scope="col">${c}</th>`).join("")}</tr></thead><tbody>${filas}</tbody>`;
  $("conclusion-leyenda").innerHTML =
    `<span class="flecha-ley sube">↑↓</span> verde: mejora del poder de compra · ` +
    `<span class="flecha-ley baja">↑↓</span> rojo: pérdida. La flecha indica si la cifra sube o baja; ` +
    `en horas de trabajo y en % del salario, bajar es mejora. «—»: no hay dato comparable.`;
  $("conclusion-fuente").textContent =
    `Fuente: INE (salarios, IPC, alquileres, canasta básica de alimentos), ANCAP y decretos del salario mínimo (IMPO); ` +
    `elaboración propia. Cada cifra es la del capítulo indicado; variaciones = cociente de promedios.`;

  // ---- frases: una por capítulo + síntesis (signos y palabras salen de los datos)
  const sr = [v("salario_real", 0), v("salario_real", 1)], sm = [v("smn_real", 0), v("smn_real", 1)];
  const smMas = sm[0] > sr[0] && sm[1] > sr[1];
  const L = F.litros_smn, Lc = L.comp as CompConclusion[];
  const ch = F.canasta_horas;
  const rub = d.filas.filter((f) => f.rubro);
  const menores = rub.every((f) => Math.abs(f.comp[1]!.var_pct) < Math.abs(f.comp[0]!.var_pct));
  const frase = (cap: string, ancla: string, txt: string) =>
    `<p><strong><a href="#${ancla}">${cap}</a>.</strong> ${txt}</p>`;
  $("conclusion-frases").innerHTML = [
    frase("Salario (01)", "salario",
      `El salario real promedio de ${ventana} es ${pct(sr[0])} ${mayor(sr[0])} que el promedio de ${anio("salario_real", 0)} ` +
      `y ${pct(sr[1])} ${mayor(sr[1])} que el de ${anio("salario_real", 1)}. ` +
      (smMas ? "El salario mínimo real subió más: " : "El salario mínimo real: ") +
      `${pctSigno(sm[0])} frente a ${anio("smn_real", 0)} y ${pctSigno(sm[1])} frente a ${anio("smn_real", 1)}.`),
    frase("Nafta (02)", "nafta",
      `De ${ventana}, un salario mínimo compró en promedio ${entero(L.hoy!.valor)} litros de nafta súper por mes: ` +
      `${pct(Lc[0].var_pct)} ${masMenos(Lc[0].var_pct)} que en ${Lc[0].anio} (${entero(Lc[0].valor_anio!)} litros) y ` +
      `${pct(Lc[1].var_pct)} ${masMenos(Lc[1].var_pct)} que en ${Lc[1].anio} (${entero(Lc[1].valor_anio!)} litros). ` +
      `Con el salario promedio, el poder de compra en nafta es ${pct(v("nafta_poder", 0))} ${mayor(v("nafta_poder", 0))} ` +
      `que en ${anio("nafta_poder", 0)} y ${pct(v("nafta_poder", 1))} ${mayor(v("nafta_poder", 1))} que en ${anio("nafta_poder", 1)}.`),
    frase("Alquiler (03)", "alquiler",
      `Comparado con el índice de alquiler del IPC, el salario promedio de ${ventana} rinde ` +
      `${pct(v("alquiler_poder", 0))} ${masMenos(v("alquiler_poder", 0))} que en ${anio("alquiler_poder", 0)} y ` +
      `${pct(v("alquiler_poder", 1))} ${masMenos(v("alquiler_poder", 1))} que en ${anio("alquiler_poder", 1)}. ` +
      `En ${mesLargo(x.panel_ultimo_mes)}, un alquiler con garantía registrada promedió ${pesos(x.panel_precio_total)}: ` +
      `el ${pct(F.alquiler_garantia.hoy!.valor)} de un salario mínimo.`),
    frase("Comida (04)", "canasta",
      `De ${ventana}, la canasta básica de alimentos (INE) de una persona en Montevideo costó en promedio el ` +
      `${pct(x.cba_pct_smn_reciente)} de un salario mínimo (${unDec(ch.hoy!.valor)} horas de trabajo, con el supuesto de ` +
      `${x.horas_mes_supuesto} horas por mes), frente a ${pct(x.cba_pct_smn_base)} en ${ch.comp[0]!.anio} y ` +
      `${pct(x.cba_pct_smn_2020)} en ${ch.comp[1]!.anio}. Medido con el IPC de alimentos, el salario promedio rinde ` +
      `${pct(v("alimentos_poder", 0))} ${masMenos(v("alimentos_poder", 0))} que en ${anio("alimentos_poder", 0)} y ` +
      `${pct(v("alimentos_poder", 1))} ${masMenos(v("alimentos_poder", 1))} que en ${anio("alimentos_poder", 1)}.`),
    frase("Síntesis", "conclusion",
      `Poder de compra del salario promedio frente a comienzos de la década de 2010: ` +
      lista(rub.map((f) => `${pctSigno(f.comp[0]!.var_pct)} en ${f.rubro}` +
        (f.comp[0]!.anio !== A1 ? ` (frente a ${f.comp[0]!.anio})` : ""))) + `. ` +
      `Frente a ${A2}${menores ? ", las diferencias son más chicas" : ""}: ` +
      lista([...rub].sort((a, b) => b.comp[1]!.var_pct - a.comp[1]!.var_pct)
        .map((f) => `${pctSigno(f.comp[1]!.var_pct)} en ${f.rubro}`)) + `.`),
  ].join("");

  // ---- qué no dice este análisis (alineado con «Límites»)
  $("conclusion-limites").textContent =
    `Estas cifras son promedios, y los promedios no son personas: a algunos sectores y hogares les fue mejor y a otros peor. ` +
    `El salario promedio sale del índice del INE, que cubre solo el trabajo formal en relación de dependencia (sin ` +
    `informales ni zafrales) y mide el salario líquido. Los precios son los de la canasta de un hogar promedio del IPC, ` +
    `no los de cada hogar. El alquiler en pesos sale de un panel de garantías registradas: no es todo el mercado, ` +
    `promedia contratos vigentes firmados en distintos años y no mide el precio de los contratos nuevos. La canasta ` +
    `básica de alimentos (INE) es un piso (la línea de indigencia), no lo que gasta un hogar. Las horas de trabajo ` +
    `suponen ${x.horas_mes_supuesto} horas por mes. Alquiler y comida se comparan con ${anio("alquiler_poder", 0)}, ` +
    `no con ${A1}, y la canasta en pesos existe desde ${x.cba_desde.slice(0, 4)}. Estos datos describen cuánto ` +
    `cambiaron salarios y precios, no por qué cambiaron, y no dicen nada de lo que va a pasar.`;
}
