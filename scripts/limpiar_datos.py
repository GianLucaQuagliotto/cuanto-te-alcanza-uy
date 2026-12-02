#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Limpieza de las bases oficiales - Proyecto Datos UY ("¿Cuánto te alcanza?")

Uso:
  python scripts/limpiar_datos.py

Lee los archivos originales de las carpetas 01-06 (no los modifica) y escribe tablas
"tidy" en 10_datos_limpios/ (CSV, UTF-8, fechas ISO AAAA-MM-DD, punto decimal).

Reglas:
  - Nada se corrige "a ojo". Un valor dudoso se deja como está (o vacío si es imposible
    de interpretar) y se explica en la columna `nota`.
  - Cada decisión está documentada en METODOLOGIA.md (sección 4) y en
    10_datos_limpios/DICCIONARIO.md.
"""
import datetime
import json
import math
import os
import re
import sys
import unicodedata

import pandas as pd
from bs4 import BeautifulSoup

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "10_datos_limpios")

MESES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
         "julio": 7, "agosto": 8, "setiembre": 9, "septiembre": 9, "octubre": 10,
         "noviembre": 11, "diciembre": 12}

# Código INE de departamento (Censo 2023) y nombre con tildes
DEPARTAMENTOS = {
    "01": "Montevideo", "02": "Artigas", "03": "Canelones", "04": "Cerro Largo",
    "05": "Colonia", "06": "Durazno", "07": "Flores", "08": "Florida",
    "09": "Lavalleja", "10": "Maldonado", "11": "Paysandú", "12": "Río Negro",
    "13": "Rivera", "14": "Rocha", "15": "Salto", "16": "San José",
    "17": "Soriano", "18": "Tacuarembó", "19": "Treinta y Tres",
}


def ruta(*partes):
    return os.path.join(RAIZ, *partes)


def sin_tildes(texto):
    t = unicodedata.normalize("NFKD", str(texto))
    return "".join(c for c in t if not unicodedata.combining(c)).upper().strip()


CODIGO_DEPTO = {sin_tildes(n): c for c, n in DEPARTAMENTOS.items()}


def num(v):
    """Convierte a número; acepta texto con coma decimal ('-0,02')."""
    if isinstance(v, str):
        v = v.strip().replace(" ", "").replace(",", ".")
    return pd.to_numeric(v)


def es_fecha(v):
    return isinstance(v, (pd.Timestamp, datetime.datetime))


def meses_continuos(fechas):
    f = pd.to_datetime(pd.Series(fechas)).drop_duplicates().sort_values()
    esperado = pd.date_range(f.min(), f.max(), freq="MS")
    return len(esperado.difference(f)) == 0


def guardar(df, nombre):
    for c in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[c]):
            df[c] = df[c].dt.strftime("%Y-%m-%d")
    df.to_csv(os.path.join(SALIDA, nombre), index=False, encoding="utf-8", lineterminator="\n")
    print(f"  {nombre}: {len(df)} filas")


# ---------------------------------------------------------------- IPC
def ipc_general():
    f = ruta("01_Precios_IPC", "IPC_general_desde1937_base2022.xlsx")
    d = pd.read_excel(f, header=None)
    d = d[d[0].map(es_fecha)].iloc[:, :3]  # solo filas con fecha
    d.columns = ["fecha", "indice", "var_mensual_pct"]
    d["fecha"] = pd.to_datetime(d["fecha"])
    d["indice"] = d["indice"].map(num)
    d["var_mensual_pct"] = d["var_mensual_pct"].map(num)
    assert meses_continuos(d.fecha) and not d.fecha.duplicated().any()
    return d.reset_index(drop=True)


def ipc_region():
    f = ruta("01_Precios_IPC", "IPC_general_Pais_Montevideo_Interior_desde2010_base2022.xlsx")
    d = pd.read_excel(f, sheet_name=0)
    d = d[pd.to_numeric(d.iloc[:, 0], errors="coerce").notna()]
    d.columns = ["anio", "mes", "Total país", "Montevideo", "Interior"]
    d["fecha"] = pd.to_datetime(dict(year=d.anio.astype(int), month=d.mes.astype(int), day=1))
    t = d.melt(id_vars="fecha", value_vars=["Total país", "Montevideo", "Interior"],
               var_name="region", value_name="indice")
    t["indice"] = t["indice"].astype(float)
    t["nota"] = ""
    # Interior ago-2026 repite exactamente el valor de jul-2026 (único caso en la serie) y no es
    # coherente con el total país: el peso implícito de Montevideo pasa de 0,5055 a 0,5292 solo ese mes.
    m = (t.region == "Interior") & (t.fecha == "2026-08-01")
    t.loc[m, "nota"] = ("[sin verificar] igual a jul-2026 hasta el último decimal; incoherente con "
                        "Total país y Montevideo. Posible error del archivo de origen.")
    return t.sort_values(["region", "fecha"]).reset_index(drop=True)


def ipc_division():
    f = ruta("01_Precios_IPC", "IPC_por_division_Pais_desde2010_base2022.xlsx")
    d = pd.read_excel(f, header=None)
    # Leyenda al pie: "Divisiones:" y debajo número + nombre
    i0 = d.index[d[0].astype(str).str.strip() == "Divisiones:"][0]
    ley = d.iloc[i0 + 1:i0 + 14, :2]
    nombres = {int(k): str(v).strip() for k, v in zip(ley[0], ley[1])}
    b = d.iloc[1:i0].dropna(how="all").iloc[:, :4]
    b.columns = ["anio", "mes", "division", "indice"]
    b["fecha"] = pd.to_datetime(dict(year=b.anio.astype(int), month=b.mes.astype(int), day=1))
    b["division"] = b.division.astype(int)
    b["division_nombre"] = b.division.map(nombres)
    b["division"] = b.division.map(lambda x: f"{x:02d}")
    b["indice"] = b.indice.astype(float)
    assert not b.duplicated(["fecha", "division"]).any() and (b.groupby("fecha").size() == 13).all()
    return b[["fecha", "division", "division_nombre", "indice"]].sort_values(["division", "fecha"]).reset_index(drop=True)


NIVEL_2010 = {2: "division", 3: "grupo", 4: "clase", 5: "subclase", 8: "producto"}


def ipc_producto_base2010():
    f = ruta("01_Precios_IPC", "IPC_por_producto_Pais_2011-2022_base2010.xls")
    partes = []
    for hoja in range(3):
        d = pd.read_excel(f, sheet_name=hoja, header=None)
        cuerpo = d.iloc[12:]
        cuerpo = cuerpo[cuerpo[1].notna()]
        codigo = cuerpo[0].map(lambda v: "general" if pd.isna(v) else str(v).strip())
        for j, etiqueta in d.iloc[7].items():
            if not isinstance(etiqueta, str):
                continue
            m = re.match(r"\s*([A-Za-z]+)\s+(\d{4})", etiqueta)  # "Marzo 2018 (1)" -> marzo 2018
            fecha = pd.Timestamp(int(m.group(2)), MESES[m.group(1).lower()], 1)
            partes.append(pd.DataFrame({
                "fecha": fecha, "codigo": codigo.values, "nombre": cuerpo[1].astype(str).str.strip().values,
                "ponderacion": cuerpo[2].map(num).values, "precio_medio": cuerpo[j].map(num).values,
                "indice": cuerpo[j + 1].map(num).values, "var_mensual_pct": cuerpo[j + 2].map(num).values,
            }))
    t = pd.concat(partes, ignore_index=True)
    t["nivel"] = t.codigo.map(lambda c: "general" if c == "general" else NIVEL_2010[len(c)])
    # Algunos nombres cambian solo de tilde entre hojas (Sandwiches/Sándwiches): se usa el más reciente
    ult = t.sort_values("fecha").groupby("codigo").nombre.last()
    t["nombre"] = t.codigo.map(ult)
    t["nota"] = ""
    # Dos productos traen precio medio 0 en todos los meses: el INE no publica su precio -> vacío
    cero = t.precio_medio == 0
    t.loc[cero, "nota"] = "precio medio publicado como 0 en todos los meses (no se publica): se deja vacío"
    t.loc[cero, "precio_medio"] = float("nan")
    assert not t.duplicated(["codigo", "fecha"]).any() and t.fecha.nunique() == 143
    cols = ["fecha", "codigo", "nivel", "nombre", "ponderacion", "precio_medio", "indice", "var_mensual_pct", "nota"]
    return t[cols].sort_values(["codigo", "fecha"]).reset_index(drop=True)


NIVEL_2022 = ["division", "grupo", "clase", "subclase", "producto"]


def ipc_producto_base2022():
    f = ruta("01_Precios_IPC", "IPC_por_producto_Pais_desde2022-11_base2022.xlsx")
    d = pd.read_excel(f, header=None)
    fila_enc = d.index[d[5].astype(str).str.strip() == "Descripción"][0]
    fechas = pd.to_datetime(d.iloc[fila_enc, 7:])
    b = d.iloc[fila_enc + 1:].dropna(how="all")
    codigos = b.iloc[:, :5].apply(lambda r: [str(v).strip() for v in r if isinstance(v, str) and v.strip()], axis=1)
    base = pd.DataFrame({
        "codigo": codigos.map(lambda l: l[-1] if l else "general"),
        "nivel": codigos.map(lambda l: NIVEL_2022[len(l) - 1] if l else "general"),
        "nombre": b[5].astype(str).str.strip(),
        "ponderacion": pd.to_numeric(b[6], errors="coerce"),  # la fila GENERAL trae "_____"
    })
    base.loc[base.nivel == "general", "ponderacion"] = 1.0
    vals = b.iloc[:, 7:7 + len(fechas)].astype(float)
    vals.columns = fechas
    t = pd.concat([base, vals], axis=1).melt(id_vars=list(base.columns), var_name="fecha", value_name="indice")
    t["fecha"] = pd.to_datetime(t.fecha)
    assert not t.duplicated(["codigo", "fecha"]).any() and meses_continuos(t.fecha)
    return t[["fecha", "codigo", "nivel", "nombre", "ponderacion", "indice"]].sort_values(["codigo", "fecha"]).reset_index(drop=True)


# Productos que se empalman (código base 2010 -> código base 2022)
EMPALME = {
    "general": ("general", "general"),
    "alquiler": ("04110010", "04110000"),
    "nafta": ("07221010", "07222001"),
    "gasoil": ("07221020", "07221001"),
}


def ipc_producto_empalme(p10, p22):
    """Encadena en oct-2022, como hace el INE con el IPC general:
    hasta oct-2022: índice base 2010 × 100 / índice base 2010 de oct-2022; desde nov-2022: base 2022."""
    filas = []
    for prod, (c10, c22) in EMPALME.items():
        a = p10[p10.codigo == c10].set_index("fecha")
        b = p22[p22.codigo == c22].set_index("fecha")
        factor = 100 / a.loc["2022-10-01", "indice"]
        x = pd.DataFrame({"fecha": a.index, "indice": a.indice.values * factor, "tramo": "base 2010 reescalada",
                          "codigo_origen": c10, "nombre_origen": a.nombre.values})
        y = b[b.index > "2022-10-01"]
        y = pd.DataFrame({"fecha": y.index, "indice": y.indice.values, "tramo": "base 2022",
                          "codigo_origen": c22, "nombre_origen": y.nombre.values})
        z = pd.concat([x, y], ignore_index=True)
        z.insert(1, "producto", prod)
        filas.append(z)
    t = pd.concat(filas, ignore_index=True)
    t["nota"] = "cambio de canasta y ponderaciones en oct-2022 (ver METODOLOGIA 7)"
    return t


# ---------------------------------------------------------------- Salarios
def _serie_ine_mensual(f, ncols):
    d = pd.read_excel(f, header=None)
    d = d[d[0].map(es_fecha)].iloc[:, :ncols].copy()
    d[0] = pd.to_datetime(d[0])
    for c in d.columns[1:]:
        d[c] = d[c].map(num)
    return d


def ims_nominal_real(ipc):
    nom = _serie_ine_mensual(ruta("02_Salarios_IMS_y_Minimo", "IMS_indice_general_desde1968.xls"), 3)
    nom.columns = ["fecha", "ims_nominal", "ims_nominal_var_pct"]
    real = _serie_ine_mensual(ruta("02_Salarios_IMS_y_Minimo", "IMS_SALARIO_REAL_general_desde1968.xls"), 2)
    real.columns = ["fecha", "salario_real"]
    sec = _serie_ine_mensual(ruta("02_Salarios_IMS_y_Minimo", "IMS_SALARIO_REAL_privado_y_publico_desde1996.xls"), 4)
    sec.columns = ["fecha", "salario_real_general_b", "salario_real_privado", "salario_real_publico"]
    t = nom.merge(real, on="fecha", how="outer").merge(sec, on="fecha", how="left")
    assert meses_continuos(t.fecha) and not t.fecha.duplicated().any()
    # Los dos archivos de salario real deben coincidir en el nivel general
    dif = (t.salario_real - t.salario_real_general_b).abs().max()
    assert dif < 1e-9, dif
    t = t.drop(columns="salario_real_general_b")
    # Recalculo propio: IMS nominal / IPC, ambos con julio 2008 = 100
    i = ipc.set_index("fecha").indice
    t["salario_real_recalculado"] = t.ims_nominal / (t.fecha.map(i) / i["2008-07-01"])
    t["dif_recalculo_pct"] = (t.salario_real_recalculado / t.salario_real - 1) * 100
    t["nota"] = ""
    malos = t.dif_recalculo_pct.abs() > 0.5
    t.loc[malos, "nota"] = ("[sin verificar] el salario real oficial de este mes no coincide con IMS/IPC "
                            "(el mes siguiente compensa); IMS e IPC son coherentes entre sí")
    return t


def salario_minimo():
    f = ruta("02_Salarios_IMS_y_Minimo", "SALARIO_MINIMO_NACIONAL_historico.xls")
    d = pd.read_excel(f, header=None).iloc[:, :2]
    d.columns = ["texto", "importe"]
    p = d.texto.astype(str).str.extract(r"^\s*(\d+)\S*\s+de\s+([A-Za-z]+)\s*/\s*(\d{4})\s*$")
    d = d[p[0].notna()].copy()
    p = p[p[0].notna()]
    d["fecha_vigencia"] = pd.to_datetime(dict(year=p[2].astype(int), month=p[1].str.lower().map(MESES),
                                              day=p[0].astype(int)))
    d["importe_pesos_uy"] = d.importe.map(num)
    assert d.fecha_vigencia.is_monotonic_increasing and not d.fecha_vigencia.duplicated().any()
    return d[["fecha_vigencia", "importe_pesos_uy", "texto"]].rename(columns={"texto": "texto_original"}).reset_index(drop=True)


# ---------------------------------------------------------------- Combustibles
def _grupo_combustible(nombre):
    n = sin_tildes(nombre)
    if "GASOIL" in n:
        return "gasoil"
    if "QUEROSENO" in n:
        return "queroseno"
    if "SUPERGAS" in n:
        return "supergas"
    return "nafta"


FECHA_NUEVO_PESO = "1975-07-01"
FECHA_PESO_URUGUAYO = "1993-03-01"


def pvp_combustibles():
    f = ruta("04_Combustibles", "ANCAP_historico_precios_venta_al_publico_1974-2026.html")
    with open(f, "rb") as fh:
        s = BeautifulSoup(fh.read(), "lxml")
    recs, era, enc = [], -1, []
    for tabla in s.find_all("table"):
        for tr in tabla.find_all("tr"):
            celdas = tr.find_all(["td", "th"])
            txt = [c.get_text(" ", strip=True).replace("\xa0", " ") for c in celdas]
            if txt and txt[0] == "Fecha":  # nuevo encabezado = nueva era de productos
                era += 1
                enc = []
                for t_, c in zip(txt, celdas):  # "Gasoil" ocupa 3 columnas (colspan) en 1974-2003
                    enc += [t_] * int(c.get("colspan", 1))
                continue
            if not txt or not re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", txt[0]):
                continue
            for k, v in enumerate(txt[1:], 1):
                if v:
                    recs.append({"fecha_vigencia": pd.to_datetime(txt[0], format="%d/%m/%Y"), "era": era,
                                 "producto_original": enc[k], "texto_original": v})
    t = pd.DataFrame(recs)
    assert not t.duplicated(["fecha_vigencia", "producto_original"]).any()
    t["grupo"] = t.producto_original.map(_grupo_combustible)
    t["precio_moneda_original"] = t.texto_original.map(num)
    # Moneda según las normas (texto leído en IMPO, ver METODOLOGIA):
    #   nuevo peso = $ 1.000 desde el 1/7/1975 (Decreto-Ley 14.316, art. 1);
    #   peso uruguayo = N$ 1.000 desde el 1/3/1993 (Ley 16.226, art. 498; Decreto 636/992, art. 1).
    t["moneda_original"] = "pesos uruguayos"
    t.loc[t.fecha_vigencia < FECHA_PESO_URUGUAYO, "moneda_original"] = "nuevos pesos"
    t.loc[t.fecha_vigencia < FECHA_NUEVO_PESO, "moneda_original"] = "pesos (anteriores a 1975)"
    factor = t.moneda_original.map({"pesos uruguayos": 1, "nuevos pesos": 1e-3, "pesos (anteriores a 1975)": 1e-6})
    t["precio_pesos_uy"] = t.precio_moneda_original * factor
    t["conversion_verificada"] = True
    t["nota"] = ""
    t.loc[t.moneda_original != "pesos uruguayos", "nota"] = (
        "convertido a pesos uruguayos: ÷1000 por cada cambio de moneda (DL 14.316 y Ley 16.226)")
    # Valor ilegible: "1 80,00" (Común, 03/10/1990). Vecinos: 1040 (set) y 1310 (dic); Super ese día 1280.
    m = (t.texto_original == "1 80,00")
    t.loc[m, ["precio_moneda_original", "precio_pesos_uy"]] = float("nan")
    t.loc[m, "nota"] = ("[sin verificar] el original dice '1 80,00' (falta un dígito: los vecinos son 1040 y "
                        "1310); se deja vacío")
    cols = ["fecha_vigencia", "era", "grupo", "producto_original", "texto_original", "moneda_original",
            "precio_moneda_original", "precio_pesos_uy", "conversion_verificada", "nota"]
    return t[cols].sort_values(["producto_original", "fecha_vigencia"]).reset_index(drop=True)


def ppi_ursea():
    t = pd.read_csv(ruta("04_Combustibles", "PPI_componentes_URSEA_2020-11_a_2026-09.csv"),
                    parse_dates=["fecha_cierre", "fecha_vigencia"])
    t["nota"] = ""
    regla = t.fecha_cierre + pd.offsets.MonthBegin(1)
    m = regla != t.fecha_vigencia
    t.loc[m, "nota"] = ("[sin verificar] fecha_vigencia no es el 1° del mes siguiente al cierre (como en el resto); "
                        "ordenar por fecha_cierre")
    return t.sort_values(["producto", "fecha_cierre"]).reset_index(drop=True)


# ---------------------------------------------------------------- Alquileres
def _alquiler(nombre_archivo):
    d = pd.read_excel(ruta("05_Alquileres_INE", nombre_archivo), header=None)
    anios = d.iloc[0, 1:].ffill()
    meses = d.iloc[1, 1:]
    fechas = [pd.Timestamp(int(a), MESES[str(m).strip().lower()], 1) for a, m in zip(anios, meses)]
    b = d.iloc[2:].set_index(0)
    b.columns = fechas
    t = b.reset_index().melt(id_vars=0, var_name="fecha", value_name="valor").rename(columns={0: "departamento"})
    t["valor"] = t.valor.astype(float)
    return t


def alquileres():
    partes = []
    for serie, suf in [("cerrada", "2019-2026_serie_cerrada"), ("abierta", "desde2025-09")]:
        q = _alquiler(f"Alquileres_vigentes_cantidad_por_departamento_{suf}.xlsx").rename(columns={"valor": "contratos_vigentes"})
        p = _alquiler(f"Alquileres_vigentes_precio_promedio_por_departamento_{suf}.xlsx").rename(columns={"valor": "precio_promedio"})
        x = q.merge(p, on=["departamento", "fecha"], how="outer", validate="1:1")
        x.insert(0, "serie", serie)
        partes.append(x)
    t = pd.concat(partes, ignore_index=True)
    t["codigo_depto"] = t.departamento.map(lambda n: CODIGO_DEPTO.get(sin_tildes(n), "00" if "TOTAL" in sin_tildes(n) else None))
    assert t.codigo_depto.notna().all(), t[t.codigo_depto.isna()].departamento.unique()
    t["departamento"] = t.codigo_depto.map(DEPARTAMENTOS).fillna("Total país")
    assert not t.duplicated(["serie", "codigo_depto", "fecha"]).any()
    for s in ("cerrada", "abierta"):
        assert meses_continuos(t[t.serie == s].fecha)
    return t[["serie", "fecha", "codigo_depto", "departamento", "contratos_vigentes", "precio_promedio"]] \
        .sort_values(["serie", "codigo_depto", "fecha"]).reset_index(drop=True)


# ---------------------------------------------------------------- Censo 2023
def censo_poblacion():
    d = pd.read_excel(ruta("06_Censo_2023", "Censo2023_poblacion_superficie_densidad_por_departamento.xlsx"),
                      header=None, dtype={0: str})
    d = d[d[0].astype(str).str.fullmatch(r"\d{1,2}")].iloc[:, :5]
    d.columns = ["codigo_depto", "nombre_original", "poblacion", "area_km2", "densidad_hab_km2"]
    d["codigo_depto"] = d.codigo_depto.str.zfill(2)
    d["departamento"] = d.codigo_depto.map(DEPARTAMENTOS)
    assert (d.nombre_original.map(sin_tildes) == d.departamento.map(sin_tildes)).all()
    for c in ["poblacion", "area_km2", "densidad_hab_km2"]:
        d[c] = d[c].astype(float)
    return d[["codigo_depto", "departamento", "poblacion", "area_km2", "densidad_hab_km2"]].reset_index(drop=True)


TENENCIA_PRINCIPAL = {"Propietario", "Integrante de una cooperativa de vivienda", "Inquilino o arrendatario",
                      "Usufructuario u ocupante", "No relevado"}


def censo_hogares_tenencia():
    d = pd.read_excel(ruta("06_Censo_2023", "Censo2023_viviendas_por_area_y_tenencia.xlsx"), header=None)
    categorias = [str(c).strip() for c in d.iloc[4, 1:]]
    categorias[0] = "Total"
    i_fin = d.index[d[0].astype(str).str.startswith("Fuente")][0]
    b = d.iloc[7:i_fin]
    b = b[b[0].notna()].reset_index(drop=True)
    nombres = b[0].astype(str).str.strip().tolist()
    filas, area, padre = [], None, None
    for i, n in enumerate(nombres):
        sig = nombres[i + 1] if i + 1 < len(nombres) else None
        if n in ("Total", "Urbana", "Rural"):
            area, nivel, padre, cat = ("Total" if n == "Total" else n), "total_area", None, "Total"
        elif n in TENENCIA_PRINCIPAL:
            nivel, padre, cat = "tenencia", None, n
            padre_actual = n
        elif n == "Ignorado" and sig in (None, "Urbana", "Rural"):
            nivel, padre, cat = "tenencia", None, n  # el "Ignorado" que cierra cada área es de primer nivel
        else:
            nivel, padre, cat = "subtenencia", padre_actual, n
        for j, catviv in enumerate(categorias):
            filas.append({"area": area, "nivel": nivel, "tenencia": cat, "tenencia_padre": padre,
                          "categoria_vivienda": catviv, "hogares": float(b.iloc[i, j + 1])})
    return pd.DataFrame(filas)


# Límites departamentales (IDE). El archivo trae un CONTORNO por departamento (MultiLineString de una
# sola línea). 16 contornos ya cierran; Montevideo, Durazno y Rocha tienen un hueco de 1, 7 y 20 metros
# entre el primer y el último punto: se cierran repitiendo el primer punto. HUECO_MAX_M frena si
# aparece un hueco mayor (sería un error del archivo, no algo para arreglar a ojo).
HUECO_MAX_M = 50


def _metros(a, b):
    return math.hypot((a[0] - b[0]) * 111320 * math.cos(math.radians(a[1])), (a[1] - b[1]) * 110574)


def departamentos_geo():
    with open(ruta("11_Mapas_IDE", "Limites_departamentales_IDE.geojson"), encoding="utf-8") as f:
        g = json.load(f)
    feats = []
    for ft in g["features"]:
        geom = ft["geometry"]
        assert geom["type"] == "MultiLineString" and len(geom["coordinates"]) == 1, ft["properties"]
        anillo = [list(map(float, p[:2])) for p in geom["coordinates"][0]]
        hueco = _metros(anillo[0], anillo[-1])
        assert hueco <= HUECO_MAX_M, (ft["properties"]["admlnm"], hueco)
        if hueco > 0:
            anillo.append(anillo[0])
        cod = CODIGO_DEPTO[sin_tildes(ft["properties"]["admlnm"])]
        feats.append({"type": "Feature",
                      "properties": {"codigo_depto": cod, "departamento": DEPARTAMENTOS[cod],
                                     "nombre_original": ft["properties"]["admlnm"],
                                     "hueco_cerrado_m": round(hueco, 3),
                                     "fecha_datos": ft["properties"]["datsor"]},
                      "geometry": {"type": "Polygon", "coordinates": [anillo]}})
    feats.sort(key=lambda f: f["properties"]["codigo_depto"])
    assert [f["properties"]["codigo_depto"] for f in feats] == sorted(DEPARTAMENTOS), "faltan o se repiten departamentos"
    return {"type": "FeatureCollection", "crs": g["crs"], "features": feats}


# ---------------------------------------------------------------- Canasta básica (INE, líneas de pobreza)
# Dos planillas del INE con metodologías distintas: NO se empalman (columna `metodologia`).
#  - 2017 (ene-2016 en adelante): Montevideo e Interior; CBNA y CBT separadas para inquilinos y no inquilinos.
#  - 2006 (ene-2001 a abr-2025): Montevideo, Interior urbano e Interior rural; una sola CBNA y CBT.
# Valores per cápita, pesos corrientes. Cada fila es el mes de los PRECIOS (verificado contra el IPC por
# clase; ver METODOLOGIA.md: el informe de pobreza rotula por mes de encuesta, un mes después).
CBA_PLANILLAS = {
    "2017": ("INE_CBA_LP_LI_percapita_metodologia2017_desde2016.xls",
             {1: ("Montevideo", "cba"), 2: ("Montevideo", "cbna_inquilinos"), 3: ("Montevideo", "cbna_no_inquilinos"),
              4: ("Montevideo", "cbt_inquilinos"), 5: ("Montevideo", "cbt_no_inquilinos"),
              7: ("Interior", "cba"), 8: ("Interior", "cbna_inquilinos"), 9: ("Interior", "cbna_no_inquilinos"),
              10: ("Interior", "cbt_inquilinos"), 11: ("Interior", "cbt_no_inquilinos")},
             {(3, 1): "Montevideo", (3, 7): "Interior", (4, 1): "CBA (1)", (4, 2): "CBNA (2)", (5, 2): "inquilinos",
              (5, 3): "no inquilinos", (4, 4): "CBT (4)", (4, 7): "CBA (1)"}),
    "2006": ("INE_CBA_LP_LI_percapita_metodologia2006_2001-2025.xls",
             {1: ("Montevideo", "cba"), 2: ("Montevideo", "cbna"), 3: ("Montevideo", "cbt"),
              5: ("Interior urbano", "cba"), 6: ("Interior urbano", "cbna"), 7: ("Interior urbano", "cbt"),
              9: ("Interior rural", "cba"), 10: ("Interior rural", "cbna"), 11: ("Interior rural", "cbt")},
             {(4, 1): "Montevideo", (4, 5): "Interior Urbano", (4, 9): "Interior Rural", (5, 1): "CBA (LI)",
              (5, 2): "CBNA", (5, 3): "CBT (LP)", (5, 5): "CBA (LI)", (5, 9): "CBA (LI)"}),
}


def canasta_basica():
    filas = []
    for met, (archivo, cols, encabezado) in CBA_PLANILLAS.items():
        d = pd.read_excel(ruta("03_Canasta_Super_SIPC", archivo), header=None)
        for (i, j), txt in encabezado.items():      # el encabezado tiene que ser el esperado
            assert str(d.iat[i, j]).strip() == txt, f"{archivo}: encabezado ({i},{j}) = {d.iat[i, j]!r}, se esperaba {txt!r}"
        b = d[d[0].map(es_fecha)].copy()
        b[0] = pd.to_datetime(b[0])
        assert meses_continuos(b[0]) and not b[0].duplicated().any()
        for j, (region, canasta) in cols.items():
            v = b[j].map(lambda x: None if str(x).strip() == ".." else num(x))
            for f, x in zip(b[0], v):
                filas.append({"fecha": f, "metodologia": met, "region": region, "canasta": canasta, "valor": x,
                              "nota": "" if x is not None and not pd.isna(x) else "sin dato en la planilla del INE (..)"})
    t = pd.DataFrame(filas).sort_values(["metodologia", "region", "canasta", "fecha"]).reset_index(drop=True)
    assert not t.duplicated(["fecha", "metodologia", "region", "canasta"]).any()
    return t


def main():
    os.makedirs(SALIDA, exist_ok=True)
    print("Limpiando bases -> 10_datos_limpios/")
    ipc = ipc_general()
    guardar(ipc.copy(), "ipc_general.csv")
    guardar(ipc_region(), "ipc_region.csv")
    guardar(ipc_division(), "ipc_division.csv")
    p10 = ipc_producto_base2010()
    p22 = ipc_producto_base2022()
    guardar(ipc_producto_empalme(p10, p22), "ipc_producto_empalme.csv")
    guardar(p10, "ipc_producto_base2010.csv")
    guardar(p22, "ipc_producto_base2022.csv")
    guardar(ims_nominal_real(ipc), "ims_nominal_real.csv")
    guardar(salario_minimo(), "salario_minimo.csv")
    guardar(pvp_combustibles(), "pvp_combustibles.csv")
    guardar(ppi_ursea(), "ppi_ursea.csv")
    guardar(alquileres(), "alquileres.csv")
    guardar(censo_poblacion(), "censo_poblacion.csv")
    guardar(censo_hogares_tenencia(), "censo_hogares_tenencia.csv")
    guardar(canasta_basica(), "canasta_basica_ine.csv")
    geo = departamentos_geo()
    with open(os.path.join(SALIDA, "departamentos.geojson"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(geo, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    print(f"  departamentos.geojson: {len(geo['features'])} polígonos")
    print("Listo.")


if __name__ == "__main__":
    main()
