#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Descargador de bases oficiales - Proyecto Datos UY ("¿Cuánto te alcanza?")

Uso:
  python descargar_datos.py            descarga todo en las carpetas del proyecto
  python descargar_datos.py --dry      solo lista lo que haria (no descarga)
  python descargar_datos.py --forzar   vuelve a bajar aunque el archivo ya exista

Garantias que chequea por cada archivo:
  1. El link (y la redireccion final) tiene que ser de un dominio oficial: *.gub.uy o ancap.com.uy
  2. El archivo tiene que ser del tipo que dice su extension (xlsx/xls/ods/pdf/csv/html/geojson)
     y no una pagina de error disfrazada
  3. Se guarda el hash SHA-256, la URL y la fecha en 00_LOG_descargas.csv

Solo usa la libreria estandar de Python. Se puede correr varias veces.
"""
import csv
import datetime
import hashlib
import os
import sys
import time
import urllib.request
from urllib.parse import quote, urlparse

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ProyectoDatosUI/1.0"
INE = "https://www5.ine.gub.uy/documents/"
ARCHIVOS = []  # (carpeta, nombre_local, url)


def add(carpeta, nombre, url):
    ARCHIVOS.append((carpeta, nombre, url))


# --------------------------------------------------------- 01 Precios (IPC, INE)
c = "01_Precios_IPC"
b22 = INE + "Estadísticaseconómicas/SERIES Y OTROS/IPC/Base Octubre 2022=100/"
add(c, "IPC_general_desde1937_base2022.xlsx", b22 + "IPC gral y variaciones_base 2022.xlsx")
add(c, "IPC_por_division_Pais_desde2010_base2022.xlsx", b22 + "IPC_Division_País_desde 2010_base 2022.xlsx")
add(c, "IPC_general_Pais_Montevideo_Interior_desde2010_base2022.xlsx",
    b22 + "IPC General_Total Pais_Montevideo_Interior_base 2022.xlsx")
add(c, "IPC_por_producto_Pais_desde2022-11_base2022.xlsx", b22 + "SERIE PAÍS_DivGrCLScPr_Desde Octubre 2022.xlsx")
add(c, "IPC_por_producto_Pais_2011-2022_base2010.xls",
    INE + "Estadísticaseconómicas/SERIES Y OTROS/IPC/Base Diciembre 2010=100/IPC 2 gral rubsubinc MB10.xls")
add(c + "/documentos", "IPC_metodologia_INE_2022.pdf",
    INE + "Estadísticaseconómicas/PDF/IPC/2022/Metodología IPC 2022.pdf")

# --------------------------------------------------------- 02 Salarios (INE)
c = "02_Salarios_IMS_y_Minimo"
ims = INE + "Estadísticaseconómicas/SERIES Y OTROS/IMS/"
add(c, "IMS_SALARIO_REAL_general_desde1968.xls", ims + "Base Julio 2008=100/IMS SR Gral M emp B08.xls")
add(c, "IMS_SALARIO_REAL_privado_y_publico_desde1996.xls", ims + "Base Julio 2008=100/IMS SR Gral P-P M emp B08.xls")
add(c, "IMS_indice_general_desde1968.xls", ims + "Base Julio 2008=100/IMS C1 Gral emp M B08.xls")
add(c, "SALARIO_MINIMO_NACIONAL_historico.xls", ims + "Salario Mínimo Nacional.xls")
add(c + "/documentos", "IMS_nota_metodologica_base2008.pdf", INE + "Estadísticaseconómicas/PDF/IMS/IMS - NOTA METODOLOGICA.pdf")

# --------------------------------------------------------- 03 Canasta (INE: CBA; MEF: SIPC)
c = "03_Canasta_Super_SIPC"
pob = INE + "DemografíayEESS/SERIES Y OTROS/ECH/Series históricas/Pobreza/"
add(c, "INE_CBA_LP_LI_percapita_metodologia2017_desde2016.xls", pob + "CBA_LP_LI M2017.xls")
add(c, "INE_CBA_LP_LI_percapita_metodologia2006_2001-2025.xls", pob + "CBA_LP_LI M.xls")
# Segundo camino: Cuadro 3 del informe de pobreza del INE (valores mensuales publicados de la CBA)
add(c + "/documentos", "INE_informe_pobreza_primer_semestre_2026.html",
    INE + "DemografíayEESS/HTML/ECH/Pobreza/2026/Informe Pobreza_Monetaria_ primer semestre 2026.html")
add(c + "/documentos", "INE_pobreza_metodologia_2017.pdf",
    INE + "DemografíayEESS/PDF/ECH/Pobreza/Metodología 2017 final v140525.pdf")
# SIPC (MEF, Defensa del Consumidor). Licencia de Datos Abiertos - Uruguay (catalogodatos.gub.uy).
# Los precios diarios por comercio (~1,5 GB por año) NO se bajan acá: ver METODOLOGIA.md.
sipc = "https://catalogodatos.gub.uy/dataset/c2edcd30-8a99-45da-b208-b76056de430e/resource/"
add(c, "SIPC_2026_productos.csv", sipc + "03e4e104-5a4a-4597-988f-7ba6df749ff8/download/productos.csv")
add(c, "SIPC_2026_establecimientos.csv", sipc + "26a1743a-2a63-4712-a220-a5a19879e748/download/establecimiento.csv")
add(c + "/documentos", "SIPC_nota_metodologica.odt",
    sipc + "e787e8af-d70c-4c24-94ef-68251abf5cb4/download/documentacion-bases-de-datos.odt")
# Reporte mensual del SIPC (MEF): precio promedio del mes por presentacion. Setiembre 2026 (publicado 6/10/2026).
mef = "https://www.gub.uy/ministerio-economia-finanzas/sites/ministerio-economia-finanzas/files/documentos/noticias/"
add(c, "SIPC_MEF_reporte_mensual_precios_2026-09.xlsx", mef + "precios_setiembre_2026.xlsx")

# --------------------------------------------------------- 04 Combustibles (URSEA)
c = "04_Combustibles"
cat = "https://catalogodatos.gub.uy/dataset/af74758a-2175-4b93-9847-4386a17aee00/resource/"
add(c, "PPI_componentes_URSEA_2020-11_a_2026-09.csv", cat + "7fb4c8d9-8db4-41bf-aac0-254368269d24/download/ppi_pe.csv")
# Nota: el catalogo rotula este archivo "2002-2020", pero su contenido real es 2020-11 en adelante (componentes del PPI, Res. URSEA 227/020).
# El XLSX de la misma ficha es identico (se verifico) y se descarto. El precio en surtidor sale de ANCAP (abajo).
add(c, "ANCAP_historico_precios_venta_al_publico_1974-2026.html",
    "https://www.ancap.com.uy/10564/1/historico-precios-combustibles.html")

# --------------------------------------------------------- 05 Alquileres (INE)
c = "05_Alquileres_INE"
iai = INE + "Estadísticaseconómicas/SERIES Y OTROS/IAI/Alquileres/"
add(c, "Alquileres_vigentes_precio_promedio_por_departamento_desde2025-09.xlsx", iai + "DepartamentoVPromedio.xlsx")
add(c, "Alquileres_vigentes_cantidad_por_departamento_desde2025-09.xlsx", iai + "DepartamentoVCantidad.xlsx")
add(c, "Alquileres_vigentes_precio_promedio_por_departamento_2019-2026_serie_cerrada.xlsx", iai + "Cerradas/DepartamentoVPromedio_1.xlsx")
add(c, "Alquileres_vigentes_cantidad_por_departamento_2019-2026_serie_cerrada.xlsx", iai + "Cerradas/DepartamentoVCantidad_1.xlsx")

# --------------------------------------------------------- 06 Censo 2023 (INE)
c = "06_Censo_2023"
cen = INE + "CENSO 2023/Tabulados/"
add(c, "Censo2023_viviendas_por_area_y_tenencia.xlsx", cen + "Hogares/Cuadro_1_H_2023.xlsx")
add(c, "Censo2023_poblacion_superficie_densidad_por_departamento.xlsx", cen + "Personas/Cuadro_12_CAR_2023.xlsx")


# --------------------------------------------------------- 11 Mapas (IDE Uruguay, catálogo de datos abiertos)
# Límites departamentales (IDE, escala 1:50.000, fecha de los datos 21/06/2019). Vienen como CONTORNOS
# (MultiLineString), no como polígonos: limpiar_datos.py los cierra y los convierte en polígonos.
c = "11_Mapas_IDE"
add(c, "Limites_departamentales_IDE.geojson",
    "https://catalogodatos.gub.uy/dataset/9bfa6e97-f40f-437e-aa13-a3406c50f762/resource/"
    "3c1b430a-c010-4db1-880d-bdc0f11e4ce9/download/departamentos.geojson")

# --------------------------------------------------------- motor
def host_oficial(url):
    h = (urlparse(url).hostname or "").lower()
    # *.gub.uy (Estado) + ancap.com.uy (empresa estatal que publica el precio en surtidor)
    return h == "gub.uy" or h.endswith(".gub.uy") or h in ("ancap.com.uy", "www.ancap.com.uy")


def tipo_ok(nombre, datos):
    ext = nombre.lower().rsplit(".", 1)[-1]
    if ext in ("xlsx", "ods"):
        return datos[:2] == b"PK"
    if ext == "xls":
        return datos[:4] == b"\xd0\xcf\x11\xe0"
    if ext == "pdf":
        return datos[:4] == b"%PDF"
    if ext == "geojson":
        return b'"FeatureCollection"' in datos[:2000]
    if ext == "html":
        return b"<table" in datos.lower()
    if ext == "csv":
        cab = datos[:300].lstrip().lower()
        return not cab.startswith((b"<!doctype", b"<html")) and (b"," in datos[:2000] or b";" in datos[:2000])
    return True


def bajar(url):
    if not host_oficial(url):
        raise ValueError("dominio no oficial, se rechaza")
    req = urllib.request.Request(quote(url, safe=":/%?=&"), headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as r:
        if not host_oficial(r.geturl()):
            raise ValueError("redirigio a un dominio no oficial: " + r.geturl())
        return r.read()


def main():
    dry = "--dry" in sys.argv
    forzar = "--forzar" in sys.argv
    print("Proyecto Datos UY - %d archivos en la lista" % len(ARCHIVOS))
    if dry:
        for carpeta, nombre, url in ARCHIVOS:
            print("  %s/%s\n      %s" % (carpeta, nombre, url))
        return
    log = []
    ok = fallos = salteados = 0
    # Fechas de descarga del log anterior: si un archivo ya existia, se conserva su fecha original.
    ruta_log = os.path.join(RAIZ, "00_LOG_descargas.csv")
    fechas_previas = {}
    if os.path.exists(ruta_log):
        with open(ruta_log, newline="", encoding="utf-8-sig") as fh:
            for fila in csv.DictReader(fh):
                fechas_previas[(fila["carpeta"], fila["archivo"])] = fila["fecha_descarga"]
    for carpeta, nombre, url in ARCHIVOS:
        destino_dir = os.path.join(RAIZ, *carpeta.split("/"))
        os.makedirs(destino_dir, exist_ok=True)
        destino = os.path.join(destino_dir, nombre)
        fecha = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        if os.path.exists(destino) and os.path.getsize(destino) > 0 and not forzar:
            salteados += 1
            with open(destino, "rb") as fh:
                huella = hashlib.sha256(fh.read()).hexdigest()
            log.append([carpeta, nombre, url, "YA EXISTIA", os.path.getsize(destino), huella,
                        fechas_previas.get((carpeta, nombre), fecha)])
            continue
        estado, tam, huella = "", 0, ""
        for intento in range(1, 4):
            try:
                datos = bajar(url)
                if len(datos) == 0:
                    raise ValueError("archivo vacio")
                if not tipo_ok(nombre, datos):
                    raise ValueError("el contenido no es del tipo esperado (posible pagina de error)")
                with open(destino, "wb") as fh:
                    fh.write(datos)
                estado, tam, huella = "OK", len(datos), hashlib.sha256(datos).hexdigest()
                break
            except Exception as e:  # noqa
                estado = "ERROR: %s" % e
                time.sleep(2)
        if estado == "OK":
            ok += 1
        else:
            fallos += 1
        print("[%s] %s/%s %s" % ("OK" if estado == "OK" else "XX", carpeta, nombre,
                                 "" if estado == "OK" else estado))
        log.append([carpeta, nombre, url, estado, tam, huella, fecha])
    with open(ruta_log, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["carpeta", "archivo", "url_fuente", "estado", "bytes", "sha256", "fecha_descarga"])
        w.writerows(log)
    print("\nListo: %d bajados, %d ya existian, %d con error." % (ok, salteados, fallos))
    print("Detalle y fuentes en 00_LOG_descargas.csv")


if __name__ == "__main__":
    main()
