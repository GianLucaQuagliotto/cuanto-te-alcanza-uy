# Canasta (INE) y precios del súper (SIPC, MEF)

Todo se baja con `scripts/descargar_datos.py`.

- **Canasta Básica Alimentaria del INE** (`INE_CBA_LP_LI_…xls`): metodología 2017 (desde 2016, la que usa la página) y 2006 (2001-2025, solo control). No se unen.
- **SIPC** (Sistema de Información de Precios al Consumidor, MEF): catálogo de datos abiertos, Licencia de Datos Abiertos – Uruguay.
  Se bajan solo los archivos chicos (productos, comercios, nota metodológica) y la planilla del reporte mensual de setiembre 2026.
  Los precios diarios por comercio (~1,5 GB por año, 2007-2026) no se bajan: decisión del 2/12/2026, no se usan (opcional para la Fase 7).
  Conjuntos: https://catalogodatos.gub.uy (buscar "Sistema de Información de Precios al Consumidor").
