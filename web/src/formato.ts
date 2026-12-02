// Formato de números y fechas en español de Uruguay.
const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "set", "oct", "nov", "dic"];
const MESES_LARGOS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
  "setiembre", "octubre", "noviembre", "diciembre"];

const nf = (min: number, max: number) =>
  new Intl.NumberFormat("es-UY", { minimumFractionDigits: min, maximumFractionDigits: max });

/** 30.369... -> "30,4 %" (sin signo) */
export const pct = (v: number, dec = 1) => `${nf(dec, dec).format(Math.abs(v))} %`; // espacio que no corta: "27,5 %" no se parte
/** 30.369... -> "+30,4 %" / "−6,6 %" */
export const pctSigno = (v: number, dec = 1) => `${v >= 0 ? "+" : "−"}${pct(v, dec)}`;
/** Cota superior para un máximo, sin redondearlo hacia abajo: 0,4495 -> "menos de 0,5 %" (dec = 0: 2,7 -> "menos de 3 %"). */
export const menosDe = (v: number, dec = 1) => `menos de ${pct(Math.floor(Math.abs(v) * 10 ** dec + 1) / 10 ** dec, dec)}`;
export const indice = (v: number) => nf(1, 1).format(v);
export const pesos = (v: number) => `$${nf(0, 0).format(v)}`;
/** Precios por litro: 87.01 -> "$87,01" */
export const pesosLitro = (v: number) => `$${nf(2, 2).format(v)}`;
export const sig = (v: number) =>
  new Intl.NumberFormat("es-UY", { maximumSignificantDigits: 6 }).format(v);

/** "2026-10" -> "oct 2026" */
export const mes = (m: string) => `${MESES[+m.slice(5, 7) - 1]} ${m.slice(0, 4)}`;
/** "2026-10" -> "octubre de 2026" */
export const mesLargo = (m: string) => `${MESES_LARGOS[+m.slice(5, 7) - 1]} de ${m.slice(0, 4)}`;
/** 7 -> "julio" */
export const nombreMes = (m: number) => MESES_LARGOS[m - 1];
/** "2026-12-01" -> "1/12/2026" */
export const dia = (d: string) => `${+d.slice(8, 10)}/${+d.slice(5, 7)}/${d.slice(0, 4)}`;

export const subio = (v: number, masc = true) => (v >= 0 ? (masc ? "subió" : "subieron") : (masc ? "bajó" : "bajaron"));
