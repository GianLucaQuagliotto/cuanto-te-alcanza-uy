# Proyecto Datos UY — "¿Cuánto te alcanza?"

Pregunta central: **¿rendía más la plata antes?** Sueldos vs. precios, nafta, alquileres y deuda en Uruguay,
con datos oficiales y la serie más larga posible.

## Cómo bajar los datos

1. Doble clic en `1_DESCARGAR_TODO.bat` (o `python scripts/descargar_datos.py`).
2. Baja 28 archivos a sus carpetas y crea `00_LOG_descargas.csv` (URL de origen, estado, hash y fecha de cada uno).
3. Si algo falla, volvé a correrlo: saltea lo que ya se bajó.

El script rechaza cualquier link que no sea de un dominio oficial (*.gub.uy o ancap.com.uy) y chequea que cada archivo sea
realmente del tipo que dice (Excel, PDF, CSV) y no una página de error.

## Qué hay en cada carpeta

| Carpeta | Archivos | Para qué |
|---|---|---|
| `01_Precios_IPC` | IPC general desde 1937; IPC por división desde dic 2010; IPC Montevideo vs Interior; IPC por producto (alquiler, nafta, gasoil…) 2011-2022 y desde 11/2022 | Qué se encareció |
| `02_Salarios_IMS_y_Minimo` | Salario real (general y público/privado); índice general de salarios; salario mínimo histórico | Qué pasó con el sueldo |
| `03_Canasta_Super_SIPC` | Canasta Básica Alimentaria y líneas de pobreza del INE (metodologías 2017 y 2006); del SIPC (MEF): productos, comercios y reporte mensual de set-2026 (los precios diarios no se bajan); en `documentos/`, la metodología 2017 y el informe de pobreza del 1er semestre 2026 | Canasta |
| `04_Combustibles` | Precio en surtidor (PVP) de ANCAP 1974-2026 (HTML con tablas); componentes del PPI de URSEA 2020-11 a 2026-09 | La nafta |
| `05_Alquileres_INE` | Alquileres vigentes por departamento (precio y cantidad, serie cerrada + abierta) | Vivienda |
| `06_Censo_2023` | Viviendas por área y tenencia; población y densidad por departamento | Vivienda |
| `11_Mapas_IDE` | Límites departamentales de la IDE (GeoJSON, contornos) | Mapa |
| `07_ECH_Microdatos`, `08_Credito_Tasas_BCU`, `09_Fase2_Jubilaciones_BPS` | Solo `LEEME_manual.md` (descarga manual) | Ingresos, deuda, fase 2 |

## Fuentes verificadas (Fase 0, 1/12/2026)

Cada archivo se abrió y se comprobó contra un valor publicado o por un segundo camino (otro archivo oficial o un recálculo con otra librería). Huella SHA-256 de los 19 archivos en `00_LOG_descargas.csv`.

| Fuente | Archivo | Período | Verificado contra | Entra |
|---|---|---|---|---|
| INE – IPC general | `IPC_general_desde1937_base2022.xlsx` | 07/1937 – 10/2026 | ene-2026 = 115,36 y jun-2026 = 118,13 (DGI) | Sí |
| INE – IPC por producto, base 2010 | `IPC_por_producto_Pais_2011-2022_base2010.xls` | 12/2010 – 10/2022 | dic-2018 general = 186,62; reescalado a oct-2022 = 100 coincide exacto con la serie oficial base 2022 | Sí (alquiler, nafta, gasoil) |
| INE – IPC por producto, base 2022 | `IPC_por_producto_Pais_desde2022-11_base2022.xlsx` | 10/2022 – 10/2026 | Fila general = IPC general (dif. ≤0,001); división 01 = archivo por división (dif. 0) | Sí |
| INE – IPC por división | `IPC_por_division_Pais_desde2010_base2022.xlsx` | 12/2010 – 10/2026 | oct-2022 = 100 en las 13 divisiones; div. 01 = archivo por producto | Sí |
| INE – IPC Montevideo/Interior | `IPC_general_Pais_Montevideo_Interior_desde2010_base2022.xlsx` | 12/2010 – 10/2026 | Total País = IPC general (dif. 0) | Sí |
| INE – IMS y salario real | `IMS_*.xls` (3 archivos) | 01/1968 – 10/2026 | dic-2018 = 302,34; may-2020 = 343,61; may-2021 = 365,76 (boletines INE) | Sí |
| INE/MTSS – Salario mínimo | `SALARIO_MINIMO_NACIONAL_historico.xls` | 12/1969 – 07/2026 (119 ajustes) | 1/1/2015 = $10.000 (decreto) | Sí |
| ANCAP – Precio de venta al público | `ANCAP_historico_precios_venta_al_publico_1974-2026.html` | 12/1974 – 12/2026 | Promedio mensual de la nafta súper vs. precio medio de nafta del IPC: dif. máx. 0,40 % en 191 meses (dic-2010 a oct-2026). Cambios de moneda verificados con las normas (IMPO) | Sí |
| URSEA – Componentes del PPI | `PPI_componentes_URSEA_2020-11_a_2026-09.csv` | 11/2020 – 09/2026 | Solo referencia (no es precio de surtidor) | No (solo contexto) |
| INE – Alquileres vigentes (cerrada y abierta) | 4 archivos en `05_Alquileres_INE` | cerrada 11/2019 – 03/2026; abierta 09/2025 – 09/2026 | Totales = boletines técnicos del INE (set-25, dic-25, mar-26, jun-26, jul-26), exactos; coherencia interna (2/12/2026) | Sí, como panel aparte |
| IDE – Límites departamentales | `11_Mapas_IDE/Limites_departamentales_IDE.geojson` | datos del 21/06/2019 | 19 contornos; área de cada uno vs Censo ±2,7 % | Sí (mapa); licencia [sin verificar] |
| INE – Censo 2023 | 2 archivos en `06_Censo_2023` | 2023 | Población: suma de departamentos = 3.499.451 | Sí |
| INE – Canasta Básica Alimentaria (CBA) | 2 planillas en `03_Canasta_Super_SIPC` (metodología 2017 y 2006) | 2017: 01/2016 – 10/2026; 2006: 01/2001 – 04/2025 | Mayo 2017 = $3.369 / $2.904 (metodología); 60 valores del informe de pobreza (con un mes de corrimiento); reconstrucción aproximada con índices de clase del IPC (±0,7 %, no exacta) | Sí (solo la de 2017) |
| MEF – SIPC (súper) | productos, comercios, nota y reporte mensual set-2026; precios diarios no bajados | 2007 – 2026 (catálogo de datos abiertos; Licencia de Datos Abiertos – Uruguay) | — | No (decisión del 2/12/2026; opcional en Fase 7) |

## Ojo con (va en la metodología del sitio)

- **IPC por producto (empalme oct-2022):** el INE construye su IPC general largo encadenando la base 2010 en oct-2022 (se comprobó: reescalar da exactamente la serie oficial). Para alquiler, nafta y gasoil se usa el mismo método: índice base 2010 × (índice base 2022 / 100) desde oct-2022. Pero en 2022 cambió la canasta: la ponderación de la nafta pasó de 1,6 % a 3,5 %, cambiaron los nombres y códigos de los productos ("Nafta" 07221010 → "Nafta, para transporte personal" 07222001; "Alquiler de vivienda principal" 04110010 → "Alquileres" 04110000). Se avisa en la página.
- **IPC base 2010:** 3 hojas (2011-14, 2015-18, 2019-22), 5 columnas por mes (precio medio, índice, variación, incidencia, vacía). Trae **precio medio** de nafta y alquiler (no de gasoil). Nota (1) en "Marzo 2018": corrige solo alimentos, no afecta estas series.
- **Combustibles (ANCAP):** los precios están **en la moneda de cada época**: pesos hasta el 30/6/1975, nuevos pesos (N$ = $ 1.000) desde el 1/7/1975 (Decreto-Ley 14.316, art. 1) y pesos uruguayos ($ = N$ 1.000) desde el 1/3/1993 (Ley 16.226, art. 498; Decreto 636/992, art. 1); verificado con el texto de las normas en IMPO el 1/12/2026 y con los saltos de los datos (1.200 → 1,30 y 2.530 → 2,61). Todo se pasa a pesos uruguayos antes de comparar. Serie de la nafta súper usada en la web: Super → 95 Supra → Super 95 SP → Super 95 30-S (la 95 EcoSupra de 1993-2003 era 2,8-10,3 % más cara). Antes de dic-2010 no hay segunda fuente para comprobar que la lista esté completa; entre el 16/11/1997 y el 13/07/1999 (604 días) no cambia ningún combustible: posible congelamiento o filas faltantes **[sin verificar]**. La tabla histórica tiene 6 eras con productos distintos (Super/Común → 95 Supra/85 Especial → Super 95 SP… → Super 95 30-S), encabezados con columnas vacías, filas repetidas en los cortes (p. ej. 04/04/2014) y `&nbsp;` en las fechas. Los precios incluyen impuestos; el IVA del gasoil y supergás cambió en 2007.
- **PPI (URSEA):** es el precio de referencia de importación, no el de surtidor, y trae solo 11/2020 a 09/2026 (el catálogo lo rotula "2002-2020", pero ese histórico no está publicado). GLP y Gas Oil 10S repiten la fecha 2026-08-01: ordenar por `fecha_cierre`.
- **Salario mínimo:** toda la serie está en **pesos uruguayos actuales** (lo dice el encabezado y no hay saltos en 1975 ni 1993). Por eso 1969-1980 da fracciones de peso: no es un error.
- **Alquileres:** la serie cerrada y la abierta **no se pueden pegar** (en el solapamiento ≈89 mil vs ≈145 mil contratos y ≈3 % más de precio en la abierta). La abierta viene con los meses en orden descendente. Serie larga: componente alquiler del IPC. Cobertura (boletines del INE): cerrada = garantías SGA + ANDA (≈33,5 % de los contratos); abierta = + fuentes nuevas (≈55,4 %), media recortada al 95 % y cantidades corregidas desde set-2025 (por eso el boletín de abril 2026 ya no coincide con el archivo).
- **Censo, cuadro de viviendas:** son **hogares particulares** por tenencia (sirve para % de inquilinos), datos ponderados; **no trae viviendas vacías**. No hay tabulado publicado con tenencia ni viviendas desocupadas por departamento (revisado 2/12/2026): se calculan de los microdatos del Censo (ANDA del INE; Gian Luca aceptó los términos el 2/12/2026). Ver abajo.
- **Censo, microdatos (2/12/2026):** descarga manual con usuario (`06_Censo_2023/LEEME_manual.md`). Vienen en .rar y en latin-1; se leen sin descomprimir. Personas (2 GB, versión nov-2026) trae el ponderador `W` (suma 3.499.451) y la tenencia del hogar; viviendas (versión may-2026, vigente según el catálogo) **no tiene ponderador**: desocupadas y ocupadas con moradores ausentes no se ajustan por omisión. El diccionario no viene en el .rar y varias fichas del ANDA están vacías: códigos de HOGTE01 tomados del cuestionario censal (1 propietario, 2 cooperativa, 3 inquilino, 4 usufructuario u ocupante). **Los microdatos nunca salen de esa carpeta ni van al repo o la web**; al publicar, mandar copia al INE. La nota del INE sobre viviendas desocupadas (10/01/2025) incluye colectivas y no cierra en el % de Montevideo y Rocha (ver METODOLOGIA).
- **IPC por división:** ya viene en base oct-2022 desde dic-2010; código de división 1 a 13 (leyenda al final del archivo).
- **Todos los Excel traen títulos y notas arriba y abajo:** hay que saltarlos antes de analizar.

## Problemas encontrados en la limpieza (Fase 1, 1/12/2026)

Las tablas limpias están en `10_datos_limpios/` (`python scripts/limpiar_datos.py`; diccionario en `10_datos_limpios/DICCIONARIO.md`). Nada se corrigió: lo dudoso queda marcado en la columna `nota`.
- **IPC Interior, ago-2026:** idéntico a jul-2026 hasta el 6º decimal y no cierra con el total País → probable error del INE **[sin verificar]**.
- **Salario real oficial, jun-1974 y jun-1990:** no coincide con IMS ÷ IPC (−4,6 % y +5,7 %); el resto de los 704 meses sí → **[sin verificar]**. Se guarda también la serie recalculada.
- **ANCAP:** en 1974-2003 "Gasoil" ocupa 3 columnas (colspan) → leer con cuidado o Queroseno/Supergás quedan corridos. Precio "1 80,00" (Común, 03/10/1990) ilegible → vacío.
- **IPC base 2010:** "Cuota mutual particular" y "Tickets de medicamentos" con precio 0 (no publicado); gasoil sin precio medio desde may-2014; índices con 2 decimales.
- **PPI URSEA:** 2 filas con fecha_vigencia mal (repiten ago-2026).
- **Censo, tenencia:** solo Total País (no hay por departamento; ver arriba).
- **Límites departamentales (IDE):** vienen como contornos (MultiLineString), no polígonos; 3 no cierran por 1-20 m. `limpiar_datos.py` los cierra. El hueco central es el embalse de Rincón del Bonete. La ficha del catálogo dio 404 el 2/12/2026 (licencia sin leer).

## Canasta (Fase 5, 2/12/2026)
- **Nombre en la página:** «Canasta básica de alimentos (INE)» (no «canasta del súper»).
- **CBA del INE:** dos planillas con metodologías distintas (2006 y 2017) que **no se unen**. La página usa la de 2017 (desde ene-2016). Incluye comidas fuera del hogar (~10 %) y alcohol (~2 %): no es "la compra del súper".
- **Fechas:** la planilla está fechada por el mes de los precios (comprobado con el IPC por clase). El informe de pobreza del INE muestra los mismos valores rotulados un mes después (mes de la encuesta). No confundir.
- **SIPC (MEF):** precios diarios por comercio y marca (~1,5 GB por año, ~20 GB en total), con Licencia de Datos Abiertos – Uruguay (se puede reutilizar citando proveedor, licencia y conjunto, y aclarando los cambios; no hay que aceptar términos). No es una canasta. Decisión (2/12/2026): no se usa; opcional para la Fase 7.
