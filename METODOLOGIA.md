# Metodología (documento vivo)

Este archivo se va escribiendo **a medida que se trabaja**. Es la base de la sección "Metodología y fuentes" de la página: tiene que poder leerlo una persona que no vio el proceso. Cada decisión de limpieza, cada fórmula y cada herramienta se anota acá en el momento en que se usa, con fecha. Lo que no esté verificado se marca **[sin verificar]**; lo que todavía no se hizo, **[pendiente]**.

## 1. Pregunta
¿Rendía más la plata antes? Se compara la evolución de los salarios con la de los precios de bienes y servicios de consumo cotidiano en Uruguay.

## 2. Fuentes (todas oficiales)
| Dato | Organismo | Archivo en el proyecto | Período | Estado |
|---|---|---|---|---|
| IPC general | INE | 01_Precios_IPC/IPC_general_desde1937_base2022.xlsx | 07/1937 → | Verificado (1/12/2026) |
| IPC por división | INE | 01_Precios_IPC/IPC_por_division_… | 12/2010 → | Verificado |
| IPC por producto | INE | 01_Precios_IPC/IPC_por_producto_… (2 archivos: base 2010 y base 2022) | 12/2010 → | Verificado (1/12/2026) |
| Índice Medio de Salarios (IMS) y salario real | INE | 02_Salarios_IMS_y_Minimo/IMS_… | 01/1968 → | Verificado |
| Salario mínimo nacional | INE | 02_Salarios_IMS_y_Minimo/SALARIO_MINIMO_… | 1969 → | Verificado (toda la serie en pesos uruguayos actuales) |
| Precio de venta al público de combustibles | ANCAP | 04_Combustibles/ANCAP_historico_… (HTML) | 12/1974 → | Verificado (cruce con IPC); fechas de cambio de moneda [sin verificar] |
| Precios del súper (SIPC) | MEF | no descargado | 2007 → | [pendiente: decidir en Fase 5] |
| Componentes del PPI | URSEA | 04_Combustibles/PPI_componentes_… | 11/2020 → 09/2026 | Verificado (solo referencia) |
| Alquileres vigentes (precio y cantidad) | INE | 05_Alquileres_INE/ (serie cerrada y abierta) | 2019 → | Verificado parcialmente |
| Viviendas, población | INE, Censo 2023 | 06_Censo_2023/ | 2023 | Verificado |

Fecha de consulta y huella (SHA-256) de cada archivo: `00_LOG_descargas.csv`.

## 3. Herramientas
Descarga: script en Python (solo librería estándar) que acepta únicamente dominios oficiales, valida el tipo de archivo y guarda la huella SHA-256 de cada archivo (también de los ya descargados, para detectar si alguno cambia). Lectura y verificación de fuentes (1/12/2026): Python 3.11.9, pandas 2.3.3, openpyxl 3.1.5, xlrd 2.0.2, lxml 6.2.1, beautifulsoup4 4.15.0 (lista en `requirements.txt`). Visualización: [pendiente: D3 u otra, con versión]. Publicación: [pendiente].

## 4. Limpieza de datos
Se anota por base: qué problemas se encontraron (valores faltantes, duplicados, cambios de unidad, filas de notas), qué se hizo y por qué. Nada se corrige "a ojo": cada decisión queda acá y en el script.
[pendiente: se completa en la Fase 1]

## 5. Cálculos y fórmulas
Cada indicador con su fórmula, unidades y base. Ejemplos a documentar cuando se calculen: salario real = salario nominal ÷ IPC (reindexado a una base común); poder de compra en litros = salario ÷ precio por litro (misma moneda y mismo mes).
[pendiente]

## 6. Verificaciones
Cada cifra publicada se contrasta con un valor oficial publicado y/o se recalcula por un segundo camino independiente. Se listan acá con fecha y resultado.
Hechas el 1/12/2026: IPC ene-2026 = 115,36 y jun-2026 = 118,13 (coincide con DGI); IMS dic-2018 = 302,34, may-2020 = 343,61, may-2021 = 365,76 y variación 12 meses a sep-2025 = 5,52 % (coincide con boletines INE); salario mínimo 1/1/2015 = $10.000 (coincide con el decreto); Censo 2023: los 19 departamentos suman 3.499.451 habitantes.
Hechas el 1/12/2026 (verificación de fuentes), con dos lecturas independientes (pandas por un lado; openpyxl, xlrd y expresiones regulares por otro, con el mismo resultado):
- El IPC general base 2010, reescalado a octubre 2022 = 100, coincide exactamente con la serie oficial base 2022 en los 143 meses de dic-2010 a oct-2022 (diferencia máxima 0,000). Es decir, el INE empalma encadenando en octubre 2022.
- La fila "general" del IPC por producto base 2022 coincide con el IPC general (diferencia ≤ 0,001) y la división Alimentos coincide con el archivo por división (diferencia 0). El "Total País" del archivo Montevideo/Interior coincide con el IPC general (diferencia 0).
- Nafta, dos caminos: precio de la Super 95 publicado por ANCAP vs. precio medio de la nafta en el IPC: 28,80 vs 28,83 (dic-2010), 54,95 vs 55,06 (dic-2018), 74,88 vs 75,00 (oct-2022). Proyectando el precio medio de oct-2022 con el índice de la nafta base 2022: 90,58 vs 90,45 de ANCAP en oct-2026 (diferencia 0,15 %). La pequeña diferencia se explica porque el IPC promedia el mes y ANCAP da el precio vigente desde una fecha.
- Salario mínimo: el encabezado del INE dice "pesos uruguayos" para toda la serie y ninguno de los 119 ajustes cae a menos de la mitad ni se triplica (no hay saltos por cambio de moneda).

## 7. Cambios de base y de metodología (y cómo se trataron)
- IPC: cambio de base a octubre 2022 = 100. La serie por división ya viene en esa base desde 12/2010, sin empalme. Las series por producto vienen en dos archivos (base 2010 y base 2022). Decisión (1/12/2026): se empalman como lo hace el INE con el índice general, encadenando en octubre 2022 (índice base 2010 reescalado para que oct-2022 = 100; desde ahí, la serie base 2022). Advertencia: con la base 2022 cambió la canasta y la definición de los productos (la nafta pasó de pesar 1,6 % a 3,5 % del IPC; cambian nombres y códigos de nafta, gasoil y alquiler). La serie empalmada muestra la variación de precios de cada producto, pero no es una medición idéntica antes y después de 2022.
  Fuente exacta de las ponderaciones (columna "Ponderación", expresada como fracción del total del IPC):

  | Producto | Base dic-2010 (`IPC_por_producto_Pais_2011-2022_base2010.xls`, las 3 hojas, columna C) | Base oct-2022 (`IPC_por_producto_Pais_desde2022-11_base2022.xlsx`, hoja "Cuadro 2.0", columna G) |
  |---|---|---|
  | Nafta | código 07221010 "Nafta", fila 412: 0,016086 (1,6 %) | código 07222001 "Nafta, para transporte personal", fila 443: 0,035392 (3,5 %) |
  | Gasoil | código 07221020 "Gas oil", fila 413: 0,005683 (0,57 %) | código 07221001 "Gas Oil, para transporte personal", fila 441: 0,00542 (0,54 %) |
  | Alquiler | código 04110010 "Alquiler de vivienda principal", fila 251: 0,03658 (3,66 %) | código 04110000 "Alquileres", fila 290: 0,035921 (3,59 %) |

  Las ponderaciones salen de las encuestas de gasto de cada base; la explicación de por qué cambian está en la metodología del INE (`01_Precios_IPC/documentos/IPC_metodologia_INE_2022.pdf`) [sin verificar: todavía no se leyó ese documento para este punto].
- Alquileres: la serie cerrada (2019-2026) y la abierta (desde 09/2025) no son comparables en el solapamiento; no se unen.
- Combustibles: el PPI es un precio de referencia de importación, no el precio en surtidor; el precio al público sale de ANCAP. ANCAP publica cada precio en la moneda de su época (pesos, nuevos pesos desde 1975, pesos uruguayos desde 1993; cada cambio divide por 1000). Antes de comparar se pasa todo a pesos uruguayos actuales.
  **[sin verificar] Cambios de moneda de 1975 y 1993.** Lo que muestran los datos: el último precio en pesos viejos es del 10/04/1975 (Super: 1.200) y el primero en nuevos pesos del 04/10/1975 (1,30); el último en nuevos pesos es del 14/11/1992 (2.530) y el primero en pesos uruguayos del 05/03/1993 (2,61). Ambos saltos son de aproximadamente ÷1000. **Fuente oficial que falta:** las normas que crearon el nuevo peso (1975) y el peso uruguayo (1993), con su fecha de entrada en vigencia y su equivalencia (1.000 a 1), consultadas en el BCU o en IMPO (Centro de Información Oficial). Hasta tenerlas, la conversión ÷1000 no se usa en la página. Se resuelve antes de la Fase 3. Los productos cambian de nombre y especificación a lo largo de la serie (Super → 95 Supra → Super 95 SP → Super 95 30-S); la equivalencia entre eras se documenta en la Fase 3 [pendiente].
- Salario mínimo: el INE ya lo expresa todo en pesos uruguayos actuales; no requiere conversión.
- Censo 2023: el cuadro descargado (`Censo2023_viviendas_por_area_y_tenencia.xlsx`, Cuadro 1 de Hogares) cuenta hogares particulares por tenencia, con datos ponderados; no incluye viviendas desocupadas. **[pendiente, Fase 4]:** buscar en los tabulados oficiales del Censo 2023 (INE) el cuadro de viviendas particulares por condición de ocupación (ocupadas / desocupadas) por departamento, bajarlo con el script de descarga y verificarlo contra el total publicado.
- Precios del súper: el SIPC (MEF) se deja para la Fase 5 (decisión del 1/12/2026). Hasta entonces, el capítulo del súper se apoya en la división 01 "Alimentos y bebidas no alcohólicas" del IPC.

## 8. Limitaciones
[pendiente: se completa a medida que aparecen. Ejemplos ya conocidos: promedios que ocultan diferencias entre personas; el IPC mide una canasta promedio, no la de cada hogar.]

## 9. Registro de cambios
- 1/12/2026: estructura del documento y verificaciones iniciales de fuentes.
- 1/12/2026: verificación de fuentes completa (IPC por producto en dos bases y su empalme, precios de ANCAP, unidad del salario mínimo, disponibilidad de precios del súper).
