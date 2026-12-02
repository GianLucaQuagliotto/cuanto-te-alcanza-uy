// Tabla desplegable "Ver datos en tabla" + botón "Descargar CSV", comunes a todos los capítulos.
export type Columna<F> = [titulo: string, enTabla: (f: F) => string, enCsv: (f: F) => string | number];

export function tablaYCsv<F>(filas: F[], cols: Columna<F>[], caja: HTMLElement, boton: HTMLElement, archivo: string) {
  const inversa = [...filas].reverse(); // lo más reciente arriba
  caja.innerHTML = `<table><thead><tr>${cols.map((k) => `<th scope="col">${k[0]}</th>`).join("")}</tr></thead>
    <tbody>${inversa.map((f) => `<tr>${cols.map((k) => `<td>${k[1](f)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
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
