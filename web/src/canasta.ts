// Capítulo 04 — Canasta. Todas las cifras salen de canasta.json.
// Dos fuentes del INE que no se mezclan: la Canasta Básica Alimentaria (CBA, pesos, metodología 2017, desde
// 2016) y el IPC de "Alimentos y bebidas no alcohólicas" (índice, desde dic-2010).
import { mean } from "d3-array";
import { dia, indice, mes, mesLargo, nombreMes, pct, pctSigno, pesos } from "./formato";
import { graficoLineas, type ConfigLineas } from "./grafico_lineas";
import { tablaYCsv, type Columna } from "./tabla";
import type { DatosCanasta, FilaCba } from "./tipos";

const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;
const entero = (v: number) => new Intl.NumberFormat("es-UY", { maximumFractionDigits: 0 }).format(v);
const unDec = (v: number) => new Intl.NumberFormat("es-UY", { minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(v);
const masMenos = (v: number) => (v >= 0 ? "más" : "menos");
const REGION = { mvd: "Montevideo", int: "el Interior" } as const;

export async function capituloCanasta() {
  const datos: DatosCanasta = await (await fetch(`${import.meta.env.BASE_URL}data/canasta.json`)).json();
  const { cifras, meta } = datos;
  const c = cifras.cba, m = c.mvd, i = c.int, doc = cifras.doc;
  const H = c.horas_mes_supuesto;
  const ci = cifras.ipc;
  const [A1, A2] = Object.keys(ci.comparaciones).sort();
  const p1 = ci.comparaciones[A1], p2 = ci.comparaciones[A2];
  const consultado = dia(meta.fuentes[0].consultado);
  const ventanaCba = `${mes(c.ventana_reciente.desde)} a ${mes(c.ventana_reciente.hasta)}`;
  const ventanaIpc = `${mes(ci.ventana_reciente.desde)} a ${mes(ci.ventana_reciente.hasta)}`;

  // ---- titular y bajada
  $("canasta-titulo").textContent =
    `La canasta básica de alimentos (INE) de una persona en Montevideo costó ${pesos(m.cba)} en ${mesLargo(c.ultimo_mes)}: ` +
    `${entero(m.horas_smn)} horas de trabajo con el salario mínimo`;
  $("canasta-bajada").textContent =
    `Las horas son una estimación con un supuesto: ${H} horas de trabajo por mes (unas ${entero((H * 12) / 52)} por semana). ` +
    `Es la Canasta Básica Alimentaria del INE, el valor de la línea de indigencia: los alimentos que cubren ${entero(doc.kcal_dia)} ` +
    `kilocalorías por día, según lo que consume un grupo de hogares de referencia. En ${mesLargo(c.ultimo_mes)} equivale al ` +
    `${pct(m.pct_smn)} de un salario mínimo (${pesos(c.smn)}); en el Interior cuesta ${pesos(i.cba)}, el ${pct(i.pct_smn)}. ` +
    `En los últimos 12 meses (${ventanaCba}) la canasta de Montevideo fue en promedio el ${pct(m.pct_smn_reciente)} de un salario mínimo, ` +
    `contra el ${pct(m.pct_smn_base)} en el promedio de ${c.anio_base}. Según el IPC, en los últimos 12 meses (${ventanaIpc}) el salario ` +
    `promedio compró ${pct(p1.poder_compra_var_pct)} ${masMenos(p1.poder_compra_var_pct)} alimentos que en el promedio de ${A1}.`;

  // ---- 1) CBA en el tiempo (Montevideo e Interior)
  const filas = datos.cba;
  const valor = (f: FilaCba, k: "mvd" | "int", vista: string) =>
    vista === "smn" ? (f[k] / f.smn) * 100 : vista === "horas" ? f[k] / (f.smn / H) : f[k];
  const configCba = (vista: string): ConfigLineas => ({
    series: (["mvd", "int"] as const).map((k, j) => ({
      id: k, nombre: k === "mvd" ? "Montevideo" : "Interior", clase: j === 0 ? "serie-sr" : "serie-smn",
      puntos: filas.map((f) => ({ mes: f.mes, v: valor(f, k, vista) })),
    })),
    eje: vista === "smn" ? "% de un salario mínimo, por persona" : vista === "horas" ? `Horas de trabajo con salario mínimo, por persona (supuesto: ${H} h por mes)` : "$ por persona por mes (pesos de cada mes)",
    fmt: vista === "smn" ? (v) => pct(v) : vista === "horas" ? (v) => `${unDec(v)} h` : pesos,
    fmtEje: (v) => entero(v),
    desdeCero: true,
    descripcion: "Gráfico de líneas: canasta básica alimentaria por persona, Montevideo e Interior.",
    extraTooltip: (ms) => `<p class="tt-chico">Salario mínimo: ${pesos(filas.find((f) => f.mes === ms)!.smn)}</p>`,
  });
  const selCba = $<HTMLSelectElement>("sel-cba");
  const gCba = graficoLineas({
    lienzo: $("lienzo-cba"), tooltip: $("tooltip"), rango: $<HTMLInputElement>("rango-cba"),
    salidaAnio: $<HTMLOutputElement>("salida-cba"), btnPlay: $<HTMLButtonElement>("btn-play-cba"),
  }, configCba(selCba.value));
  const notaCba = (vista: string) =>
    `Valor por persona de la Canasta Básica Alimentaria (metodología 2017 del INE). Incluye comidas fuera del hogar ` +
    `(${pct(doc.fuera_del_hogar.Montevideo)} del valor en Montevideo) y bebidas alcohólicas (${pct(doc.alcohol.Montevideo)}), ` +
    `según los ponderadores de mayo 2017 de la metodología: no es solo la compra del súper.` +
    (vista === "pesos" ? "" : ` La línea baja de golpe cada vez que sube el salario mínimo y sube de a poco con los precios.`) +
    (vista === "horas" ? ` Horas: canasta ÷ (salario mínimo ÷ ${H} horas por mes). Las ${H} horas son un supuesto, no un dato.` : "");
  $("cba-nota").textContent = notaCba(selCba.value);
  selCba.addEventListener("change", () => { gCba.actualizar(configCba(selCba.value)); $("cba-nota").textContent = notaCba(selCba.value); });
  $("cba-texto").textContent =
    `Descontada la inflación, en los últimos 12 meses (${ventanaCba}) la canasta de Montevideo costó ${pct(m.cba_real_var_pct)} ` +
    `${masMenos(m.cba_real_var_pct)} que en el promedio de ${c.anio_base} (Interior: ${pctSigno(i.cba_real_var_pct)}, mismos períodos): los ` +
    `alimentos básicos se encarecieron más que el resto de los precios. Aun así pesan menos en el salario mínimo, porque este subió más. ` +
    `Entre ${mesLargo(c.mes_12_antes)} y ${mesLargo(c.ultimo_mes)} la canasta de Montevideo subió ${pct(m.var12_pct)} en pesos, y el IPC ` +
    `general ${pct(c.ipc_var12_pct)}.`;
  $("cba-fuente").textContent =
    `Fuente: INE, líneas de pobreza e indigencia per cápita, metodología 2017 (consultado el ${consultado}); INE, Salario Mínimo Nacional. ` +
    `Porcentaje del salario mínimo y horas: elaboración propia.`;
  const cols: Columna<FilaCba>[] = [
    ["Mes", (f) => mes(f.mes), (f) => f.mes],
    ["Canasta Montevideo ($ por persona)", (f) => pesos(f.mvd), (f) => f.mvd],
    ["Canasta Interior ($ por persona)", (f) => pesos(f.int), (f) => f.int],
    ["Salario mínimo ($)", (f) => pesos(f.smn), (f) => f.smn],
    ["Montevideo, % del salario mínimo", (f) => pct((f.mvd / f.smn) * 100), (f) => (f.mvd / f.smn) * 100],
    ["Interior, % del salario mínimo", (f) => pct((f.int / f.smn) * 100), (f) => (f.int / f.smn) * 100],
  ];
  tablaYCsv(filas, cols, $("tabla-cba"), $("btn-csv-cba"), "canasta_basica_alimentaria.csv");

  // ---- calculadora
  const inSueldo = $<HTMLInputElement>("calcc-sueldo");
  const inPersonas = $<HTMLInputElement>("calcc-personas");
  const selRegion = $<HTMLSelectElement>("calcc-region");
  const inHoras = $<HTMLInputElement>("calcc-horas");
  inSueldo.value = String(Math.round(c.smn));
  inPersonas.value = "1";
  inHoras.value = String(H);
  $("calcc-sueldo-ayuda").textContent =
    `Viene cargado el salario mínimo nacional (${pesos(c.smn)}, el monto mensual que fija el decreto). Podés poner tu sueldo ` +
    `líquido: así el resultado queda sobre lo que efectivamente cobrás.`;
  function calcular() {
    const sueldo = +inSueldo.value, n = Math.round(+inPersonas.value), horas = +inHoras.value;
    const k = selRegion.value as "mvd" | "int";
    if (!(sueldo > 0 && n >= 1 && horas > 0)) {
      $("calcc-resultado").innerHTML = `<p>Ingresá un sueldo, al menos una persona y horas mayores que cero.</p>`;
      return;
    }
    const canasta = n * c[k].cba;
    const parte = (canasta / sueldo) * 100;
    $("calcc-resultado").innerHTML = `
      <p class="calc__grande"><strong>${pct(parte)}</strong> de tu sueldo</p>
      <p>La canasta básica de alimentos (INE) de ${n === 1 ? "una persona" : `un hogar de ${n} personas`} en ${REGION[k]} costó
        <strong>${pesos(canasta)}</strong> en ${mesLargo(c.ultimo_mes)}: ${entero(canasta / (sueldo / horas))} horas de tu trabajo.</p>
      <p>${parte <= 100 ? `Tu sueldo cubre ${unDec(sueldo / canasta)} veces esa canasta.` : `Tu sueldo no alcanza a cubrir esa canasta.`}</p>
      <p class="calc__nota">Cálculo propio: canasta por persona del INE × ${n === 1 ? "1 persona" : `${n} personas`} (el INE la multiplica así, sin descuento por tamaño del hogar).
        Es un piso de alimentos, no lo que gasta en promedio un hogar.</p>`;
    $("calcc-supuestos").textContent =
      `Supuestos: ${n === 1 ? "1 persona" : `${n} personas`}, ${REGION[k]}, ${entero(horas)} horas de trabajo por mes ` +
      `(${horas === H ? "supuesto por defecto" : `valor elegido; por defecto ${H}`}). ` +
      `Fuente: INE, Canasta Básica Alimentaria per cápita de ${mes(c.ultimo_mes)}.`;
  }
  for (const e of [inSueldo, inPersonas, selRegion, inHoras]) e.addEventListener("input", calcular);
  calcular();

  // ---- 2) IPC alimentos vs salario real
  const fi = datos.ipc;
  const promAnio = (a: number, k: "alimentos_real" | "salario_real") => mean(fi.filter((f) => +f.mes.slice(0, 4) === a), (f) => f[k])!;
  const bA = promAnio(+A1, "alimentos_real"), bS = promAnio(+A1, "salario_real");
  const configAlim = (vista: string): ConfigLineas => vista === "poder"
    ? {
      series: [{ id: "poder", nombre: "Poder de compra", clase: "serie-sr",
        puntos: fi.map((f) => ({ mes: f.mes, v: ((f.salario_real / bS) / (f.alimentos_real / bA)) * 100 })) }],
      eje: `Índice (${A1} = 100)`, fmt: indice, fmtEje: (v) => entero(v), ref100: true,
      descripcion: `Gráfico de líneas: poder de compra del salario promedio en comida, ${A1} = 100.`,
    }
    : {
      series: [
        { id: "sr", nombre: "Salario real", clase: "serie-sr", puntos: fi.map((f) => ({ mes: f.mes, v: (f.salario_real / bS) * 100 })) },
        { id: "al", nombre: "Comida real", clase: "serie-smn", puntos: fi.map((f) => ({ mes: f.mes, v: (f.alimentos_real / bA) * 100 })) },
      ],
      eje: `Índice (${A1} = 100)`, fmt: indice, fmtEje: (v) => entero(v), ref100: true,
      descripcion: `Gráfico de líneas: salario real y precio real de la comida (descontada la inflación), ${A1} = 100.`,
    };
  const notasAlim: Record<string, string> = {
    real: `Comida real: IPC de «Alimentos y bebidas no alcohólicas» ÷ IPC general (cálculo propio). Por encima de 100, la comida está más cara que en ${A1} frente al resto de los precios. Salario real: serie oficial del INE (la del capítulo 01). Promedio de ${A1} = 100.`,
    poder: `Salario real ÷ comida real (cálculo propio): cuánta comida paga el salario promedio. Por encima de 100, paga más que en ${A1}.`,
  };
  const selAlim = $<HTMLSelectElement>("sel-alim");
  const gAlim = graficoLineas({
    lienzo: $("lienzo-alim"), tooltip: $("tooltip"), rango: $<HTMLInputElement>("rango-alim"),
    salidaAnio: $<HTMLOutputElement>("salida-alim"), btnPlay: $<HTMLButtonElement>("btn-play-alim"),
  }, configAlim(selAlim.value));
  $("alim-nota").textContent = notasAlim[selAlim.value];
  selAlim.addEventListener("change", () => { gAlim.actualizar(configAlim(selAlim.value)); $("alim-nota").textContent = notasAlim[selAlim.value]; });
  const aj = ci.ajustes;
  $("alim-saltos").textContent =
    `Por qué el poder de compra salta una vez por año: entre ${mes(aj.desde)} y ${mes(aj.hasta)}, los salarios en pesos subieron en promedio ` +
    `${pct(aj.ims_var_media_meses_ajuste[0])} en ${nombreMes(aj.meses_ajuste[0])} y ${pct(aj.ims_var_media_meses_ajuste[1])} en ` +
    `${nombreMes(aj.meses_ajuste[1])}, y como máximo ${pct(aj.ims_var_media_otros_max)} en los demás meses, mientras los precios de la comida ` +
    `subieron en promedio ${pct(aj.alimentos_var_media)} por mes.`;
  $("alim-texto").textContent =
    `En los últimos 12 meses (${ventanaIpc}), descontada la inflación, los alimentos costaron ${pct(p1.alimentos_real_var_pct)} ` +
    `${masMenos(p1.alimentos_real_var_pct)} que en el promedio de ${A1}, y el salario real fue ${pct(p1.salario_real_var_pct)} ` +
    `${p1.salario_real_var_pct >= 0 ? "más alto" : "más bajo"}: el salario les ganó a los alimentos. En los mismos 12 meses, frente al promedio ` +
    `de ${A2}, los alimentos estuvieron ${pct(p2.alimentos_real_var_pct)} ${p2.alimentos_real_var_pct >= 0 ? "más caros" : "más baratos"} ` +
    `y el salario promedio compró ${pct(p2.poder_compra_var_pct)} ${masMenos(p2.poder_compra_var_pct)} alimentos. Entre los años completos, ` +
    `los alimentos estuvieron más baratos en ${ci.anio_min_alimentos_real} y más caros en ${ci.anio_pico_alimentos_real} (siempre frente al resto de los precios).`;
  $("alim-fuente").textContent =
    `Fuente: INE, IPC por división (base octubre 2022), IPC general e Índice Medio de Salarios (consultado el ${consultado}). ` +
    `Comida real y poder de compra: elaboración propia.`;

  // ---- límites, metodología y fuentes
  $("limite-canasta").innerHTML =
    `<strong>Canasta básica de alimentos (INE): un piso, no el gasto de un hogar.</strong> La Canasta Básica Alimentaria es el valor de la línea de indigencia del INE: ` +
    `la comida mínima por persona, igual para un adulto que para un niño, y sin descuento por vivir en un hogar grande. Incluye comidas fuera ` +
    `del hogar y bebidas alcohólicas. Se usa la metodología 2017 (desde ${c.anio_base}); la de 2006 es otra canasta y no se une con esta. ` +
    `El IPC de alimentos mide cuánto cambian los precios de la canasta de un hogar promedio, no su nivel. Los precios por comercio y por marca ` +
    `del Sistema de Información de Precios al Consumidor (MEF) no se usan: no forman una canasta y su histórico pesa varios gigabytes.`;
  $("metodo-canasta").innerHTML =
    `<strong>Canasta básica:</strong> serie oficial del INE, sin cambios (valores de mayo 2017 actualizados cada mes con índices de clase del ` +
    `IPC; <a href="${encodeURI(meta.metodologia_url)}" rel="noopener">metodología 2017</a>). Se contrastó con los valores publicados en el ` +
    `informe de pobreza del INE y con una reconstrucción propia con esos índices, que es aproximada (no coincide exactamente). <strong>Canasta en salarios mínimos:</strong> canasta del mes ÷ salario ` +
    `mínimo vigente ese mes; comparaciones: ${ci.definicion_periodos}, con ${c.anio_base} como primer año completo. <strong>Comida real:</strong> ` +
    `IPC de alimentos ÷ IPC general. <strong>Poder de compra en comida:</strong> salario real ÷ comida real, con ${A1} como primer año completo del índice.`;
  const tbody = $("tabla-fuentes");
  const ya = new Set([...tbody.querySelectorAll("td.chico:nth-child(3)")].map((td) => td.textContent));
  tbody.insertAdjacentHTML("beforeend", meta.fuentes.filter((f) => !ya.has(f.archivo)).map((f) => `
    <tr><td>${f.organismo}</td><td><a href="${encodeURI(f.url)}" rel="noopener">${f.titulo}</a></td>
    <td class="chico">${f.archivo}</td><td class="chico">${dia(f.consultado)}</td></tr>`).join(""));
}
