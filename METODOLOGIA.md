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

Auditoría hecha el 1/12/2026. El script `scripts/limpiar_datos.py` lee los originales sin modificarlos y escribe 13 tablas en `10_datos_limpios/` (descritas en `10_datos_limpios/DICCIONARIO.md`). Correrlo dos veces produce archivos idénticos byte a byte. Las tablas limpias (CSV) **no se suben al repositorio** mientras no estén confirmadas las condiciones de uso de cada fuente: son derivadas casi directas de los archivos originales. Cualquiera puede regenerarlas con `scripts/descargar_datos.py` y `scripts/limpiar_datos.py`; solo se publica el diccionario. Criterio general: un valor dudoso **no se corrige**; se deja como está (o vacío, si es ilegible) y se explica en la columna `nota` de la tabla.

**IPC general (1937-2026).** Título y notas arriba y abajo del archivo (se toman solo las filas con fecha). 1.072 meses seguidos, sin huecos ni repetidos, sin faltantes. Los valores de 1937 se ven como "0,0" en Excel, pero son números muy chicos (1,6 × 10⁻⁷): no hay ceros. La variación mensual publicada coincide con la recalculada desde el índice (diferencia máxima 0,003 puntos). 121 meses con variación negativa (deflación), casi todos antes de 1965: se dejan.

**IPC por región.** 191 meses, sin huecos. El Total País coincide exactamente con el IPC general. **Problema:** el índice del Interior de agosto 2026 (117,027542) es idéntico, hasta el sexto decimal, al de julio 2026; es el único mes con variación exactamente cero en las tres regiones. Además no cierra con el total: el peso implícito de Montevideo en el índice País — (País − Interior) ÷ (Montevideo − Interior) — es 0,5055 en todos los meses desde nov-2022 y salta a 0,5292 solo en agosto 2026. Probable error de copia en el archivo del INE. Se deja el valor y se marca **[sin verificar]**; no se usa ese mes del Interior hasta confirmarlo.

**IPC por división.** 13 divisiones × 191 meses, sin huecos, sin repetidos; octubre 2022 = 100 en todas. El nombre de cada división se toma de la leyenda al pie del archivo. Las subas más fuertes son en enero en la división Vivienda (hasta 11 % en ene-2017), patrón que se repite todos los años; causa probable: ajustes de tarifas públicas en enero **[sin verificar]**.

**IPC por producto, base 2010.** Tres hojas (2011-14, 2015-18, 2019-22), cinco columnas por mes; la etiqueta "Marzo 2018 (1)" trae una nota al pie que se ignora para leer la fecha. La fila del índice general no tiene código: se le asigna `general`. Los códigos se leen como texto para no perder ceros a la izquierda. 636 rubros × 143 meses, sin repetidos; las ponderaciones suman 1 en cada nivel (división, grupo, clase, subclase, producto). Ocho rubros cambian el nombre entre hojas solo por una tilde ("Sandwiches" / "Sándwiches"): se usa el nombre más reciente. "Cuota mutual particular" y "Tickets de medicamentos" traen precio medio 0 en todos los meses: no es un precio, es que no se publica, y se deja vacío. El gasoil tiene precio medio solo de dic-2010 a abr-2014 (después el INE no lo publica). El índice viene redondeado a 2 decimales, así que la variación recalculada difiere de la publicada hasta 0,05 puntos en dos casos (café de filtro y salame, oct-2021): efecto del redondeo. La nafta tiene variación 0 en 103 de 143 meses: su precio lo fija el gobierno y cambia pocas veces.

**IPC por producto, base 2022.** 668 rubros (general, 13 divisiones, 42 grupos, 94 clases, 151 subclases, 367 productos) × 49 meses (oct-2022 a oct-2026). El código de cada fila es el del nivel más bajo que trae (cinco columnas de códigos con espacios sobrantes, que se recortan). Sin faltantes, todos 100 en oct-2022, ponderaciones suman 1 en cada nivel.

**Empalme de alquiler, nafta y gasoil.** Ver sección 7. Se aplica a los tres productos y también al índice general como control: el general empalmado coincide con el IPC oficial con diferencia máxima 0,0006 (por el redondeo a 2 decimales de la base 2010).

**Índice Medio de Salarios y salario real.** 706 meses (ene-1968 a oct-2026) en los tres archivos, sin huecos ni repetidos. Una celda de variación viene como texto con coma ("-0,02", feb-2000): se convierte a número. Los meses recientes vienen con 2 decimales y los viejos con más: es así en el original. El salario real general es idéntico en los dos archivos que lo traen. **Control independiente:** se recalculó el salario real como IMS nominal ÷ IPC (ambos con julio 2008 = 100). Coincide con el oficial en 704 de 706 meses (diferencia ≤ 0,1 %, casi siempre ≤ 0,02 %). **Excepciones: junio 1974 (oficial 4,6 % más bajo) y junio 1990 (5,7 % más alto)**; en los dos casos el mes siguiente compensa y el nivel vuelve a coincidir. El IMS y el IPC de esos meses son coherentes con sus propias variaciones publicadas, así que la diferencia está en el archivo de salario real. Se marcan **[sin verificar]** y se guardan las dos series (oficial y recalculada).

**Salario mínimo.** 119 ajustes (dic-1969 a jul-2026), todos con fecha "1º de Mes/Año" y día 1; ninguna fecha repetida; el importe nominal nunca baja. La suba más grande es la de enero 2005 (+56,5 %). Toda la serie está en pesos uruguayos actuales (ver sección 7).

**Precios de combustibles (ANCAP).** Página HTML con dos tablas y siete encabezados ("eras") con productos distintos. **Problema encontrado:** en las eras 1974-1992 y 1993-2003 el encabezado "Gasoil" ocupa tres columnas (`colspan=3`); si se lee de forma simple, Queroseno y Supergás quedan corridos dos columnas. El script expande ese encabezado y luego se comprobó que ningún precio queda bajo una columna sin nombre. Números con coma decimal y a veces espacio como separador de miles ("1 200,00"); un caso con tres decimales ("35,000", gasoil especial, oct-2008) que es coherente con el mes siguiente (35,0). Sin fechas repetidas entre eras ni dentro de cada era. **Valor ilegible:** "1 80,00" para la nafta Común el 03/10/1990: los vecinos son 1.040 (set-1990) y 1.310 (dic-1990) y la Super ese día valía 1.280, así que falta un dígito; no se adivina cuál: queda vacío y marcado. Saltos grandes en todos los productos a la vez: ÷1000 en oct-1975 y mar-1993 (cambios de moneda), +50 % en dic-1982 y +43 % en set-1990 (ajustes generales, coherentes entre productos). Suba de 35 % del queroseno en abr-2026, dentro de una suba general de todos los combustibles entre abril y junio 2026. Los precios se pasan a pesos uruguayos (÷1000 por cada cambio de moneda), con la columna `conversion_verificada` en falso hasta tener la norma oficial.

**PPI (URSEA).** 5 productos × 71 meses, sin faltantes ni negativos. Las sumas internas cierran (CIF = FOB + flete + seguro, diferencia ≤ 0,1; total en pesos = total en dólares × tipo de cambio ÷ 1000, diferencia ≤ 0,012). En 353 de 355 filas la fecha de vigencia es el 1º del mes siguiente al cierre; las otras 2 (Gas Oil 10S y GLP, cierre 25/08/2026) dicen vigencia 01/08/2026, repitiendo la del mes anterior. Se dejan y se marcan. No se usa en la página (no es precio de surtidor).

**Alquileres vigentes.** Cuatro archivos (cantidad y precio promedio; serie cerrada y abierta). El año viene solo en la primera columna de cada año (se completa hacia la derecha) y la serie abierta viene con los meses en orden descendente (se reordena). Nombres de departamento sin tilde en algunos casos ("Rio Negro"): se estandarizan con el código INE del Censo. Sin faltantes ni ceros. **Controles:** la suma de los 19 departamentos es exactamente el total país en todos los meses; el precio promedio del total coincide con el promedio de los departamentos ponderado por cantidad de contratos (diferencia ≤ 0,005 %). Cruce con el IPC: entre nov-2019 y mar-2026 el precio promedio de la serie cerrada sube 38,9 % y el componente alquiler del IPC 37,6 %; por subperíodos difieren más (16,2 % vs 18,4 % hasta oct-2022; 19,5 % vs 16,2 % después), lo esperable porque uno promedia contratos vigentes y el otro sigue los mismos alquileres en el tiempo. El universo que cubre cada serie no está documentado en el archivo **[sin verificar]**.

**Censo 2023.** Población: 19 departamentos, suman 3.499.451; densidad = población ÷ área (exacta). El código de departamento se lee como texto ("01"). Hogares por tenencia: es un cuadro **solo del Total País** (no por departamento), con jerarquía (subcategorías dentro de Propietario y de Usufructuario, y "Ignorado" en dos niveles). Se reconstruye la jerarquía en columnas `nivel` y `tenencia_padre`. Las sumas difieren en 1-2 hogares por el redondeo de los datos ponderados (lo aclara la nota del INE). Urbana + Rural = Total exacto. Inquilinos: 348.768 de 1.373.546 hogares (25,4 %).

## 5. Cálculos y fórmulas
- Salario real (decisión del 1/12/2026): la página usa la **serie oficial del INE**. Jun-1974 y jun-1990 quedan marcados (no coinciden con IMS ÷ IPC; ver sección 4). La serie recalculada (IMS nominal ÷ IPC, ambos con julio 2008 = 100) se guarda solo como control y no se publica en lugar de la oficial.
- IPC Interior de agosto 2026: no se usa (posible error del archivo de origen); se vuelve a revisar con una nueva descarga.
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

Hechas el 1/12/2026 (limpieza), automatizadas en `scripts/chequeos.py` (55 controles; el script falla si alguno no se cumple):
- Valores publicados: IPC ene-2026 y jun-2026, IMS dic-2018, may-2020 y may-2021, salario mínimo 1/1/2015, población del Censo.
- Relectura independiente: los originales se vuelven a leer con otras herramientas (openpyxl, xlrd y expresiones regulares sobre el HTML, sin pasar por pandas) y se comparan valor por valor con las tablas limpias: IPC general (1.072 meses), IMS y salario real (706 meses cada uno), salario mínimo (119 ajustes), IPC de alquiler, nafta y gasoil en las dos bases (576 valores), los 1.274 precios de ANCAP (cantidad y suma), totales de alquileres (4 archivos) y población por departamento. Todo idéntico.
- Coherencia entre fuentes: Total País por región = IPC general; división Alimentos = rubro 01 del IPC por producto; empalme del general = IPC oficial (≤ 0,0006); salario real oficial = IMS ÷ IPC en 704 de 706 meses; nafta Super 95 de ANCAP vs precio medio del IPC: 0,10 % (dic-2010), 0,20 % (dic-2018), 0,16 % (oct-2022); alquileres: suma y promedio ponderado de departamentos = total; Censo: sumas de hogares y densidad.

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
- Errores puntuales en archivos oficiales (1/12/2026): IPC Interior ago-2026, salario real jun-1974 y jun-1990, precio de la nafta Común del 03/10/1990. Están marcados y no se corrigieron (ver sección 4).
- Los alquileres del INE no documentan qué contratos cubren, y la serie cerrada y la abierta no se pueden unir.
- El cuadro de tenencia del Censo es solo nacional: no permite mapa por departamento.

## 9. Registro de cambios
- 1/12/2026: estructura del documento y verificaciones iniciales de fuentes.
- 1/12/2026: verificación de fuentes completa (IPC por producto en dos bases y su empalme, precios de ANCAP, unidad del salario mínimo, disponibilidad de precios del súper).
- 1/12/2026: limpieza y auditoría de todas las bases (sección 4), scripts `limpiar_datos.py` y `chequeos.py`, diccionario de datos.
