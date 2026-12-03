// Partes fijas de «Metodología» (tablas, glosario y pasos). Van acá y no en index.html porque llevan
// números (años, versiones, horas): chequeos.py exige que index.html no tenga ninguno escrito a mano.
// Lo que es dato (horas del supuesto, mes del cambio de base del IPC) llega como argumento desde canasta.json.
const $ = (id: string) => document.getElementById(id)!;
const filas = (xs: string[][]) => xs.map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join("")}</tr>`).join("");
const VENTANA_MESES = 12; // «hoy» = promedio de los últimos 12 meses con datos (definición, no dato)

export function metodologiaFija(d: { horas: number; ipcBase: string }) {
  // Primera columna en una sola línea («01 · Salarios»); los problemas de datos van en la fila de su capítulo.
  $("tabla-decisiones").innerHTML = filas([
    ["01 · Salarios", "INE: Índice Medio de Salarios, IPC y Salario Mínimo Nacional",
      `Salario real del INE; el mínimo se lleva a pesos de hoy con el IPC. El IPC cambió de base en ${d.ipcBase}: se usa la serie que encadena el INE.`],
    ["02 · Nafta", "ANCAP: precios de venta al público; INE: IPC y salarios; IMPO: cambios de moneda",
      "Se sigue la nafta que ANCAP publica como súper. Sus precios vienen en tres monedas: todo se pasó a pesos uruguayos con las equivalencias legales."],
    ["03 · Alquiler", "INE: índice de alquiler del IPC, panel de alquileres con garantía y Censo 2023; IDE Uruguay: límites",
      "El índice muestra cuánto cambió el precio; el panel, cuánto se paga. Las dos series del panel no se pegan: se dibujan por separado. Los microdatos del Censo nunca se publican, solo totales por departamento."],
    ["04 · Comida", "INE: Canasta Básica Alimentaria (metodología 2017) e IPC de alimentos",
      "La canasta es un piso (línea de indigencia), no el gasto de un hogar."],
    ["05 · Conclusión", "Las cifras de los cuatro capítulos",
      "Una sola fórmula para comparar períodos: cociente de promedios; solo contra años con los doce meses."],
  ]);
  $("tabla-numeros").innerHTML = filas([
    ["Salario real", "índice de salarios ÷ IPC (julio 2008 = 100)", "INE"],
    ["Salario mínimo real", "salario mínimo vigente × IPC del último mes ÷ IPC del mes", "INE, IMPO"],
    ["Precio real de la nafta", "precio del mes × IPC del último mes ÷ IPC del mes", "ANCAP, INE"],
    ["Litros por salario mínimo", "salario mínimo ÷ precio del litro", "ANCAP, INE"],
    ["Poder de compra (nafta, alquiler, comida)", "salario real ÷ precio real del rubro", "INE, ANCAP"],
    ["Alquiler real y comida real", "índice del rubro ÷ IPC general", "INE"],
    ["Alquiler en % del salario mínimo", "alquiler promedio del mes ÷ salario mínimo del mes", "INE"],
    ["Canasta en horas de trabajo", `canasta ÷ (salario mínimo ÷ ${d.horas} horas)`, "INE"],
    ["Variación entre períodos", `promedio de los últimos ${VENTANA_MESES} meses ÷ promedio del año elegido − 1`, "cálculo propio"],
  ]);
  const glosario: [string, string][] = [
    ["IPC", "Índice de los Precios del Consumo (INE): cuánto cambian los precios de la canasta de un hogar promedio."],
    ["IMS", "Índice Medio de Salarios (INE): cuánto cambian los salarios del trabajo formal."],
    ["SMN", "Salario Mínimo Nacional: el piso mensual que fija el Poder Ejecutivo por decreto."],
    ["CBA", "Canasta Básica Alimentaria (INE): costo mínimo de la comida de una persona; es la línea de indigencia."],
    ["INE", "Instituto Nacional de Estadística."],
    ["ANCAP", "Administración Nacional de Combustibles, Alcohol y Portland: publica los precios de los combustibles."],
    ["IMPO", "Centro de Información Oficial: publica las leyes y los decretos."],
    ["Real", "Descontada la inflación: un valor «real» se mide en pesos de un mismo mes."],
    ["Base 100", "Forma de mostrar un índice: el promedio del año elegido vale 100, y 110 quiere decir un 10 % más."],
    ["Cociente de promedios", "Para comparar dos períodos se promedia cada dato en cada período y después se divide; no se promedian cocientes mes a mes."],
  ];
  $("glosario").innerHTML = glosario.map(([t, x]) => `<dt>${t}</dt><dd>${x}</dd>`).join("");
  $("pasos-reproducir").innerHTML = [
    "Instalar Python 3.11 y Node 24, y las dependencias de Python (pandas y los lectores de Excel): <code>pip install -r requirements.txt</code>.",
    "Bajar los archivos oficiales con Python: <code>python scripts/descargar_datos.py</code>.",
    "Limpiarlos con pandas: <code>python scripts/limpiar_datos.py</code>.",
    "Calcular las cifras de la página: <code>python scripts/exportar_web.py</code>.",
    "Correr los controles: <code>python scripts/chequeos.py</code> (tienen que pasar todos).",
    "Ver la página (TypeScript, Vite y D3): en la carpeta <code>web</code>, <code>npm install</code> y <code>npm run dev</code>. El código está en GitHub y Vercel publica la página con <code>npm run build</code>.",
  ].map((t) => `<li>${t}</li>`).join("");
}
