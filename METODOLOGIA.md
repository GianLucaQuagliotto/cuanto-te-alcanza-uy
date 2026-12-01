# Metodología (documento vivo)

Este archivo se va escribiendo **a medida que se trabaja**. Es la base de la sección "Metodología y fuentes" de la página: tiene que poder leerlo una persona que no vio el proceso. Cada decisión de limpieza, cada fórmula y cada herramienta se anota acá en el momento en que se usa, con fecha. Lo que no esté verificado se marca **[sin verificar]**; lo que todavía no se hizo, **[pendiente]**.

## 1. Pregunta
¿Rendía más la plata antes? Se compara la evolución de los salarios con la de los precios de bienes y servicios de consumo cotidiano en Uruguay.

## 2. Fuentes (todas oficiales)
| Dato | Organismo | Archivo en el proyecto | Período | Estado |
|---|---|---|---|---|
| IPC general | INE | 01_Precios_IPC/IPC_general_desde1937_base2022.xlsx | 07/1937 → | Verificado (1/12/2026) |
| IPC por división | INE | 01_Precios_IPC/IPC_por_division_… | 12/2010 → | Verificado |
| IPC por producto | INE | 01_Precios_IPC/IPC_por_producto_… (2 archivos: base 2010 y base 2022) | 01/2011 → | [sin verificar] |
| Índice Medio de Salarios (IMS) y salario real | INE | 02_Salarios_IMS_y_Minimo/IMS_… | 01/1968 → | Verificado |
| Salario mínimo nacional | INE | 02_Salarios_IMS_y_Minimo/SALARIO_MINIMO_… | 1969 → | Verificado (unidad 1969-1980 [pendiente]) |
| Precio de venta al público de combustibles | ANCAP | 04_Combustibles/ANCAP_historico_… (HTML) | 1974 → | [sin verificar] |
| Componentes del PPI | URSEA | 04_Combustibles/PPI_componentes_… | 11/2020 → 09/2026 | Verificado (solo referencia) |
| Alquileres vigentes (precio y cantidad) | INE | 05_Alquileres_INE/ (serie cerrada y abierta) | 2019 → | Verificado parcialmente |
| Viviendas, población | INE, Censo 2023 | 06_Censo_2023/ | 2023 | Verificado |

Fecha de consulta y huella (SHA-256) de cada archivo: `00_LOG_descargas.csv`.

## 3. Herramientas
Descarga: script en Python (solo librería estándar) que acepta únicamente dominios oficiales y valida el tipo de archivo. Limpieza y cálculo: [pendiente: se completa con las versiones reales, p. ej. Python y pandas]. Visualización: [pendiente: D3 u otra, con versión]. Publicación: [pendiente].

## 4. Limpieza de datos
Se anota por base: qué problemas se encontraron (valores faltantes, duplicados, cambios de unidad, filas de notas), qué se hizo y por qué. Nada se corrige "a ojo": cada decisión queda acá y en el script.
[pendiente: se completa en la Fase 1]

## 5. Cálculos y fórmulas
Cada indicador con su fórmula, unidades y base. Ejemplos a documentar cuando se calculen: salario real = salario nominal ÷ IPC (reindexado a una base común); poder de compra en litros = salario ÷ precio por litro (misma moneda y mismo mes).
[pendiente]

## 6. Verificaciones
Cada cifra publicada se contrasta con un valor oficial publicado y/o se recalcula por un segundo camino independiente. Se listan acá con fecha y resultado.
Hechas el 1/12/2026: IPC ene-2026 = 115,36 y jun-2026 = 118,13 (coincide con DGI); IMS dic-2018 = 302,34, may-2020 = 343,61, may-2021 = 365,76 y variación 12 meses a sep-2025 = 5,52 % (coincide con boletines INE); salario mínimo 1/1/2015 = $10.000 (coincide con el decreto); Censo 2023: los 19 departamentos suman 3.499.451 habitantes.

## 7. Cambios de base y de metodología (y cómo se trataron)
- IPC: cambio de base a octubre 2022 = 100. La serie por división ya viene en esa base desde 12/2010, sin empalme. Las series por producto vienen en dos archivos (base 2010 y base 2022): [pendiente decidir y documentar el empalme].
- Alquileres: la serie cerrada (2019-2026) y la abierta (desde 09/2025) no son comparables en el solapamiento; no se unen.
- Combustibles: el PPI es un precio de referencia de importación, no el precio en surtidor; el precio al público sale de ANCAP. [pendiente: cambios de producto y de metodología de fijación a lo largo de la serie]

## 8. Limitaciones
[pendiente: se completa a medida que aparecen. Ejemplos ya conocidos: promedios que ocultan diferencias entre personas; el IPC mide una canasta promedio, no la de cada hogar.]

## 9. Registro de cambios
- 1/12/2026: estructura del documento y verificaciones iniciales de fuentes.
