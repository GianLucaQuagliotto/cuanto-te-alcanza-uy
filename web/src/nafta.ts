// Capítulo 02 — Nafta: textos (todas las cifras salen de nafta.json), gráfico, calculadora,
// tabla/CSV, límites y fuentes.
import { mean } from "d3-array";
import { dia, menosDe, mes, mesLargo, nombreMes, pct, pesos, pesosLitro, sig } from "./formato";
import { graficoNafta } from "./grafico_nafta";
import { tablaYCsv, type Columna } from "./tabla";
import type { DatosNafta, FilaNafta } from "./tipos";

const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;
const entero = (v: number) => new Intl.NumberFormat("es-UY", { maximumFractionDigits: 0 }).format(v);
const uno = (v: number) => new Intl.NumberFormat("es-UY", { minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(v);
const masMenos = (v: number) => (v >= 0 ? "más" : "menos");
/** Cada norma de un cambio de moneda con su propio enlace a IMPO: «<a>Ley …</a> y <a>Decreto …</a>». */
const enlacesNorma = (m: { normas: { texto: string; url: string }[] }) =>
  m.normas.map((n) => `<a href="${n.url}" rel="noopener">${n.texto}</a>`).join(" y ");

export async function capituloNafta(anioRef: string, anioRef2: string) {
  const datos: DatosNafta = await (await fetch(`${import.meta.env.BASE_URL}data/nafta.json`)).json();
  const { cifras, meta, series } = datos;
  const c = cifras.comparaciones[anioRef];
  const c2 = cifras.comparaciones[anioRef2];
  const v = cifras.ventana_reciente;
  const ventana = `${mes(v.desde)} a ${mes(v.hasta)}`;
  const consultado = dia(meta.fuentes[0].consultado);
  const pv = cifras.precio_vigente;

  // ---- titular y bajada
  $("nafta-titulo").textContent =
    `Un salario mínimo compra ${entero(cifras.litros_smn_prom_reciente)} litros de nafta, ${pct(c.litros_smn_var_pct, 0)} ${masMenos(c.litros_smn_var_pct)} que en ${anioRef}`;
  $("nafta-bajada").textContent =
    `Promedio de los últimos 12 meses con datos (${ventana}) frente al promedio de ${anioRef}. En ese lapso el litro de nafta súper ` +
    `costó ${pct(c.precio_real_var_pct)} ${masMenos(c.precio_real_var_pct)} que en ${anioRef} descontada la inflación, y el salario ` +
    `promedio compró ${pct(c.poder_compra_var_pct)} ${masMenos(c.poder_compra_var_pct)} litros. Frente a ${anioRef2}, un ` +
    `salario mínimo compra ${pct(c2.litros_smn_var_pct)} ${masMenos(c2.litros_smn_var_pct)} litros.`;
  $("nafta-fuente").textContent =
    `Fuente: ANCAP, precios de venta al público; INE, IPC, Índice Medio de Salarios y Salario Mínimo Nacional ` +
    `(consultado el ${consultado}). Precio real, litros y poder de compra: elaboración propia.`;

  graficoNafta(datos, +anioRef, {
    lienzo: $("lienzo-nafta"), tooltip: $("tooltip"), selMetrica: $<HTMLSelectElement>("sel-metrica"),
    rango: $<HTMLInputElement>("rango-nafta"), salidaAnio: $<HTMLOutputElement>("salida-nafta"),
    btnPlay: $<HTMLButtonElement>("btn-play-nafta"), btnCompleta: $<HTMLButtonElement>("btn-completa-nafta"),
    nota: $("nafta-nota-grafico"), rotulo: $("nafta-rotulo"),
  });
  // Saltos anuales del poder de compra (solo se muestra con esa métrica).
  const aj = cifras.ajustes;
  $("nafta-saltos").textContent =
    `Por qué la línea salta una vez por año: entre ${mes(aj.desde)} y ${mes(aj.hasta)}, los salarios en pesos subieron en promedio ` +
    `${pct(aj.ims_var_media_meses_ajuste[0])} en ${nombreMes(aj.meses_ajuste[0])} y ${pct(aj.ims_var_media_meses_ajuste[1])} en ` +
    `${nombreMes(aj.meses_ajuste[1])}, y ${menosDe(aj.ims_var_media_otros_max)} en los demás meses. El precio de la nafta, en cambio, ` +
    `cambia en fechas irregulares: no se movió en el ${pct(aj.nafta_meses_sin_cambio_pct, 0)} de los meses y bajó en el ` +
    `${pct(aj.nafta_meses_baja_pct, 0)}. Cada cambio de precio también mueve la línea.`;
  const selMetrica = $<HTMLSelectElement>("sel-metrica");
  const verSaltos = () => { $("nafta-saltos").hidden = selMetrica.value !== "poder"; };
  selMetrica.addEventListener("change", verSaltos);
  verSaltos();
  $("nafta-rotulo").textContent =
    `Serie de una sola fuente (ANCAP). Desde ${mes(cifras.contraste_ipc.desde)} el precio coincide con el del IPC del INE ` +
    `(precio medio publicado hasta ${mes(meta.ipc_base_actual)}; después, proyectado con el índice de la nafta); antes no hay con qué ` +
    `contrastarlo (ver «Límites»).`;

  // ---- cambios de producto y de moneda (desde los datos)
  const cad = meta.cadena_productos;
  $("nafta-texto-productos").innerHTML =
    `<strong>Qué nafta se sigue.</strong> ANCAP cambió el nombre y la especificación de la nafta súper varias veces. ` +
    `La serie toma, en cada época, la que publica como súper: ${cad.map((p) => `«${p.producto}» (${p.desde.slice(0, 4)}–${p.hasta.slice(0, 4)})`).join(", ")}. ` +
    `No es exactamente el mismo producto a lo largo de los años. Entre ${cad[1].desde.slice(0, 4)} y ${cad[1].hasta.slice(0, 4)} ANCAP vendía además ` +
    `la «95 EcoSupra», entre ${uno(cifras.sensibilidad_ecosupra_pct.min)} % y ${uno(cifras.sensibilidad_ecosupra_pct.max)} % más cara; con ella, ` +
    `esos años saldrían algo más caros. Se eligió la «95 Supra» por continuidad del nombre.`;
  const cm = meta.cambios_moneda;
  $("nafta-texto-moneda").innerHTML =
    `<strong>Tres monedas.</strong> ANCAP publica cada precio en la moneda de su época. El ${dia(cm[0].fecha)} empezó el ` +
    `${cm[0].a}, equivalente a ${entero(cm[0].equivalencia)} ${cm[0].de} (${enlacesNorma(cm[0])}), y el ` +
    `${dia(cm[1].fecha)} el ${cm[1].a}, equivalente a ${entero(cm[1].equivalencia)} ${cm[1].de} ` +
    `(${enlacesNorma(cm[1])}). Antes de comparar, todos los precios se pasan a pesos uruguayos.`;

  // ---- calculadora
  const inSueldo = $<HTMLInputElement>("calc-sueldo");
  const inHoras = $<HTMLInputElement>("calc-horas");
  const inTanque = $<HTMLInputElement>("calc-tanque");
  const selAnio = $<HTMLSelectElement>("calc-anio");
  inSueldo.value = String(Math.round(cifras.smn_vigente.importe));
  inHoras.value = String(cifras.horas_mes_supuesto);
  inTanque.value = String(cifras.tanque_litros_supuesto);
  selAnio.replaceChildren(...cifras.anios_base.map((a) => new Option(String(a), String(a), String(a) === anioRef, String(a) === anioRef)));
  $("calc-sueldo-ayuda").textContent =
    `Viene cargado el salario mínimo nacional (${pesos(cifras.smn_vigente.importe)} desde ${mesLargo(cifras.smn_vigente.desde)}, el monto ` +
    `mensual que fija el decreto). Podés poner tu sueldo líquido: así el resultado queda sobre lo que efectivamente cobrás.`;
  $("calc-supuestos").textContent =
    `Precio: ${pesosLitro(pv.precio)} el litro de nafta súper («${pv.producto}»), vigente desde el ${dia(pv.desde)} según ANCAP. ` +
    `Las horas por mes (${cifras.horas_mes_supuesto}, unas ${entero((cifras.horas_mes_supuesto * 12) / 52)} por semana) y el tanque (${cifras.tanque_litros_supuesto} litros) son supuestos: cambialos.`;

  // Misma definición que las cifras de la página (cociente de promedios): poder de compra de un
  // período = promedio del salario real ÷ promedio del precio real.
  const poderDe = (fs: FilaNafta[]) => mean(fs, (f) => f.salario_real)! / mean(fs, (f) => f.precio_real)!;
  const poderReciente = poderDe(series.filter((f) => f.mes >= v.desde && f.mes <= v.hasta));
  const poderAnio = (a: number) => poderDe(series.filter((f) => +f.mes.slice(0, 4) === a));

  function calcular() {
    const sueldo = +inSueldo.value, horas = +inHoras.value, tanque = +inTanque.value, anio = +selAnio.value;
    if (!(sueldo > 0 && horas > 0 && tanque > 0)) {
      $("calc-resultado").innerHTML = `<p>Ingresá un sueldo, horas y litros mayores que cero.</p>`;
      return;
    }
    const litros = sueldo / pv.precio;
    const horasTanque = (tanque * pv.precio) / (sueldo / horas);
    // Estimación: el sueldo se mueve como el salario real promedio; la nafta, como su precio real.
    const litrosAnio = litros * (poderAnio(anio) / poderReciente);
    $("calc-resultado").innerHTML = `
      <p class="calc__grande"><strong>${entero(litros)}</strong> litros por mes</p>
      <p>Con el precio vigente desde el ${dia(pv.desde)} (${pesosLitro(pv.precio)}).</p>
      <p>Llenar un tanque de ${entero(tanque)} litros lleva <strong>${uno(horasTanque)} horas</strong> de trabajo.</p>
      <p>En ${anio}, un sueldo equivalente compraba unos <strong>${entero(litrosAnio)} litros</strong>.</p>
      <p class="calc__nota">Estimación propia: supone que tu sueldo varió igual que el salario real promedio del INE.
        Compara el salario real promedio ÷ el precio real promedio de ${anio} con los de los últimos 12 meses (${ventana}).</p>`;
  }
  for (const e of [inSueldo, inHoras, inTanque, selAnio]) e.addEventListener("input", calcular);
  calcular();

  // ---- tabla y CSV
  const cols: Columna<FilaNafta>[] = [
    ["Mes", (f) => mes(f.mes), (f) => f.mes],
    ["Nafta súper ($ del mes por litro)", (f) => sig(f.precio_nominal), (f) => f.precio_nominal],
    [`Nafta súper ($ de ${mes(meta.pesos_de)} por litro)`, (f) => uno(f.precio_real), (f) => f.precio_real],
    ["Litros por salario mínimo", (f) => (f.litros_smn == null ? "—" : uno(f.litros_smn)), (f) => f.litros_smn ?? ""],
    ["Salario real (jul-2008 = 100)", (f) => uno(f.salario_real), (f) => f.salario_real],
  ];
  tablaYCsv(series, cols, $("tabla-nafta"), $("btn-csv-nafta"), "nafta_uruguay.csv");

  // ---- límites, metodología y fuentes
  $("limite-nafta").innerHTML =
    `<strong>Nafta: precio publicado por ANCAP.</strong> Es el precio de venta al público de la lista histórica de ANCAP, ` +
    `cuya nota dice que «los precios actuales incluyen los impuestos correspondientes». El promedio de cada mes coincide con el precio medio ` +
    `de la nafta en el IPC del INE (publicado hasta ${mes(meta.ipc_base_actual)}; después, proyectado con el índice de la nafta de la base 2022) ` +
    `en los ${cifras.contraste_ipc.meses} meses con dato (${mes(cifras.contraste_ipc.desde)} a ${mes(cifras.contraste_ipc.hasta)}), ` +
    `con una diferencia máxima de ${uno(cifras.contraste_ipc.dif_max_pct)} %. Antes de ${cifras.contraste_ipc.desde.slice(0, 4)} ` +
    `no hay una segunda fuente oficial para contrastar la lista de ANCAP: si faltara algún cambio de precio, no se vería. ` +
    `Antes de ${cifras.contraste_ipc.desde.slice(0, 4)}, el tramo más largo sin cambios es el que va del ${dia(cifras.precio_fijo_mas_largo.desde)} al ${dia(cifras.precio_fijo_mas_largo.hasta)} ` +
    `(${entero(cifras.precio_fijo_mas_largo.dias)} días): la lista no registra cambios en ningún combustible. Puede ser un período sin ajustes ` +
    `o un cambio que falta en la lista; no se pudo comprobar [sin verificar]. Por eso el gráfico arranca en ` +
    `${cifras.contraste_ipc.desde.slice(0, 4)} y la serie completa se rotula como de una sola fuente.`;
  $("metodo-nafta").innerHTML =
    `<strong>Nafta:</strong> cada precio de ANCAP rige desde su fecha hasta el siguiente; el precio de cada mes es el promedio ` +
    `ponderado por los días en que rigió cada uno (como el IPC, que promedia el mes). <strong>Precio real:</strong> precio del mes × IPC de ` +
    `${mesLargo(meta.pesos_de)} ÷ IPC del mes. <strong>Litros por salario mínimo:</strong> salario mínimo vigente ÷ precio del mes. ` +
    `<strong>Poder de compra en nafta:</strong> salario real del INE (el del capítulo 01) ÷ precio real, con ${anioRef} = 100. ` +
    `<strong>Comparaciones entre períodos</strong> (titular, bajada y calculadora): ${cifras.definicion_periodos}, es decir, ` +
    `salario real promedio del período ÷ precio real promedio del período. Así cada variación del capítulo 02 se deduce de las ` +
    `del capítulo 01: (1 + variación de los litros) = (1 + variación del salario real) ÷ (1 + variación del precio real).`;
  const tbody = $("tabla-fuentes");
  const ya = new Set([...tbody.querySelectorAll("td.chico:nth-child(3)")].map((td) => td.textContent));
  tbody.insertAdjacentHTML("beforeend", meta.fuentes.filter((f) => !ya.has(f.archivo)).map((f) => `
    <tr><td>${f.organismo}</td><td><a href="${encodeURI(f.url)}" rel="noopener">${f.titulo}</a></td>
    <td class="chico">${f.archivo}</td><td class="chico">${dia(f.consultado)}</td></tr>`).join("") +
    meta.cambios_moneda.map((m) => `
    <tr><td>IMPO</td><td>${enlacesNorma(m)}: ${m.a} = ${entero(m.equivalencia)} ${m.de}</td>
    <td class="chico">texto de la norma</td><td class="chico">${dia(m.consultado)}</td></tr>`).join(""));
}
