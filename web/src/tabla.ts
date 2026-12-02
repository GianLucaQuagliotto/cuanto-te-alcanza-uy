// Tabla desplegable "Ver datos en tabla" + botón "Descargar CSV", comunes a todos los capítulos.
// La columna titulada "Nota" no ocupa lugar en la tabla visible: si está vacía en todas las filas se
// omite, y si algún mes tiene nota, se marca con * junto al mes y el texto va al pie. El CSV la conserva.
export type Columna<F> = [titulo: string, enTabla: (f: F) => string, enCsv: (f: F) => string | number];

const NOTA = "Nota";

// Nota del dato en palabras para la tabla (el CSV conserva el texto original).
export const notaLegible = (nota?: string | null) =>
  (nota ?? "").replace("IMS/IPC", "el índice medio de salarios (IMS) ÷ IPC");

export function tablaYCsv<F>(filas: F[], cols: Columna<F>[], caja: HTMLElement, boton: HTMLElement, archivo: string) {
  const inversa = [...filas].reverse(); // lo más reciente arriba
  const nota = cols.find((k) => k[0] === NOTA);
  const visibles = cols.filter((k) => k !== nota);
  // Una marca por motivo distinto: *, **, …
  const marcas = new Map<string, { marca: string; filas: string[] }>();
  if (nota) for (const f of inversa) {
    const motivo = nota[1](f); // texto legible de la nota (el CSV guarda el original)
    if (!motivo) continue;
    if (!marcas.has(motivo)) marcas.set(motivo, { marca: "*".repeat(marcas.size + 1), filas: [] });
    marcas.get(motivo)!.filas.push(visibles[0][1](f));
  }
  const celda = (f: F, k: Columna<F>, i: number) => {
    const t = k[1](f);
    const m = i === 0 && nota ? marcas.get(nota[1](f))?.marca : undefined;
    return m ? `${t}<sup class="tabla-marca">${m}</sup>` : t;
  };
  // Encabezados en dos renglones como máximo: ancho mínimo ≈ mitad del título (lo usan las tablas anchas).
  const th = (t: string) => `<th scope="col" style="--min-th:${Math.ceil(t.length / 2) + 4}ch">${t}</th>`;
  caja.innerHTML = `<table><thead><tr>${visibles.map((k) => th(k[0])).join("")}</tr></thead>
    <tbody>${inversa.map((f) => `<tr>${visibles.map((k, i) => `<td>${celda(f, k, i)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
  caja.nextElementSibling?.classList.contains("tabla-pie") && caja.nextElementSibling.remove();
  if (marcas.size) {
    // Cada nota dice qué meses, qué significa la marca y el motivo real (sin la etiqueta repetida).
    const notas = [...marcas].map(([motivo, { marca, filas }]) =>
      `<p>${marca} <strong>${filas.join(" y ")}: sin verificar.</strong> ` +
      `${motivo.replace(/^\[sin verificar\]\s*/, "").replace(/^./, (c) => c.toUpperCase())}. ` +
      `Se muestra el dato oficial tal cual, sin corregirlo (ver «[sin verificar]» en Metodología).</p>`);
    caja.insertAdjacentHTML("afterend", `<div class="tabla-pie">${notas.join("")}</div>`);
  }
  boton.addEventListener("click", () => {
    const esc = (x: unknown) => (/[",\n]/.test(String(x)) ? `"${String(x).replace(/"/g, '""')}"` : String(x));
    const csv = [cols.map((k) => esc(k[0])).join(","), ...filas.map((f) => cols.map((k) => esc(k[2](f))).join(","))].join("\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob(["﻿" + csv], { type: "text/csv;charset=utf-8" }));
    a.download = archivo;
    a.click();
    URL.revokeObjectURL(a.href);
  });
}
