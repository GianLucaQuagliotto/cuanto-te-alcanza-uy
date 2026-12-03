// Estructura de web/public/data/salario_real.json (lo genera scripts/exportar_web.py).
export interface Fila {
  mes: string; // "AAAA-MM"
  salario_real: number; // índice oficial INE, base jul-2008 = 100
  smn_real: number | null; // cálculo propio, pesos de meta.pesos_de
  smn_nominal: number | null; // pesos uruguayos actuales
  ims_nominal: number;
  ipc: number;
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
  salario_real: number; // serie del INE, jul-2008 = 100; IMS ÷ IPC en 2 meses (la del capítulo 01)
}

export interface DatosNafta {
  meta: {
    generado: string; pesos_de: string; ipc_base_actual: string; fuentes: Fuente[];
    cadena_productos: { producto: string; desde: string; hasta: string }[];
    cambios_moneda: { fecha: string; de: string; a: string; equivalencia: number; norma: string; url: string;
      normas: { texto: string; url: string }[]; consultado: string }[];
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
    ajustes: { desde: string; hasta: string; meses_ajuste: number[]; ims_var_media_meses_ajuste: number[];
      ims_var_media_otros_max: number; nafta_meses_sin_cambio_pct: number; nafta_meses_baja_pct: number };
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
    contraste_ine: {
      meses: number; coinciden: number; dif_max_resto_pct: number;
      diferencias: { mes: string; ine: number; recalculado: number; dif: number; dif_pct: number }[];
    };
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

// Estructura de web/public/data/alquiler.json (lo genera scripts/exportar_web.py).
export interface FilaAlquilerIpc {
  mes: string;
  ipc_alquiler: number; // índice "alquiler" del IPC, base oct-2022 = 100 (empalme del INE)
  ipc: number; // IPC general, base oct-2022 = 100
  alquiler_real: number; // ipc_alquiler ÷ ipc (la web lo lleva a año base = 100)
  salario_real: number; // serie del INE, jul-2008 = 100; IMS ÷ IPC en 2 meses (la del capítulo 01)
}
export interface FilaPanel {
  serie: "cerrada" | "abierta"; // NO comparables entre sí: nunca se unen
  mes: string;
  precio: number; // $ corrientes por mes
  contratos: number;
  smn: number; // salario mínimo vigente ese mes ($)
  en_smn: number; // precio ÷ smn
}
export interface DeptoAlquiler {
  codigo_depto: string; // "00" = total país
  departamento: string;
  precio: number;
  contratos: number;
  participacion_pct: number;
  en_smn: number;
  precio_var12_pct: number;
  pocos: boolean; // menos de cifras.panel.umbral_pocos_contratos
  max_salto_pct: number; // mayor variación mensual del precio desde set-2025
  // Censo 2023 (una sola foto, 31/5/2023). Tenencia: % de hogares particulares (ponderados).
  // Desocupadas: % de viviendas particulares (recuento sin ponderar; el INE no pondera viviendas).
  pct_inquilinos: number;
  pct_propietarios: number;
  pct_desocupadas: number;
  censo: CensoDepto;
}
export interface CensoDepto {
  hogares: number;
  pct_tenencia: { propietario: number; inquilino: number; cooperativa: number; ocupante: number; sin_dato: number };
  viviendas: number;
  ocupadas_ausentes: number;
  desocupadas: { uso_temporal: number; alquiler_venta: number; construccion: number; ruinosa: number; vacante: number; ignorado: number };
}
export interface DatosAlquiler {
  meta: {
    generado: string; fuentes: Fuente[]; boletines: { mes: string; serie: string; url: string; consultado: string }[];
    nota_desocupadas: { titulo: string; url: string };
    geo: { tolerancia_grados: number; decimales: number; dif_area_max_pct: number }; ipc_base_actual: string;
  };
  cifras: {
    ipc: {
      ultimo_mes: string;
      ventana_reciente: { desde: string; hasta: string };
      comparaciones: Record<string, { alquiler_real_var_pct: number; salario_real_var_pct: number; poder_compra_var_pct: number }>;
      anio_pico_alquiler_real: number;
      ajustes: { desde: string; hasta: string; meses_ajuste: number[]; ims_var_media_meses_ajuste: number[];
        ims_var_media_otros_max: number; alquiler_var_media: number; alquiler_meses_suba_pct: number };
      anios_base: number[];
      definicion_periodos: string;
    };
    panel: {
      ultimo_mes: string; mes_12_antes: string; smn_en_ultimo_mes: number; umbral_pocos_contratos: number; precio_total: number;
      interior: { n_deptos: number; min: { departamento: string; precio: number }; max: { departamento: string; precio: number } };
      contratos_total: number; en_smn_total: number; precio_var12_pct_total: number;
      cerrada: { desde: string; hasta: string; en_smn_ini: number; en_smn_fin: number; contratos_fin: number };
      abierta: { desde: string; hasta: string; contratos_ini: number };
      cobertura: { cerrada: string; abierta: string; aseguradoras: string };
    };
  };
  ipc: FilaAlquilerIpc[];
  panel: FilaPanel[];
  departamentos: DeptoAlquiler[];
}

// ---- Capítulo 04: canasta (canasta.json)
export interface FilaAlimentosIpc {
  mes: string;
  ipc_alimentos: number; // IPC división 01 "Alimentos y bebidas no alcohólicas", base oct-2022 = 100
  ipc: number;
  ims_nominal: number;
  alimentos_real: number; // ipc_alimentos ÷ ipc (la web lo lleva a año base = 100)
  salario_real: number;
}
export interface FilaCba {
  mes: string;
  mvd: number; // CBA per cápita Montevideo, $ del mes (metodología 2017)
  int: number; // CBA per cápita Interior
  smn: number; // salario mínimo vigente ese mes
}
export interface RegionCba {
  cba: number; pct_smn: number; horas_smn: number; var12_pct: number;
  pct_smn_reciente: number; pct_smn_base: number; cba_real_var_pct: number; horas_smn_reciente: number;
}
export interface DatosCanasta {
  meta: { generado: string; fuentes: Fuente[]; metodologia_url: string; ipc_base_actual: string };
  cifras: {
    ipc: {
      ultimo_mes: string;
      ventana_reciente: { desde: string; hasta: string };
      comparaciones: Record<string, { alimentos_real_var_pct: number; salario_real_var_pct: number; poder_compra_var_pct: number }>;
      anio_pico_alimentos_real: number; anio_min_alimentos_real: number;
      ajustes: { desde: string; hasta: string; meses_ajuste: number[]; ims_var_media_meses_ajuste: number[];
        ims_var_media_otros_max: number; alimentos_var_media: number };
      definicion_periodos: string;
    };
    cba: {
      ultimo_mes: string; mes_12_antes: string; anio_base: number; desde: string;
      ventana_reciente: { desde: string; hasta: string };
      smn: number; smn_desde: string; horas_mes_supuesto: number; ipc_var12_pct: number; int_vs_mvd_pct: number;
      mvd: RegionCba; int: RegionCba;
    };
    doc: {
      fuera_del_hogar: { Montevideo: number; Interior: number };
      alcohol: { Montevideo: number; Interior: number };
      kcal_dia: number; productos_lista: number; valor_mayo_2017: { Montevideo: number; Interior: number };
    };
  };
  ipc: FilaAlimentosIpc[];
  cba: FilaCba[];
}

// ---- 05 Conclusión (conclusion.json: una sola lista de filas armada por exportar_web.py)
export interface CompConclusion {
  anio: number; fuente: string; clave?: string; nuevo?: string; viejo?: string;
  var_pct: number; mejora: boolean; color: "verde" | "rojo"; valor_anio: number | null;
}
export interface FilaConclusion {
  id: string; cap: string; ancla: string; rubro?: string; indicador: string; detalle: string; sentido: 1 | -1;
  hoy: { fuente: string; clave: string; unidad: "indice" | "pesos" | "litros" | "horas" | "fraccion_pct";
         valor: number; periodo: { desde?: string; hasta?: string; mes?: string } } | null;
  comp: (CompConclusion | null)[];
}
export interface DatosConclusion {
  meta: { generado: string; pesos_de: string; regla_color: string; umbral_algo_pct: number };
  ventana_reciente: { desde: string; hasta: string };
  titular: string;
  filas: FilaConclusion[];
  selector: {
    anios: number[]; atajos: number[]; inicial: number;
    indicadores: { id: string; var_pct: Record<string, number>; valor_anio: Record<string, number> | null; mejora: Record<string, boolean> }[];
  };
  extra: { panel_precio_total: number; panel_ultimo_mes: string; cba_pct_smn_reciente: number; cba_pct_smn_base: number;
           cba_pct_smn_2020: number; cba_anio_base: number; horas_mes_supuesto: number; cba_desde: string };
}
