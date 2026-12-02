// Estructura de web/public/data/salario_real.json (lo genera scripts/exportar_web.py).
export interface Fila {
  mes: string; // "AAAA-MM"
  salario_real: number; // índice oficial INE, base jul-2008 = 100
  smn_real: number | null; // cálculo propio, pesos de meta.pesos_de
  smn_nominal: number | null; // pesos uruguayos actuales
  ims_nominal: number;
  ipc: number;
  nota?: string; // mes marcado [sin verificar]
}

export interface Fuente {
  organismo: string;
  titulo: string;
  archivo: string;
  url: string;
  consultado: string;
}

export interface Comparacion {
  salario_real_var_pct: number;
  smn_real_var_pct: number;
  ims_nominal_var_pct: number;
  ipc_var_pct: number;
}

// Estructura de web/public/data/nafta.json (lo genera scripts/exportar_web.py).
export interface FilaNafta {
  mes: string;
  precio_nominal: number; // $ por litro, promedio del mes ponderado por días (pesos uruguayos)
  precio_real: number; // $ de meta.pesos_de por litro
  smn_real: number | null; // salario mínimo en $ de meta.pesos_de, desde cifras.smn_desde
  litros_smn: number | null; // salario mínimo ÷ precio del mes, desde cifras.smn_desde
  salario_real: number; // índice oficial INE (el del capítulo 01)
  nota?: string; // mes del salario real marcado [sin verificar]
}

export interface DatosNafta {
  meta: {
    generado: string; pesos_de: string; fuentes: Fuente[];
    cadena_productos: { producto: string; desde: string; hasta: string }[];
    cambios_moneda: { fecha: string; de: string; a: string; equivalencia: number; norma: string; url: string; consultado: string }[];
  };
  cifras: {
    ultimo_mes: string;
    ventana_reciente: { desde: string; hasta: string };
    precio_real_prom_reciente: number;
    litros_smn_prom_reciente: number;
    comparaciones: Record<string, {
      precio_real_var_pct: number; smn_real_var_pct: number; salario_real_var_pct: number;
      litros_smn_var_pct: number; poder_compra_var_pct: number;
      litros_smn_prom_anio: number; precio_real_prom_anio: number;
    }>;
    precio_vigente: { precio: number; desde: string; producto: string };
    smn_vigente: { importe: number; desde: string };
    smn_desde: string;
    tanque_litros_supuesto: number;
    horas_mes_supuesto: number;
    definicion_periodos: string;
    precio_fijo_mas_largo: { desde: string; hasta: string; dias: number };
    contraste_ipc: { desde: string; hasta: string; meses: number; dif_max_pct: number };
    sensibilidad_ecosupra_pct: { min: number; max: number };
    anios_base: number[];
    anios_base_smn: number[];
  };
  series: FilaNafta[];
}

export interface DatosSalario {
  meta: { generado: string; pesos_de: string; ipc_base_actual: string; fuentes: Fuente[] };
  cifras: {
    ultimo_mes: string;
    ventana_reciente: { desde: string; hasta: string };
    salario_real_prom_reciente: number;
    smn_real_prom_reciente: number;
    comparaciones: Record<string, Comparacion>;
    smn_vigente: { importe: number; desde: string };
    smn_desde: string;
    anios_base: number[]; // con las dos series completas
    anios_base_sr: number[]; // solo salario real (serie completa)
  };
  series: Fila[];
}
