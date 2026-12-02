// Capítulo 03 — Alquiler y vivienda. Todas las cifras salen de alquiler.json.
// Dos fuentes que no se mezclan: el índice de alquiler del IPC (serie larga, mide cuánto cambian los
// precios) y el panel de alquileres vigentes del INE (pesos), con sus series cerrada y abierta
// dibujadas por separado: no se empalman ni se comparan entre sí.
import { mean } from "d3-array";
import { dia, indice, menosDe, mes, mesLargo, nombreMes, pct, pctSigno, pesos } from "./formato";
import { graficoLineas, type ConfigLineas } from "./grafico_lineas";
import { mapaDepartamentos, type MetricaMapa } from "./mapa";
import { tablaYCsv, type Columna } from "./tabla";
import type { DatosAlquiler, DeptoAlquiler, FilaPanel } from "./tipos";

const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;
const entero = (v: number) => new Intl.NumberFormat("es-UY", { maximumFractionDigits: 0 }).format(v);
const delSmn = (v: number) => pct(v * 100, 0); // 0,887 -> "89 %"
const masMenos = (v: number) => (v >= 0 ? "más" : "menos");
const NOMBRE_SERIE = { cerrada: "Serie cerrada", abierta: "Serie desde set 2025" } as const;
const NOTA_CENSO = "Censo 2023 (31 de mayo de 2023): una sola foto, no una serie.";

export async function capituloAlquiler() {
  const base = import.meta.env.BASE_URL;
  const [datos, geo]: [DatosAlquiler, Parameters<typeof mapaDepartamentos>[0]] = await Promise.all([
    fetch(`${base}data/alquiler.json`).then((r) => r.json()),
    fetch(`${base}data/departamentos.geojson`).then((r) => r.json()),
  ]);
  const { cifras, meta } = datos;
  const p = cifras.panel;
  const ci = cifras.ipc;
  const [A1, A2] = Object.keys(ci.comparaciones).sort();
  const c1 = ci.comparaciones[A1], c2 = ci.comparaciones[A2];
  const ventana = `${mes(ci.ventana_reciente.desde)} a ${mes(ci.ventana_reciente.hasta)}`;
  const consultado = dia(meta.fuentes[0].consultado);

  // ---- titular y bajada
  $("alquiler-titulo").textContent =
    `Un alquiler con garantía registrada promedió ${pesos(p.precio_total)} en ${mesLargo(p.ultimo_mes)}: el ${delSmn(p.en_smn_total)} de un salario mínimo`;
  $("alquiler-bajada").textContent =
    `Es el promedio del panel del INE de contratos vigentes con garantía (${entero(p.contratos_total)} contratos con garantía del SGA, ` +
    `de ANDA o de las aseguradoras ${p.cobertura.aseguradoras}), no el de todo el mercado: según el INE, cubre ${p.cobertura.abierta}. ` +
    `Se compara con el salario mínimo nacional de ${pesos(p.smn_en_ultimo_mes)}. A más largo plazo, según el IPC, en los últimos 12 meses (${ventana}) los alquileres ` +
    `costaron ${pct(c1.alquiler_real_var_pct)} ${masMenos(c1.alquiler_real_var_pct)} que en ${A1} descontada la inflación, mientras ` +
    `el salario real ${c1.salario_real_var_pct >= 0 ? "subió" : "bajó"} ${pct(c1.salario_real_var_pct)}: con el salario promedio se paga ` +
    `${pct(c1.poder_compra_var_pct)} ${masMenos(c1.poder_compra_var_pct)} alquiler que en ${A1}.`;

  // ---- 1) serie larga (IPC)
  const filasIpc = datos.ipc;
  const promAnio = (a: number, k: "alquiler_real" | "salario_real") => mean(filasIpc.filter((f) => +f.mes.slice(0, 4) === a), (f) => f[k])!;
  const bA = promAnio(+A1, "alquiler_real"), bS = promAnio(+A1, "salario_real");
  const configIpc = (vista: string): ConfigLineas => vista === "poder"
    ? {
      series: [{ id: "poder", nombre: "Poder de compra", clase: "serie-sr",
        puntos: filasIpc.map((f) => ({ mes: f.mes, v: ((f.salario_real / bS) / (f.alquiler_real / bA)) * 100 })) }],
      eje: `Índice (${A1} = 100)`, fmt: indice, fmtEje: (v) => entero(v), ref100: true,
      descripcion: `Gráfico de líneas: poder de compra del salario promedio en alquiler, ${A1} = 100.`,
    }
    : {
      series: [
        { id: "sr", nombre: "Salario real", clase: "serie-sr", puntos: filasIpc.map((f) => ({ mes: f.mes, v: (f.salario_real / bS) * 100 })) },
        { id: "alq", nombre: "Alquiler real", clase: "serie-smn", puntos: filasIpc.map((f) => ({ mes: f.mes, v: (f.alquiler_real / bA) * 100 })) },
      ],
      eje: `Índice (${A1} = 100)`, fmt: indice, fmtEje: (v) => entero(v), ref100: true,
      descripcion: `Gráfico de líneas: salario real y alquiler real (descontada la inflación), ${A1} = 100.`,
    };
  const notasIpc: Record<string, string> = {
    real: `Alquiler real: índice de alquiler del IPC ÷ IPC general (cálculo propio). Salario real: serie del INE (la del capítulo 01). Promedio de ${A1} = 100.`,
    poder: `Salario real ÷ alquiler real (cálculo propio): cuánto alquiler paga el salario promedio. Por encima de 100, paga más que en ${A1}.`,
  };
  const selIpc = $<HTMLSelectElement>("sel-alq-ipc");
  const gIpc = graficoLineas({
    lienzo: $("lienzo-alq-ipc"), tooltip: $("tooltip"), rango: $<HTMLInputElement>("rango-alq"),
    salidaAnio: $<HTMLOutputElement>("salida-alq"), btnPlay: $<HTMLButtonElement>("btn-play-alq"),
  }, configIpc(selIpc.value));
  $("alq-ipc-nota").textContent = notasIpc[selIpc.value];
  selIpc.addEventListener("change", () => { gIpc.actualizar(configIpc(selIpc.value)); $("alq-ipc-nota").textContent = notasIpc[selIpc.value]; });
  const aj = ci.ajustes;
  $("alq-ipc-saltos").textContent =
    `Por qué la línea salta una vez por año: entre ${mes(aj.desde)} y ${mes(aj.hasta)}, los salarios en pesos subieron en promedio ` +
    `${pct(aj.ims_var_media_meses_ajuste[0])} en ${nombreMes(aj.meses_ajuste[0])} y ${pct(aj.ims_var_media_meses_ajuste[1])} en ` +
    `${nombreMes(aj.meses_ajuste[1])}, y ${menosDe(aj.ims_var_media_otros_max)} en los demás meses, mientras el índice de alquiler ` +
    `subió en promedio ${pct(aj.alquiler_var_media)} por mes. Por eso el salario gana terreno de golpe en los meses de ajuste y lo va perdiendo de a poco hasta el siguiente.`;
  $("alq-ipc-texto").textContent =
    `El alquiler real llegó a su máximo en ${ci.anio_pico_alquiler_real} y desde entonces está por debajo de ese máximo. Frente a ${A2}, en los últimos 12 meses los alquileres ` +
    `costaron ${pct(c2.alquiler_real_var_pct)} ${masMenos(c2.alquiler_real_var_pct)} descontada la inflación y el salario promedio paga ` +
    `${pct(c2.poder_compra_var_pct)} ${masMenos(c2.poder_compra_var_pct)} alquiler.`;
  $("alq-ipc-fuente").textContent =
    `Fuente: INE, IPC por producto (bases diciembre 2010 y octubre 2022), IPC general e Índice Medio de Salarios (consultado el ${consultado}). ` +
    `Alquiler real y poder de compra: elaboración propia.`;

  // Meses del panel que se muestran sin boletín técnico del INE con qué contrastarlos (sale de los datos).
  const sinBoletin = !meta.boletines.some((b) => b.mes === p.ultimo_mes);
  const avisoSinBoletin = sinBoletin
    ? ` La cifra de ${mes(p.ultimo_mes)} sale del archivo del INE; su boletín técnico no pudo consultarse.`
    : "";

  // ---- 2) panel del INE: dos series, nunca unidas
  const serie = (s: FilaPanel["serie"]) => datos.panel.filter((f) => f.serie === s);
  const configPanel = (vista: string): ConfigLineas => ({
    series: (["cerrada", "abierta"] as const).map((s, i) => ({
      id: s, nombre: NOMBRE_SERIE[s], clase: i === 0 ? "serie-sr" : "serie-smn",
      puntos: serie(s).map((f) => ({ mes: f.mes, v: vista === "smn" ? f.en_smn * 100 : f.precio })),
    })),
    eje: vista === "smn" ? "Alquiler promedio, en % de un salario mínimo" : "Alquiler promedio, en $ por mes (pesos de cada mes)",
    fmt: vista === "smn" ? (v) => pct(v, 0) : pesos, fmtEje: vista === "smn" ? (v) => `${entero(v)} %` : (v) => entero(v),
    descripcion: "Gráfico de líneas: alquiler promedio de los contratos vigentes con garantía, dos series del INE que no se unen.",
    extraTooltip: (m) => {
      const fs = datos.panel.filter((f) => f.mes === m);
      return fs.map((f) => `<p class="tt-chico">${NOMBRE_SERIE[f.serie]}: ${pesos(f.precio)}, ${entero(f.contratos)} contratos</p>`).join("") +
        `<p class="tt-chico">Salario mínimo: ${pesos(fs[0].smn)}</p>`;
    },
  });
  const selPanel = $<HTMLSelectElement>("sel-alq-panel");
  const gPanel = graficoLineas({
    lienzo: $("lienzo-alq-panel"), tooltip: $("tooltip"), rango: $<HTMLInputElement>("rango-panel"),
    salidaAnio: $<HTMLOutputElement>("salida-panel"), btnPlay: $<HTMLButtonElement>("btn-play-panel"),
  }, configPanel(selPanel.value));
  // Nota de la vista en % del salario mínimo: los meses de ajuste del salario mínimo salen de los datos.
  const ajustesSmn = datos.panel.filter((f, i, xs) => i > 0 && xs[i - 1].serie === f.serie && xs[i - 1].smn !== f.smn).map((f) => f.mes);
  const mesesAjuste = [...new Set(ajustesSmn)].sort();
  const enEnero = mesesAjuste.filter((m) => m.endsWith("-01")), otros = mesesAjuste.filter((m) => !m.endsWith("-01"));
  const cuando = (enEnero.length ? "en enero de cada año" : "") + (otros.length ? `${enEnero.length ? " y en " : "en "}${otros.map(mesLargo).join(", ")}` : "");
  const notaPanel = () => {
    const nota = $("alq-panel-nota");
    nota.hidden = selPanel.value !== "smn";
    nota.textContent = `El sube y baja de cada año no es estacionalidad del alquiler. El porcentaje cae de golpe cuando se ajusta el ` +
      `salario mínimo (${cuando}) y entre un ajuste y el siguiente vuelve a subir de a poco, porque el alquiler promedio sube casi todos los meses ` +
      `y el salario mínimo queda fijo.`;
  };
  notaPanel();
  selPanel.addEventListener("change", () => { gPanel.actualizar(configPanel(selPanel.value)); notaPanel(); });
  $("alq-panel-rotulo").textContent =
    `La serie cerrada (${mes(p.cerrada.desde)} a ${mes(p.cerrada.hasta)}) cubre las garantías ` +
    `del Servicio de Garantía de Alquileres y de ANDA, ${p.cobertura.cerrada} según el INE. La serie que empieza en ` +
    `${mes(p.abierta.desde)} suma las garantías de las aseguradoras ${p.cobertura.aseguradoras}, con las que llega a ${p.cobertura.abierta}, ` +
    `y calcula el precio como media recortada. Por eso, en los meses ` +
    `que se superponen, la segunda tiene más contratos y otro precio. Cada una se compara solo consigo misma.`;
  $("alq-panel-texto").textContent =
    `En la serie cerrada, el alquiler promedio pasó de ser el ${delSmn(p.cerrada.en_smn_ini)} de un salario mínimo en ${mesLargo(p.cerrada.desde)} ` +
    `al ${delSmn(p.cerrada.en_smn_fin)} en ${mesLargo(p.cerrada.hasta)}. En la serie nueva, entre ${mesLargo(p.mes_12_antes)} y ` +
    `${mesLargo(p.ultimo_mes)} el precio promedio ${p.precio_var12_pct_total >= 0 ? "subió" : "bajó"} ${pct(p.precio_var12_pct_total)} en pesos.`;
  $("alq-panel-fuente").textContent =
    `Fuente: INE, alquileres vigentes con garantía por departamento, precio promedio y cantidad de contratos (consultado el ${consultado}); ` +
    `INE, Salario Mínimo Nacional. Porcentaje del salario mínimo: elaboración propia.` + avisoSinBoletin;

  // ---- 3) mapa por departamento (último mes de la serie nueva)
  const total = datos.departamentos.find((d) => d.codigo_depto === "00")!;
  const metricas: Record<string, MetricaMapa> = {
    precio: { clave: "precio", nombre: "Alquiler promedio", fmt: pesos },
    en_smn: { clave: "en_smn", nombre: "Alquiler en salarios mínimos", fmt: delSmn },
    contratos: { clave: "contratos", nombre: "Contratos vigentes", fmt: entero, log: true,
      nota: "Escala logarítmica: Montevideo concentra la mayoría de los contratos." },
    var12: { clave: "precio_var12_pct", nombre: `Variación del precio en 12 meses`, fmt: (v) => pctSigno(v) },
    inquilinos: { clave: "pct_inquilinos", nombre: "Hogares que alquilan", fmt: (v) => pct(v), nota: NOTA_CENSO },
    propietarios: { clave: "pct_propietarios", nombre: "Hogares propietarios", fmt: (v) => pct(v), nota: NOTA_CENSO },
    desocupadas: { clave: "pct_desocupadas", nombre: "Viviendas desocupadas (todo motivo)", fmt: (v) => pct(v),
      nota: `${NOTA_CENSO} Incluye las de uso temporal (veraneo), en construcción o reparación y en ruinas: no son casas libres disponibles.` },
  };
  const esCenso = (m: MetricaMapa) => m.nota?.startsWith(NOTA_CENSO) ?? false;
  const fichaCenso = (d: DeptoAlquiler) => {
    const c = d.censo, t = c.pct_tenencia, x = c.desocupadas;
    const desoc = x.uso_temporal + x.alquiler_venta + x.construccion + x.ruinosa + x.vacante + x.ignorado;
    return `
    <p class="ficha__nombre">${d.departamento} <span class="ficha__etiqueta">Censo 2023</span></p>
    <p><strong>${pct(t.inquilino)}</strong> de los ${entero(c.hogares)} hogares alquila; <strong>${pct(t.propietario)}</strong> es propietario
      (pagando o ya pagada), ${pct(t.cooperativa)} integra una cooperativa y ${pct(t.ocupante)} es usufructuario u ocupante${t.sin_dato >= 0.05 ? ` (sin dato: ${pct(t.sin_dato)})` : ""}.</p>
    <p><strong>${entero(desoc)}</strong> de ${entero(c.viviendas)} viviendas estaban desocupadas (${pct(d.pct_desocupadas)}):
      ${entero(x.uso_temporal)} de uso temporal (veraneo, fines de semana), ${entero(x.alquiler_venta)} para alquilar o vender,
      ${entero(x.construccion)} en construcción o reparación, ${entero(x.ruinosa)} en ruinas o inhabitables, ${entero(x.vacante)} vacantes
      y ${entero(x.ignorado)} sin motivo conocido.</p>`;
  };
  const ficha = (d: DeptoAlquiler) => `
    <p class="ficha__nombre">${d.departamento}</p>
    <p class="ficha__grande"><strong>${pesos(d.precio)}</strong> por mes</p>
    <p class="ficha__contratos"><strong>${entero(d.contratos)}</strong> contratos vigentes con garantía${d.codigo_depto !== "00" ? ` (${pct(d.participacion_pct)} de los del país)` : ""}</p>
    ${d.pocos ? `<p class="ficha__aviso">Pocos contratos (menos de ${entero(p.umbral_pocos_contratos)}): el promedio es menos estable. Desde ${mes(p.abierta.desde)} llegó a moverse ${pct(d.max_salto_pct)} en un solo mes.</p>` : ""}
    <p>Alquiler promedio en ${mesLargo(p.ultimo_mes)}. Equivale al <strong>${delSmn(d.en_smn)}</strong> de un salario mínimo.</p>
    <p>Frente a ${mesLargo(p.mes_12_antes)}, el precio ${d.precio_var12_pct >= 0 ? "subió" : "bajó"} ${pct(d.precio_var12_pct)} en pesos.</p>`;
  mapaDepartamentos(geo, datos.departamentos, {
    lienzo: $("lienzo-mapa"), ranking: $("mapa-ranking"), ficha: $("mapa-ficha"), leyenda: $("mapa-leyenda"),
    tooltip: $("tooltip"), selMetrica: $<HTMLSelectElement>("sel-mapa"), metricas,
    textoFicha: (d, m) => (esCenso(m) ? fichaCenso(d) : ficha(d)),
    textoTotal: (m) => (esCenso(m) ? fichaCenso(total) : ficha(total)) + `<p class="calc__nota">Tocá o elegí un departamento para ver su ficha.</p>`,
  });
  const fuenteMapa = () => {
    const m = metricas[$<HTMLSelectElement>("sel-mapa").value];
    $("mapa-fuente").textContent = esCenso(m)
      ? `Fuente: INE, Censo 2023 (microdatos, versión noviembre 2026), cifras al 31 de mayo de 2023: una sola foto, no una serie. ` +
        `Hogares particulares ponderados con el ponderador del INE; viviendas particulares contadas sin ponderar (el INE no las ` +
        `pondera). Límites: IDE Uruguay. Porcentajes: elaboración propia.`
      : `Fuente: INE, alquileres vigentes con garantía por departamento, ${mes(p.ultimo_mes)} (serie desde set 2025); límites: IDE Uruguay, ` +
        `escala 1:50.000. Porcentaje del salario mínimo y variación: elaboración propia.` + avisoSinBoletin;
  };
  $("sel-mapa").addEventListener("change", fuenteMapa);
  fuenteMapa();

  // ---- tabla y CSV del Censo 2023 (por departamento)
  const colsCenso: Columna<DeptoAlquiler>[] = [
    ["Departamento", (d) => d.departamento, (d) => d.departamento],
    ["Hogares particulares", (d) => entero(d.censo.hogares), (d) => d.censo.hogares],
    ["% propietarios", (d) => pct(d.censo.pct_tenencia.propietario), (d) => d.censo.pct_tenencia.propietario],
    ["% inquilinos", (d) => pct(d.censo.pct_tenencia.inquilino), (d) => d.censo.pct_tenencia.inquilino],
    ["% cooperativa", (d) => pct(d.censo.pct_tenencia.cooperativa), (d) => d.censo.pct_tenencia.cooperativa],
    ["% usufructuario u ocupante", (d) => pct(d.censo.pct_tenencia.ocupante), (d) => d.censo.pct_tenencia.ocupante],
    ["% sin dato", (d) => pct(d.censo.pct_tenencia.sin_dato), (d) => d.censo.pct_tenencia.sin_dato],
    ["Viviendas particulares", (d) => entero(d.censo.viviendas), (d) => d.censo.viviendas],
    ["% desocupadas", (d) => pct(d.pct_desocupadas), (d) => d.pct_desocupadas],
    ["Desocupadas: uso temporal", (d) => entero(d.censo.desocupadas.uso_temporal), (d) => d.censo.desocupadas.uso_temporal],
    ["Desocupadas: alquilar o vender", (d) => entero(d.censo.desocupadas.alquiler_venta), (d) => d.censo.desocupadas.alquiler_venta],
    ["Desocupadas: construcción o reparación", (d) => entero(d.censo.desocupadas.construccion), (d) => d.censo.desocupadas.construccion],
    ["Desocupadas: ruinosa o inhabitable", (d) => entero(d.censo.desocupadas.ruinosa), (d) => d.censo.desocupadas.ruinosa],
    ["Desocupadas: vacante", (d) => entero(d.censo.desocupadas.vacante), (d) => d.censo.desocupadas.vacante],
    ["Desocupadas: motivo ignorado", (d) => entero(d.censo.desocupadas.ignorado), (d) => d.censo.desocupadas.ignorado],
  ];
  tablaYCsv([...datos.departamentos].reverse(), colsCenso, $("tabla-censo"), $("btn-csv-censo"), "censo2023_tenencia_viviendas_por_departamento.csv");

  // ---- tabla y CSV (por departamento, último mes)
  const cols: Columna<DeptoAlquiler>[] = [
    ["Departamento", (d) => d.departamento, (d) => d.departamento],
    [`Alquiler promedio ${mes(p.ultimo_mes)} ($)`, (d) => pesos(d.precio), (d) => d.precio],
    ["Contratos vigentes con garantía", (d) => entero(d.contratos), (d) => d.contratos],
    [`Menos de ${entero(p.umbral_pocos_contratos)} contratos`, (d) => (d.pocos ? "Sí" : ""), (d) => (d.pocos ? "si" : "")],
    ["% de los contratos del país", (d) => pct(d.participacion_pct), (d) => d.participacion_pct],
    ["% de un salario mínimo", (d) => delSmn(d.en_smn), (d) => d.en_smn * 100],
    [`Variación del precio desde ${mes(p.mes_12_antes)}`, (d) => pctSigno(d.precio_var12_pct), (d) => d.precio_var12_pct],
  ];
  tablaYCsv([...datos.departamentos].reverse(), cols, $("tabla-alquiler"), $("btn-csv-alquiler"), "alquileres_por_departamento.csv");

  // ---- límites, metodología y fuentes
  $("limite-alquiler").innerHTML =
    `<strong>Alquiler: no es todo el mercado.</strong> El panel del INE sale de registros de garantías de alquiler, no de todos los ` +
    `contratos: según el INE, ${p.cobertura.cerrada} en la serie cerrada y ${p.cobertura.abierta} en la nueva. Son contratos <em>vigentes</em>, ` +
    `firmados en distintos años: el promedio no mide el precio de los contratos nuevos. Las dos series no se ` +
    `unen. Los departamentos con menos de ${entero(p.umbral_pocos_contratos)} contratos tienen promedios menos estables y se marcan en el mapa. El índice de alquiler del IPC mide cuánto cambian ` +
    `los precios, no su nivel; en ${mesLargo(meta.ipc_base_actual)} el INE cambió la canasta y la definición del rubro, y la serie se encadena ` +
    `con el mismo método que usa el INE para el IPC general.` +
    (sinBoletin ? ` Las cifras de ${mesLargo(p.ultimo_mes)} (titular y mapa) salen del archivo publicado por el INE; el boletín técnico de ese ` +
      `mes no pudo consultarse, así que no se contrastaron con él (sí con los de meses anteriores).` : "");
  const cz = total.censo, dz = cz.desocupadas;
  const desocPais = dz.uso_temporal + dz.alquiler_venta + dz.construccion + dz.ruinosa + dz.vacante + dz.ignorado;
  $("limite-censo").innerHTML =
    `<strong>Censo 2023: una sola foto.</strong> La tenencia y las viviendas desocupadas son del 31 de mayo de 2023 y no se actualizan: ` +
    `no muestran cómo cambiaron, y no son del mismo momento que los alquileres de ${mesLargo(p.ultimo_mes)}. «Desocupada» no quiere decir ` +
    `«disponible»: de las ${entero(desocPais)} viviendas desocupadas del país, ${entero(dz.uso_temporal)} son de uso temporal (veraneo, ` +
    `fines de semana) y ${entero(dz.alquiler_venta)} estaban para alquilar o vender. Los hogares se estiman con los ponderadores del INE, que ` +
    `corrigen la omisión del Censo; las viviendas desocupadas no tienen ese ajuste (el INE no puede estimar cuántas faltaron), así que se ` +
    `cuentan tal como se censaron.`;
  $("metodo-alquiler").innerHTML =
    `<strong>Alquiler:</strong> índice «alquiler de vivienda principal» del IPC base 2010 hasta ${mes(meta.ipc_base_actual)} y «alquileres» base 2022 ` +
    `después, encadenados en ${mes(meta.ipc_base_actual)}. <strong>Alquiler real:</strong> ese índice ÷ IPC general. <strong>Poder de compra en ` +
    `alquiler:</strong> salario real ÷ alquiler real. Comparaciones: ${ci.definicion_periodos}, con ${A1} como primer año completo del ` +
    `índice. <strong>Alquiler en salarios mínimos:</strong> precio promedio del mes ÷ salario mínimo vigente ese mes. Los totales del ` +
    `panel se contrastaron con los boletines técnicos del INE (${meta.boletines.map((b) => `<a href="${b.url}" rel="noopener">${mes(b.mes)}</a>`).join(", ")}). ` +
    `<strong>Mapa:</strong> los límites de la IDE vienen como contornos; se cerraron como polígonos y se simplificaron para la web. ` +
    `El área de cada uno difiere ${menosDe(meta.geo.dif_area_max_pct, 0)} de la superficie que publica el Censo 2023. ` +
    `<strong>Censo 2023 por departamento:</strong> microdatos del INE (catálogo ANDA, con sus términos de uso). Tenencia: un registro por ` +
    `hogar particular (la persona de referencia), según la pregunta «Con respecto a esta vivienda, ¿este hogar es…?», sumando el ponderador ` +
    `del INE; «propietario» incluye a quienes todavía la están pagando. Viviendas: viviendas particulares por condición de ocupación, sin ` +
    `ponderar; solo las particulares (la nota del INE <a href="${meta.nota_desocupadas.url}" rel="noopener">«${meta.nota_desocupadas.titulo}»</a> ` +
    `cuenta todas las viviendas, también las colectivas, como hoteles y hospitales; por eso sus porcentajes son algo mayores). El total del país coincide con lo que publica el INE (${entero(cz.hogares)} hogares; ${entero(cz.viviendas)} viviendas ` +
    `particulares, ${entero(desocPais)} desocupadas), recalculado por dos programas distintos. Los microdatos no se publican: solo estos ` +
    `totales por departamento.`;
  const tbody = $("tabla-fuentes");
  const ya = new Set([...tbody.querySelectorAll("td.chico:nth-child(3)")].map((td) => td.textContent));
  tbody.insertAdjacentHTML("beforeend", meta.fuentes.filter((f) => !ya.has(f.archivo)).map((f) => `
    <tr><td>${f.organismo}</td><td><a href="${encodeURI(f.url)}" rel="noopener">${f.titulo}</a></td>
    <td class="chico">${f.archivo}</td><td class="chico">${dia(f.consultado)}</td></tr>`).join("") + `
    <tr><td>INE</td><td>Alquileres vigentes con garantía: boletines técnicos (${meta.boletines.map((b) =>
      `<a href="${b.url}" rel="noopener">${mes(b.mes)}</a>`).join(", ")}), control de los totales del panel</td>
    <td class="chico">boletín técnico (HTML)</td><td class="chico">${dia(meta.boletines[0].consultado)}</td></tr>`);
}
