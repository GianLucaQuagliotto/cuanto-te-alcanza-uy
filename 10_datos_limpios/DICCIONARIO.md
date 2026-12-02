# Diccionario de datos limpios

Generados por `python scripts/limpiar_datos.py` a partir de los archivos originales (carpetas 01-06, que no se modifican). Controlados por `python scripts/chequeos.py`.
Formato común: CSV en UTF-8, separador coma, punto decimal, fechas `AAAA-MM-DD` (las series mensuales usan el día 1). Celda vacía = dato no publicado. La columna `nota` explica cualquier valor marcado; **[sin verificar]** = dudoso, no se corrigió.

## ipc_general.csv — INE, IPC Total País (07/1937 – 10/2026)
| Columna | Unidad / descripción |
|---|---|
| fecha | mes |
| indice | índice, base octubre 2022 = 100 (en 1937 vale ≈1,6e-7: es un número muy chico, no un cero) |
| var_mensual_pct | variación mensual publicada por el INE, en % (vacía en el primer mes) |
Fuente: `01_Precios_IPC/IPC_general_desde1937_base2022.xlsx`.

## ipc_region.csv — INE, IPC por región (12/2010 – 10/2026)
`fecha`, `region` (Total país / Montevideo / Interior), `indice` (base oct-2022 = 100), `nota`.
Advertencia: Interior ago-2026 repite exactamente jul-2026 y no es coherente con el total país **[sin verificar]**.
Fuente: `01_Precios_IPC/IPC_general_Pais_Montevideo_Interior_desde2010_base2022.xlsx`.

## ipc_division.csv — INE, IPC por división (12/2010 – 10/2026)
`fecha`, `division` (código 01-13), `division_nombre` (leyenda del archivo), `indice` (base oct-2022 = 100).
Fuente: `01_Precios_IPC/IPC_por_division_Pais_desde2010_base2022.xlsx`.

## ipc_producto_base2010.csv — INE, IPC por rubro, base diciembre 2010 (12/2010 – 10/2022)
| Columna | Unidad / descripción |
|---|---|
| fecha | mes |
| codigo | código del INE como texto (conserva ceros a la izquierda); `general` = índice general |
| nivel | general / division (2 dígitos) / grupo (3) / clase (4) / subclase (5) / producto (8) |
| nombre | nombre del rubro (cuando cambia solo una tilde entre hojas, se usa el más reciente) |
| ponderacion | fracción del gasto total del IPC (suma 1 en cada nivel) |
| precio_medio | pesos uruguayos corrientes; solo para ~142 productos. Gasoil solo hasta 04/2014 |
| indice | base dic-2010 = 100, publicado con 2 decimales |
| var_mensual_pct | variación mensual publicada, en % (2 decimales) |
| nota | "Cuota mutual particular" y "Tickets de medicamentos" traen precio 0 en todos los meses: se dejó vacío |
Fuente: `01_Precios_IPC/IPC_por_producto_Pais_2011-2022_base2010.xls` (3 hojas).

## ipc_producto_base2022.csv — INE, IPC por rubro, base octubre 2022 (10/2022 – 10/2026)
`fecha`, `codigo`, `nivel` (general/division/grupo/clase/subclase/producto), `nombre`, `ponderacion` (fracción; 1 para general), `indice` (base oct-2022 = 100).
Fuente: `01_Precios_IPC/IPC_por_producto_Pais_desde2022-11_base2022.xlsx`.

## ipc_producto_empalme.csv — cálculo propio con datos del INE (12/2010 – 10/2026)
| Columna | Unidad / descripción |
|---|---|
| producto | general / alquiler / nafta / gasoil |
| indice | base oct-2022 = 100. Hasta oct-2022: índice base 2010 × 100 ÷ (su valor de oct-2022); desde nov-2022: índice base 2022 |
| tramo | "base 2010 reescalada" o "base 2022" |
| codigo_origen, nombre_origen | rubro del INE usado en cada tramo |
| nota | en oct-2022 cambian canasta, ponderación y definición del rubro |
Es **cálculo propio** (mismo método que usa el INE para el índice general; comprobado: el general empalmado coincide con el oficial con diferencia ≤0,0006).

## ims_nominal_real.csv — INE, Índice Medio de Salarios (01/1968 – 10/2026)
| Columna | Unidad / descripción |
|---|---|
| ims_nominal | índice nominal, base julio 2008 = 100 |
| ims_nominal_var_pct | variación mensual publicada, % |
| salario_real | índice de salario real oficial, base jul-2008 = 100 |
| salario_real_privado, salario_real_publico | idem por sector (desde 01/1996) |
| salario_real_recalculado | **cálculo propio**: ims_nominal ÷ (IPC ÷ IPC de jul-2008) |
| dif_recalculo_pct | (recalculado ÷ oficial − 1) × 100 |
| nota | jun-1974 y jun-1990: el oficial no coincide con IMS/IPC **[sin verificar]** (en esos dos meses la web usa IMS ÷ IPC desde el 2/12/2026; ver METODOLOGIA.md, «Diferencias conocidas») |
Fuente: los 3 archivos `02_Salarios_IMS_y_Minimo/IMS_*.xls`.

## salario_minimo.csv — INE/MTSS, Salario Mínimo Nacional (12/1969 – 07/2026)
`fecha_vigencia` (día en que empieza a regir), `importe_pesos_uy` (importe mensual, mayores de 18 años, en **pesos uruguayos actuales** para toda la serie: por eso 1969 vale 0,01), `texto_original`.
Fuente: `02_Salarios_IMS_y_Minimo/SALARIO_MINIMO_NACIONAL_historico.xls`.

## pvp_combustibles.csv — ANCAP, precio de venta al público (12/1974 – 12/2026)
| Columna | Unidad / descripción |
|---|---|
| fecha_vigencia | fecha desde la que rige el precio (no es mensual) |
| era | 0 = tabla más reciente … 6 = 1974-1992; cada era tiene su propio encabezado y productos |
| grupo | nafta / gasoil / queroseno / supergas (agrupación amplia; la equivalencia fina entre productos de distintas eras queda para la Fase 3) |
| producto_original | nombre tal como lo publica ANCAP |
| texto_original | celda tal cual (coma decimal) |
| moneda_original | pesos (anteriores a 1975) / nuevos pesos / pesos uruguayos, según las fechas legales: nuevo peso desde 1/7/1975 (DL 14.316) y peso uruguayo desde 1/3/1993 (Ley 16.226 y Decreto 636/992) |
| precio_moneda_original | precio por litro (supergás: por kg) en la moneda de su época |
| precio_pesos_uy | **cálculo propio**: convertido a pesos uruguayos (÷1000 por cada cambio de moneda) |
| conversion_verificada | True: conversión verificada con el texto de las normas en IMPO (1/12/2026) |
| nota | explica conversiones y el valor ilegible de oct-1990 |
Incluye impuestos; el IVA del gasoil y del supergás cambió en 2007 (nota de ANCAP). Unidad del supergás **[sin verificar]**: la página no la indica.
Fuente: `04_Combustibles/ANCAP_historico_precios_venta_al_publico_1974-2026.html`.

## ppi_ursea.csv — URSEA, componentes del Precio de Paridad de Importación (11/2020 – 09/2026)
Mismas columnas que el original (componentes en US$/m³; `total_precio_ex_planta_2` en $/litro) + `nota`. Referencia de importación, **no** es precio de surtidor. Dos filas (Gas Oil 10S y GLP, cierre 25/08/2026) traen fecha_vigencia repetida: ordenar por `fecha_cierre`.
Fuente: `04_Combustibles/PPI_componentes_URSEA_2020-11_a_2026-09.csv`.

## alquileres.csv — INE, alquileres vigentes por departamento
| Columna | Unidad / descripción |
|---|---|
| serie | cerrada (11/2019 – 03/2026) o abierta (09/2025 – 09/2026). **No se pueden unir** (otra cobertura) |
| codigo_depto | código INE (01 Montevideo … 19 Treinta y Tres); `00` = Total país |
| departamento | nombre con tildes |
| contratos_vigentes | cantidad de contratos |
| precio_promedio | pesos uruguayos corrientes por mes |
Qué contratos cubre cada serie (según los boletines técnicos del INE, 2/12/2026): la **cerrada**, las garantías del Servicio de Garantía de Alquileres (CGN-MEF) y de ANDA, alrededor del 33,5 % de los contratos de alquiler de vivienda; la **abierta**, además fuentes nuevas, alrededor del 55,4 % del mercado (primer semestre 2025), con precio calculado como media recortada al 95 % y cantidades corregidas desde set-2025.
Fuente: los 4 archivos de `05_Alquileres_INE/`.

## censo_poblacion.csv — INE, Censo 2023
`codigo_depto`, `departamento`, `poblacion` (personas), `area_km2`, `densidad_hab_km2`.
Fuente: `06_Censo_2023/Censo2023_poblacion_superficie_densidad_por_departamento.xlsx` (Cuadro 12).

## censo_hogares_tenencia.csv — INE, Censo 2023, hogares particulares (Total País, no por departamento)
| Columna | Unidad / descripción |
|---|---|
| area | Total / Urbana / Rural |
| nivel | total_area / tenencia / subtenencia |
| tenencia | categoría (p. ej. "Inquilino o arrendatario") |
| tenencia_padre | para subtenencias: Propietario o Usufructuario u ocupante |
| categoria_vivienda | materiales de la vivienda; "Total" = todas |
| hogares | cantidad de hogares (datos ponderados; las sumas pueden diferir en 1-2 por redondeo, lo avisa el INE) |
Son **hogares**, no viviendas; no incluye viviendas desocupadas.
Fuente: `06_Censo_2023/Censo2023_viviendas_por_area_y_tenencia.xlsx` (Cuadro 1).

## censo_tenencia_depto.csv — INE, Censo 2023, microdatos: hogares particulares por tenencia y departamento
| Columna | Unidad / descripción |
|---|---|
| codigo_depto, departamento | código INE 01-19 y nombre |
| tenencia | propietario (incluye a quienes la están pagando) / cooperativa / inquilino / ocupante (usufructuario u ocupante) / sin_dato (códigos 8888 y 9898) |
| hogares | hogares particulares ponderados (suma del ponderador W del INE, con todos los decimales) |
| hogares_sin_ponderar | registros de hogar en los microdatos (control; mínimo 40 por celda) |
Hogar = persona de referencia (UNIVERSO 1, PERID 1); tenencia = HOGTE01 (cuestionario de hogar, pregunta 1).
Fuente: microdatos del Censo 2023, personas, versión nov-2026 (ANDA del INE). Genera `scripts/censo_microdatos.py`.

## censo_viviendas_depto.csv — INE, Censo 2023, microdatos: viviendas particulares por condición de ocupación
| Columna | Unidad / descripción |
|---|---|
| codigo_depto, departamento | código INE 01-19 y nombre |
| condicion | ocupada_presentes / ocupada_ausentes / desocupada_uso_temporal / desocupada_alquiler_venta / desocupada_construccion / desocupada_ruinosa / desocupada_vacante / desocupada_ignorado (VIVVO03) |
| viviendas | cantidad de viviendas particulares (VIVVO00 = 1), **sin ponderar**: el INE no pondera viviendas |
Fuente: microdatos del Censo 2023, viviendas, versión may-2026 (ANDA del INE). `censo_microdatos_origen.json` guarda hash y fecha de los dos .rar.

## departamentos.geojson — IDE Uruguay, límites departamentales (datos del 21/06/2019)
Un polígono por departamento (lon/lat, WGS84). Propiedades: `codigo_depto` (código INE 01-19), `departamento` (con tildes), `nombre_original` (como viene en el archivo, sin tildes), `hueco_cerrado_m` (metros entre el primer y el último punto del contorno original, que se cerró: Montevideo 1, Durazno 7, Rocha 20; el resto 0), `fecha_datos`.
El original trae contornos (MultiLineString), no polígonos. Fuente: `11_Mapas_IDE/Limites_departamentales_IDE.geojson`.

## canasta_basica_ine.csv — INE, líneas de pobreza e indigencia per cápita (dos metodologías)
| Columna | Unidad / descripción |
|---|---|
| fecha | mes de los **precios** (AAAA-MM-01). El informe de pobreza del INE rotula estos valores un mes después (mes de la encuesta) |
| metodologia | `2017` (01/2016 – 10/2026) o `2006` (01/2001 – 04/2025). **No se pueden unir**: son canastas distintas |
| region | 2017: Montevideo, Interior · 2006: Montevideo, Interior urbano, Interior rural |
| canasta | `cba` (Canasta Básica Alimentaria = línea de indigencia) · `cbna_inquilinos`, `cbna_no_inquilinos` (no alimentaria) · `cbt_inquilinos`, `cbt_no_inquilinos` (total = línea de pobreza); en 2006 una sola `cbna` y `cbt` |
| valor | pesos uruguayos corrientes por persona por mes |
| nota | vacía, o "sin dato en la planilla del INE (..)" (Interior rural 2001-2005) |
La CBA de un hogar de n personas es `n × cba` (metodología 2017 del INE); la CBNA y la CBT de un hogar llevan escalas de equivalencia y **no** se obtienen multiplicando por n.
Fuente: `03_Canasta_Super_SIPC/INE_CBA_LP_LI_percapita_metodologia2017_desde2016.xls` y `…_metodologia2006_2001-2025.xls`.
