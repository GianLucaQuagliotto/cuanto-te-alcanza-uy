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
