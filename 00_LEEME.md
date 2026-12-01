# Proyecto Datos UY — "¿Cuánto te alcanza?"

Pregunta central: **¿rendía más la plata antes?** Sueldos vs. precios, nafta, alquileres y deuda en Uruguay,
con datos oficiales y la serie más larga posible.

## Cómo bajar los datos

1. Doble clic en `1_DESCARGAR_TODO.bat` (o `python scripts/descargar_datos.py`).
2. Baja 19 archivos a sus carpetas y crea `00_LOG_descargas.csv` (URL de origen, estado, hash y fecha de cada uno).
3. Si algo falla, volvé a correrlo: saltea lo que ya se bajó.

El script rechaza cualquier link que no sea de un dominio oficial (*.gub.uy o ancap.com.uy) y chequea que cada archivo sea
realmente del tipo que dice (Excel, PDF, CSV) y no una página de error.

## Qué hay en cada carpeta

| Carpeta | Archivos | Para qué |
|---|---|---|
| `01_Precios_IPC` | IPC general desde 1937; IPC por división desde dic 2010; IPC Montevideo vs Interior; IPC por producto (alquiler, nafta, gasoil…) 2011-2022 y desde 11/2022 | Qué se encareció |
| `02_Salarios_IMS_y_Minimo` | Salario real (general y público/privado); índice general de salarios; salario mínimo histórico | Qué pasó con el sueldo |
| `03_Canasta_Super_SIPC` | Solo `LEEME_manual.md` | El súper (pendiente) |
| `04_Combustibles` | Precio en surtidor (PVP) de ANCAP 1974-2026 (HTML con tablas); componentes del PPI de URSEA 2020-11 a 2026-09 | La nafta |
| `05_Alquileres_INE` | Alquileres vigentes por departamento (precio y cantidad, serie cerrada + abierta) | Vivienda |
| `06_Censo_2023` | Viviendas por área y tenencia; población y densidad por departamento | Vivienda |
| `07_ECH_Microdatos`, `08_Credito_Tasas_BCU`, `09_Fase2_Jubilaciones_BPS` | Solo `LEEME_manual.md` (descarga manual) | Ingresos, deuda, fase 2 |

## Estado de la verificación (1/12/2026)

Se abrió cada archivo y se comparó con valores publicados por los organismos:
- **IPC:** ene-2026 = 115,36 y jun-2026 = 118,13 (coincide con la DGI); dic-2018 en base 2010 = 186,62 (coincide tras reescalar). Sin meses faltantes, jul-1937 a oct-2026.
- **IMS:** dic-2018 = 302,34; may-2020 = 343,61; may-2021 = 365,76; var. 12 meses sep-2025 = 5,52% (todo coincide con los boletines del INE). Sin huecos, ene-1968 a oct-2026.
- **Salario real:** es consistente con IMS nominal / IPC (constante en todo el período).
- **Salario mínimo:** 1/1/2015 = $10.000 (coincide con el decreto). 119 ajustes desde dic-1969, siempre crecientes.
- **Censo 2023:** la suma de departamentos da 3.499.451 habitantes (coincide con el resultado oficial).

## Ojo con (va en la metodología del sitio)

- **Combustibles:** el precio que paga la gente es el PVP de ANCAP (`ANCAP_historico…html`, tablas por era con columnas distintas: hay que unirlas a mano o con `pandas.read_html`). El CSV de URSEA es el PPI (precio de referencia de importación, no el de surtidor) y trae solo 2020-11 a 2026-09: el catálogo lo rotula "2002-2020" pero ese histórico no está publicado en ningún archivo descargable (se verificó que el XLSX de la ficha es idéntico y se descartó). GLP y Gas Oil 10S repiten la fecha de vigencia 2026-08-01: ordenar por `fecha_cierre`.
- **Alquileres:** la serie cerrada (nov-2019 a mar-2026) y la abierta (sep-2025 a sep-2026) **no se pueden pegar tal cual** (difieren ≈89 mil vs ≈145 mil contratos y ≈3% en precio). Para la serie larga se usa el componente alquiler del IPC (archivos por producto); las dos del INE van como panel aparte.
- **Salario mínimo:** 1/1/2015 = $10.000 (coincide con el decreto). 119 ajustes desde dic-1969, siempre crecientes.
- **Censo 2023:** la suma de departamentos da 3.499.451 habitantes (coincide con el resultado oficial).

## Ojo con (va en la metodología del sitio)

- **Combustibles:** el precio que paga la gente es el PVP de ANCAP (`ANCAP_historico…html`, tablas por era con columnas distintas: hay que unirlas a mano o con `pandas.read_html`). El CSV de URSEA es el PPI (precio de referencia de importación, no el de surtidor) y trae solo 2020-11 a 2026-09: el catálogo lo rotula "2002-2020" pero ese histórico no está publicado en ningún archivo descargable (se verificó que el XLSX de la ficha es idéntico y se descartó). GLP y Gas Oil 10S repiten la fecha de vigencia 2026-08-01: ordenar por `fecha_cierre`.
- **Alquileres:** la serie cerrada (nov-2019 a mar-2026) y la abierta (sep-2025 a sep-2026) **no se pueden pegar tal cual**: en los meses que se solapan difieren en cantidad (≈89 mil vs ≈145 mil contratos) y en precio (≈3% más en la abierta). Se trabajan por separado o se encadenan por variación mensual, aclarándolo.
- **Salario mínimo:** los importes de 1969-1980 son fracciones de peso (0,01...): confirmar la unidad en la nota del INE antes de graficar contra el IPC.
- **IPC por división:** ya viene en base oct 2022 desde dic 2010. No hace falta empalmar bases. El código de división (1 a 13) tiene su leyenda al final del archivo.
- **Todos los Excel traen títulos y notas arriba y abajo:** hay que limpiarlos (saltar filas) antes de analizar.
