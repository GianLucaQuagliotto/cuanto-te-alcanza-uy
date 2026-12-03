#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Chequeos de las tablas limpias - Proyecto Datos UY

Uso:
  python scripts/chequeos.py        (antes: python scripts/limpiar_datos.py)

Tres tipos de control. Si alguno falla, el script termina con error (código 1).
  A) Valores publicados por organismos oficiales (comprobados a mano contra la publicación).
  B) Relectura independiente de los archivos originales con otras herramientas
     (openpyxl, xlrd y expresiones regulares; sin pandas.read_excel) y comparación
     valor por valor con las tablas limpias.
  C) Coherencia entre fuentes y estructura (claves únicas, meses continuos, sumas).
"""
import datetime as dt
import os
import re
import sys

import openpyxl
import pandas as pd
import xlrd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIMPIOS = os.path.join(RAIZ, "10_datos_limpios")
FALLAS = []


def ruta(*p):
    return os.path.join(RAIZ, *p)


def leer(nombre, fechas=()):
    return pd.read_csv(os.path.join(LIMPIOS, nombre), dtype={"codigo": str, "codigo_depto": str, "division": str},
                       parse_dates=list(fechas), low_memory=False)


def ok(cond, texto):
    print(("  OK    " if cond else "  FALLA ") + texto)
    if not cond:
        FALLAS.append(texto)


def iguales(a, b, tol):
    """a y b: dict clave->valor. Devuelve (todas las claves coinciden, máxima diferencia)."""
    if set(a) != set(b):
        return False, float("inf")
    return True, max(abs(a[k] - b[k]) for k in a)


def meses_continuos(s):
    f = pd.Series(pd.to_datetime(s)).drop_duplicates()
    return len(pd.date_range(f.min(), f.max(), freq="MS").difference(f)) == 0


def num(v):
    return float(str(v).replace(" ", "").replace(",", ".")) if isinstance(v, str) else float(v)


# ================================================================ cargar tablas limpias
ipc = leer("ipc_general.csv", ["fecha"])
reg = leer("ipc_region.csv", ["fecha"])
div = leer("ipc_division.csv", ["fecha"])
p10 = leer("ipc_producto_base2010.csv", ["fecha"])
p22 = leer("ipc_producto_base2022.csv", ["fecha"])
emp = leer("ipc_producto_empalme.csv", ["fecha"])
ims = leer("ims_nominal_real.csv", ["fecha"])
smn = leer("salario_minimo.csv", ["fecha_vigencia"])
pvp = leer("pvp_combustibles.csv", ["fecha_vigencia"])
ppi = leer("ppi_ursea.csv", ["fecha_cierre", "fecha_vigencia"])
alq = leer("alquileres.csv", ["fecha"])
pob = leer("censo_poblacion.csv")
ten = leer("censo_hogares_tenencia.csv")
I = ipc.set_index("fecha").indice

# ================================================================ A) valores publicados
print("A) Valores oficiales publicados")
ok(round(I["2026-01-01"], 2) == 115.36, f"IPC ene-2026 = 115,36 (DGI)  -> {I['2026-01-01']:.4f}")
ok(round(I["2026-06-01"], 2) == 118.13, f"IPC jun-2026 = 118,13 (DGI)  -> {I['2026-06-01']:.4f}")
M = ims.set_index("fecha").ims_nominal
for f, v in [("2018-12-01", 302.34), ("2020-05-01", 343.61), ("2021-05-01", 365.76)]:
    ok(round(M[f], 2) == v, f"IMS {f[:7]} = {v} (boletín INE)  -> {M[f]:.4f}")
s15 = smn.set_index("fecha_vigencia").importe_pesos_uy["2015-01-01"]
ok(s15 == 10000, f"Salario mínimo 1/1/2015 = $10.000 (decreto)  -> {s15:,.0f}")
# Informes técnicos del INE de octubre 2026 (IPC publicado el 5/11/2026; IMS el 30/11/2026)
R = ims.set_index("fecha")
ok(round(I["2026-10-01"], 2) == 119.83, f"IPC oct-2026 = 119,83 (informe técnico INE)  -> {I['2026-10-01']:.4f}")
ok(round(R.ims_nominal["2026-10-01"], 2) == 533.71, f"IMS oct-2026 = 533,71 (informe técnico INE)  -> {R.ims_nominal['2026-10-01']:.4f}")
ok(round(R.salario_real["2026-10-01"], 2) == 146.11, f"Salario real oct-2026 = 146,11 (informe técnico INE)  -> {R.salario_real['2026-10-01']:.4f}")
ok(pob.poblacion.sum() == 3499451, f"Censo 2023: población total = 3.499.451  -> {pob.poblacion.sum():,.0f}")

# ================================================================ B) relectura independiente
print("B) Relectura independiente de los originales (openpyxl / xlrd / regex)")

# IPC general (openpyxl)
ws = openpyxl.load_workbook(ruta("01_Precios_IPC", "IPC_general_desde1937_base2022.xlsx"), read_only=True).active
orig = {pd.Timestamp(r[0]): float(r[1]) for r in ws.iter_rows(values_only=True) if isinstance(r[0], dt.datetime)}
c, d = iguales(orig, I.to_dict(), 0)
ok(c and d < 1e-9, f"IPC general: {len(orig)} meses idénticos (dif. máx. {d:.1e})")

# IMS nominal y salario real (xlrd)
def xls_serie(nombre):
    sh = xlrd.open_workbook(ruta("02_Salarios_IMS_y_Minimo", nombre)).sheet_by_index(0)
    out = {}
    for i in range(sh.nrows):
        if sh.cell_type(i, 0) == xlrd.XL_CELL_DATE:
            out[pd.Timestamp(xlrd.xldate_as_datetime(sh.cell_value(i, 0), 0))] = num(sh.cell_value(i, 1))
    return out

for nombre, col in [("IMS_indice_general_desde1968.xls", "ims_nominal"),
                    ("IMS_SALARIO_REAL_general_desde1968.xls", "salario_real")]:
    o = xls_serie(nombre)
    c, d = iguales(o, ims.set_index("fecha")[col].to_dict(), 0)
    ok(c and d < 1e-9, f"{col}: {len(o)} meses idénticos (dif. máx. {d:.1e})")

# Salario mínimo (xlrd + regex de la fecha)
sh = xlrd.open_workbook(ruta("02_Salarios_IMS_y_Minimo", "SALARIO_MINIMO_NACIONAL_historico.xls")).sheet_by_index(0)
o = [num(sh.cell_value(i, 1)) for i in range(sh.nrows) if re.match(r"^\s*\d+\S*\s+de\s+\w+\s*/\s*\d{4}", str(sh.cell_value(i, 0)))]
ok(len(o) == len(smn) and all(abs(a / b - 1) < 1e-12 for a, b in zip(o, smn.importe_pesos_uy)),
   f"Salario mínimo: {len(o)} ajustes idénticos y en el mismo orden")

# IPC por producto base 2010 (xlrd): alquiler, nafta y gasoil, todos los meses
MESES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
         "setiembre": 9, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
wb = xlrd.open_workbook(ruta("01_Precios_IPC", "IPC_por_producto_Pais_2011-2022_base2010.xls"))
o = {}
for sh in wb.sheets():
    filas = {str(sh.cell_value(i, 0)).strip(): i for i in range(sh.nrows)}
    for j in range(sh.ncols):
        m = re.match(r"\s*([A-Za-z]+)\s+(\d{4})", str(sh.cell_value(7, j)))
        if m:
            f = pd.Timestamp(int(m.group(2)), MESES[m.group(1).lower()], 1)
            for cod in ("04110010", "07221010", "07221020"):
                o[(cod, f)] = float(sh.cell_value(filas[cod], j + 1))
x = p10[p10.codigo.isin(["04110010", "07221010", "07221020"])].set_index(["codigo", "fecha"]).indice.to_dict()
c, d = iguales(o, x, 0)
ok(c and d < 1e-9, f"IPC producto base 2010 (alquiler, nafta, gasoil): {len(o)} valores idénticos")

# IPC por producto base 2022 (openpyxl)
ws = openpyxl.load_workbook(ruta("01_Precios_IPC", "IPC_por_producto_Pais_desde2022-11_base2022.xlsx"), read_only=True).active
rows = list(ws.iter_rows(values_only=True))
ifech = next(i for i, r in enumerate(rows) if r[5] and str(r[5]).strip() == "Descripción")
fechas = [pd.Timestamp(v) for v in rows[ifech][7:] if isinstance(v, dt.datetime)]
o = {}
for r in rows[ifech + 1:]:
    cods = [str(v).strip() for v in r[:5] if isinstance(v, str) and v.strip()]
    if cods and cods[-1] in ("04110000", "07222001", "07221001"):
        for f, v in zip(fechas, r[7:]):
            o[(cods[-1], f)] = float(v)
x = p22[p22.codigo.isin(["04110000", "07222001", "07221001"])].set_index(["codigo", "fecha"]).indice.to_dict()
c, d = iguales(o, x, 0)
ok(c and d < 1e-9, f"IPC producto base 2022 (alquiler, nafta, gasoil): {len(o)} valores idénticos")

# ANCAP (regex sobre el HTML crudo): misma cantidad de precios y misma suma
html = open(ruta("04_Combustibles", "ANCAP_historico_precios_venta_al_publico_1974-2026.html"), encoding="utf-8", errors="replace").read()
precios = []
for fila in re.findall(r"<tr[^>]*>(.*?)</tr>", html, flags=re.S | re.I):
    celdas = [re.sub(r"<[^>]+>|&nbsp;|\s", "", c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", fila, flags=re.S | re.I)]
    if celdas and re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", celdas[0]):
        precios += [float(c.replace(",", ".")) for c in celdas[1:] if c]
limpio = pvp.texto_original.map(lambda t: float(t.replace(" ", "").replace(",", ".")))
ok(len(precios) == len(pvp) and abs(sum(precios) - limpio.sum()) < 1e-6,
   f"ANCAP: {len(precios)} precios en el HTML = {len(pvp)} en la tabla; sumas iguales")

# Alquileres (openpyxl): fila "Total general" de los 4 archivos
for arch, col in [("cantidad", "contratos_vigentes"), ("precio_promedio", "precio_promedio")]:
    for serie, suf in [("cerrada", "2019-2026_serie_cerrada"), ("abierta", "desde2025-09")]:
        ws = openpyxl.load_workbook(ruta("05_Alquileres_INE", f"Alquileres_vigentes_{arch}_por_departamento_{suf}.xlsx"), read_only=True).active
        rr = list(ws.iter_rows(values_only=True))
        tot = next(r for r in rr if r[0] and str(r[0]).strip() == "Total general")
        x = alq[(alq.serie == serie) & (alq.codigo_depto == "00")]
        # el orden de columnas del original puede ser descendente: se compara como conjunto ordenado por fecha
        anios, a = [], None
        for v in rr[0][1:]:
            a = v if v is not None else a
            anios.append(int(a))
        fe = [pd.Timestamp(y, MESES[str(m).strip().lower()], 1) for y, m in zip(anios, rr[1][1:])]
        o = dict(zip(fe, [float(v) for v in tot[1:]]))
        c, d = iguales(o, x.set_index("fecha")[col].to_dict(), 0)
        ok(c and d == 0, f"Alquileres {serie}, {col}: total país idéntico en {len(o)} meses")

# Censo (openpyxl)
ws = openpyxl.load_workbook(ruta("06_Censo_2023", "Censo2023_poblacion_superficie_densidad_por_departamento.xlsx"), read_only=True).active
o = {str(r[0]).zfill(2): float(r[2]) for r in ws.iter_rows(values_only=True) if r[0] is not None and re.fullmatch(r"\d{1,2}", str(r[0]).strip())}
c, d = iguales(o, pob.set_index("codigo_depto").poblacion.to_dict(), 0)
ok(c and d == 0, f"Censo: población de los {len(o)} departamentos idéntica")

# ================================================================ C) coherencia y estructura
print("C) Coherencia entre fuentes y estructura")
r = reg.pivot(index="fecha", columns="region", values="indice")
ok((r["Total país"] - I.reindex(r.index)).abs().max() < 1e-6, "IPC región: Total país = IPC general")
w = ((r["Total país"] - r["Interior"]) / (r["Montevideo"] - r["Interior"]))["2022-11-01":]
raros = w[(w - w.median()).abs() > 0.005].index.strftime("%Y-%m").tolist()
ok(raros == ["2026-08"], f"IPC región: peso implícito de Montevideo estable ({w.median():.4f}) salvo {raros} (marcado en nota)")
ok(reg[reg.nota.fillna("") != ""].fecha.dt.strftime("%Y-%m").tolist() == ["2026-08"], "IPC región: ago-2026 Interior marcado [sin verificar]")
d01 = div[div.division == "01"].set_index("fecha").indice
g01 = p22[p22.codigo == "01"].set_index("fecha").indice
ok((d01.reindex(g01.index) - g01).abs().max() < 1e-6, "IPC división 01 = Alimentos del IPC por producto base 2022")
gen22 = p22[p22.codigo == "general"].set_index("fecha").indice
ok((gen22 - I.reindex(gen22.index)).abs().max() < 1e-3, "IPC producto base 2022: fila general = IPC general (≤0,001)")
eg = emp[emp.producto == "general"].set_index("fecha").indice
ok((eg - I.reindex(eg.index)).abs().max() < 0.005, f"Empalme del índice general = IPC general oficial (dif. máx. {(eg - I.reindex(eg.index)).abs().max():.4f})")
for prod in ("alquiler", "nafta", "gasoil"):
    e = emp[emp.producto == prod]
    ok(len(e) == 191 and meses_continuos(e.fecha) and abs(e.set_index("fecha").indice["2022-10-01"] - 100) < 1e-9,
       f"Empalme {prod}: 191 meses continuos (dic-2010 a oct-2026), oct-2022 = 100")
for base, t, nivs in [("2010", p10, ["division", "grupo", "clase", "subclase", "producto"]),
                      ("2022", p22, ["division", "grupo", "clase", "subclase", "producto"])]:
    u = t[t.fecha == t.fecha.min()]
    sumas = [round(u[u.nivel == n].ponderacion.sum(), 6) for n in nivs]
    ok(all(s == 1 for s in sumas), f"Ponderaciones base {base}: suman 1 en los 5 niveles")
for nombre, t, k in [("ipc_division", div, ["division", "fecha"]), ("ipc_producto_base2010", p10, ["codigo", "fecha"]),
                     ("ipc_producto_base2022", p22, ["codigo", "fecha"]), ("ipc_producto_empalme", emp, ["producto", "fecha"]),
                     ("ims_nominal_real", ims, ["fecha"]), ("alquileres", alq, ["serie", "codigo_depto", "fecha"]),
                     ("pvp_combustibles", pvp, ["producto_original", "fecha_vigencia"])]:
    ok(not t.duplicated(k).any(), f"{nombre}: sin duplicados en {'+'.join(k)}")
ok(meses_continuos(ipc.fecha) and meses_continuos(ims.fecha), "IPC general e IMS: meses continuos, sin huecos")
ok(ims[["ims_nominal", "salario_real"]].notna().all().all() and (ims.ims_nominal > 0).all(), "IMS: sin faltantes ni valores ≤0")

# Salario real: recálculo IMS/IPC vs oficial
malos = ims[ims.dif_recalculo_pct.abs() > 0.1]
ok(malos.fecha.dt.strftime("%Y-%m").tolist() == ["1974-06", "1990-06"],
   f"Salario real oficial = IMS/IPC (dif. ≤0,1 %) en {len(ims) - len(malos)} de {len(ims)} meses; excepciones conocidas: {malos.fecha.dt.strftime('%Y-%m').tolist()}")
ok((ims.nota.fillna("") != "").sum() == 2, "Salario real: las 2 excepciones están marcadas [sin verificar]")

# Salario real que usa la web (decisión del 2/12/2026): serie publicada por el INE, salvo jun-1974 y
# jun-1990, donde se usa IMS nominal ÷ IPC (julio 2008 = 100). IMS ÷ IPC se recalcula acá por otro camino
# (merge por fecha y base tomada de la fila de jul-2008) y se compara con la del INE.
_m = ims[["fecha", "ims_nominal"]].merge(ipc[["fecha", "indice"]], on="fecha", how="left")
_b = _m[_m.fecha == pd.Timestamp("2008-07-01")].iloc[0]
_sr_f = (_m.ims_nominal / _b.ims_nominal) / (_m.indice / _b.indice) * 100
_d = (_sr_f / ims.salario_real - 1) * 100
# Serie de la web: la del INE, con IMS ÷ IPC solo en los meses distintos.
ims["sr_web"] = ims.salario_real.where(_d.abs() <= 0.06, _sr_f)
_fuera = ims.fecha[_d.abs() > 0.06].dt.strftime("%Y-%m").tolist()
ok(_fuera == ["1974-06", "1990-06"],
   f"IMS ÷ IPC = salario real del INE (dif. ≤0,06 %) en {len(ims) - len(_fuera)} de {len(ims)} meses; distintos: {_fuera}")
_dk = dict(zip(ims.fecha.dt.strftime("%Y-%m"), zip(ims.salario_real, ims.sr_web)))
ok(round(_dk["1974-06"][0], 2) == 170.15 and round(_dk["1974-06"][1], 2) == 162.28
   and round(_dk["1990-06"][0], 2) == 94.82 and round(_dk["1990-06"][1], 2) == 100.18,
   "Diferencias conocidas (METODOLOGIA): jun-1974 INE 170,15 vs IMS÷IPC 162,28; jun-1990 INE 94,82 vs IMS÷IPC 100,18")
# Lo que afirma Metodología: en esos meses el IMS y el IPC son coherentes con sus variaciones publicadas
# y el mes siguiente vuelve a coincidir.
_ip = ipc.set_index("fecha")
_ii = ims.set_index("fecha")
_coh = all(abs(_ii.ims_nominal.pct_change()[pd.Timestamp(m)] * 100 - _ii.ims_nominal_var_pct[pd.Timestamp(m)]) < 0.01
           and abs(_ip.indice.pct_change()[pd.Timestamp(m)] * 100 - _ip.var_mensual_pct[pd.Timestamp(m)]) < 0.01
           and abs(_d[ims.fecha == pd.Timestamp(m) + pd.DateOffset(months=1)].iloc[0]) <= 0.06
           for m in ("1974-06-01", "1990-06-01"))
ok(_coh, "Jun-1974 y jun-1990: variación publicada del IMS y del IPC = la de sus índices, y julio vuelve a coincidir")
ok((ims.sr_web == ims.salario_real).sum() == len(ims) - 2, "Salario real web = serie del INE salvo 2 meses (IMS ÷ IPC)")

# Nafta: ANCAP vs precio medio del IPC (dos caminos)
sup = pvp[pvp.producto_original.isin(["Super 95 SP", "Super 95-SP", "Super 95- 30-S", "Super 95-30S"])].sort_values("fecha_vigencia")
for f in ("2010-12-01", "2018-12-01", "2022-10-01"):
    a = sup[sup.fecha_vigencia <= f].precio_pesos_uy.iloc[-1]
    b = p10[(p10.codigo == "07221010") & (p10.fecha == f)].precio_medio.iloc[0]
    ok(abs(a / b - 1) < 0.005, f"Nafta {f[:7]}: Super 95 ANCAP {a:.2f} vs precio medio IPC {b:.2f} (dif. {abs(a / b - 1) * 100:.2f} %)")
ok(pvp.precio_moneda_original.isna().sum() == 1, "ANCAP: un solo precio ilegible ('1 80,00', oct-1990), marcado y vacío")

# Alquileres: suma de departamentos y promedio ponderado
for serie in ("cerrada", "abierta"):
    a = alq[alq.serie == serie]
    dep = a[a.codigo_depto != "00"]
    tot = a[a.codigo_depto == "00"].set_index("fecha")
    s = dep.groupby("fecha").contratos_vigentes.sum()
    ok((s - tot.contratos_vigentes).abs().max() == 0 and dep.groupby("fecha").size().eq(19).all(),
       f"Alquileres {serie}: 19 departamentos y su suma = total país en todos los meses")
    pp = (dep.precio_promedio * dep.contratos_vigentes).groupby(dep.fecha).sum() / s
    ok(((pp / tot.precio_promedio - 1).abs() * 100).max() < 0.01, f"Alquileres {serie}: precio total = promedio ponderado de departamentos (≤0,01 %)")

# Censo: sumas (el INE avisa diferencias de redondeo por ponderación)
T = ten[ten.categoria_vivienda == "Total"]
for area in ("Total", "Urbana", "Rural"):
    x = T[T.area == area]
    dif = abs(x[x.nivel == "tenencia"].hogares.sum() - x[x.nivel == "total_area"].hogares.iloc[0])
    ok(dif <= 2, f"Censo hogares {area}: suma de tenencias = total (dif. {dif:.0f}, redondeo)")
tot = lambda a: T[(T.area == a) & (T.nivel == "total_area")].hogares.iloc[0]
ok(tot("Urbana") + tot("Rural") == tot("Total"), "Censo hogares: urbana + rural = total")
ok((pob.poblacion / pob.area_km2 - pob.densidad_hab_km2).abs().max() < 1e-6, "Censo: densidad = población / área")

# PPI
ok((ppi.nota.fillna("") != "").sum() == 2, "PPI URSEA: 2 filas con fecha_vigencia repetida, marcadas")

# ================================================================ D) datos de la web
# Recalcula las cifras de web/public/data/salario_real.json por otro camino
# (merge_asof y fechas como texto) y controla que la página no tenga cifras escritas a mano.
print("\nD) Datos de la web")
import json
ruta_json = os.path.join(RAIZ, "web", "public", "data", "salario_real.json")
if not os.path.exists(ruta_json):
    ok(False, "falta web/public/data/salario_real.json (correr scripts/exportar_web.py)")
else:
    W = json.load(open(ruta_json, encoding="utf-8"))
    sr = ims[["fecha", "sr_web", "ims_nominal"]].rename(columns={"sr_web": "salario_real"}).merge(ipc[["fecha", "indice"]], on="fecha")
    sr = pd.merge_asof(sr.sort_values("fecha"), smn.rename(columns={"fecha_vigencia": "fecha"}).sort_values("fecha"),
                       on="fecha", direction="backward")
    u = sr.fecha.max()
    sr["smn_r"] = sr.importe_pesos_uy * sr.indice[sr.fecha == u].iloc[0] / sr.indice
    sr["anio"] = sr.fecha.dt.year
    ven = sr[sr.fecha > u - pd.DateOffset(months=12)]
    ok(len(ven) == 12 and W["cifras"]["ventana_reciente"]["desde"] == ven.fecha.min().strftime("%Y-%m"),
       f"Web: ventana de 12 meses {W['cifras']['ventana_reciente']}")
    for anio, c in W["cifras"]["comparaciones"].items():
        a = sr[sr.anio == int(anio)]
        for col, clave in (("salario_real", "salario_real_var_pct"), ("smn_r", "smn_real_var_pct"),
                           ("ims_nominal", "ims_nominal_var_pct"), ("indice", "ipc_var_pct")):
            v = (ven[col].mean() / a[col].mean() - 1) * 100
            ok(abs(v - c[clave]) < 1e-9, f"Web: {clave} vs {anio} = {c[clave]:.4f} (recalculado {v:.4f})")
    filas = pd.DataFrame(W["series"])
    ok(len(filas) == len(sr) and (filas.salario_real - sr.salario_real.values).abs().max() < 1e-6,
       f"Web: serie de salario real = INE con IMS ÷ IPC en 2 meses ({len(filas)} meses)")
    ok(all("nota" not in f for f in W["series"]), "Web: la serie del capítulo 01 no trae notas ni marcas")
    desde = filas.mes >= W["cifras"]["smn_desde"]
    d = (filas.smn_real[desde] - sr.smn_r.values[desde.values]).abs() / sr.smn_r.values[desde.values]
    ok(d.max() < 1e-8 and filas.smn_real[~desde].isna().all(),
       f"Web: salario mínimo real = recálculo desde {W['cifras']['smn_desde']} y vacío antes")
    ok(W["cifras"]["smn_vigente"]["importe"] == smn.importe_pesos_uy.iloc[-1], "Web: salario mínimo vigente = último ajuste publicado")
    # La página no debe tener cifras escritas a mano. Se permiten los números de capítulo (01-05)
    # y el 100 de la definición de índice ("año base = 100"), que no es un dato.
    html = open(os.path.join(RAIZ, "web", "index.html"), encoding="utf-8").read()
    texto = re.sub(r"<[^>]+>", " ", re.sub(r"<span class=\"num\">0\d</span>|<span>0\d</span>", "", html))
    texto = re.sub(r"\b100\b", "", texto)
    texto = re.sub(r"\bD3\b", "", texto)       # nombre de la librería de gráficos (7g), no una cifra
    ok(not re.search(r"\d", texto), "Web: index.html sin cifras escritas a mano")

# ================================================================ E) nafta (capítulo 02)
# Cambios de moneda (texto leído en IMPO): nuevo peso = $ 1.000 desde el 1/7/1975 (DL 14.316, art. 1);
# peso uruguayo = N$ 1.000 desde el 1/3/1993 (Decreto 636/992, art. 1). Los datos de ANCAP deben
# cambiar de escala justo ahí: la fecha cae entre el último precio viejo y el primero nuevo, y con
# ÷1000 la suba de la nafta en ese hueco queda por debajo de la del IPC (con ÷100 o ÷10.000 no).
sup_vieja = pvp[pvp.producto_original.isin(["Super", "95 Supra"])].sort_values("fecha_vigencia")
for fecha_norma in ("1975-07-01", "1993-03-01"):
    antes = sup_vieja[sup_vieja.fecha_vigencia < fecha_norma].iloc[-1]
    despues = sup_vieja[sup_vieja.fecha_vigencia >= fecha_norma].iloc[0]
    salto = despues.precio_moneda_original * 1000 / antes.precio_moneda_original
    i0 = ipc.set_index("fecha").indice[antes.fecha_vigencia.to_period("M").to_timestamp()]
    i1 = ipc.set_index("fecha").indice[despues.fecha_vigencia.to_period("M").to_timestamp()]
    ok(antes.moneda_original != despues.moneda_original and 1 <= salto <= i1 / i0,
       f"Moneda {fecha_norma}: {antes.fecha_vigencia:%d/%m/%Y} {antes.precio_moneda_original:g} → "
       f"{despues.fecha_vigencia:%d/%m/%Y} {despues.precio_moneda_original:g} (×1000: {salto:.3f}; IPC {i1 / i0:.3f})")

ruta_n = os.path.join(RAIZ, "web", "public", "data", "nafta.json")
if not os.path.exists(ruta_n):
    ok(False, "falta web/public/data/nafta.json (correr scripts/exportar_web.py)")
else:
    N = json.load(open(ruta_n, encoding="utf-8"))
    fn = pd.DataFrame(N["series"])
    fn["fecha"] = pd.to_datetime(fn.mes + "-01")
    # Otro camino para el promedio mensual: intervalos de vigencia recortados a cada mes (sin serie diaria).
    cad = [c["producto"] for c in N["meta"]["cadena_productos"]]
    v = (pvp[pvp.producto_original.isin(cad)].dropna(subset=["precio_pesos_uy"])
         .groupby("fecha_vigencia").precio_pesos_uy.first().sort_index())
    ini = list(v.index)
    fin = ini[1:] + [pd.Timestamp("2100-01-01")]
    rec = []
    for m in fn.fecha:
        m1 = m + pd.offsets.MonthBegin(1)
        tot = sum((min(f_, m1) - max(i_, m)).days * p for i_, f_, p in zip(ini, fin, v.values) if i_ < m1 and f_ > m)
        rec.append(tot / (m1 - m).days)
    fn["rec"] = rec
    ok((fn.precio_nominal / fn.rec - 1).abs().max() < 1e-8, f"Nafta web: precio mensual = recálculo por intervalos ({len(fn)} meses)")
    ipcs = ipc.set_index("fecha").indice
    u = fn.fecha.max()
    real = fn.rec * ipcs[u] / ipcs[fn.fecha].values
    ok((fn.precio_real / real - 1).abs().max() < 1e-8, f"Nafta web: precio real en pesos de {u:%Y-%m} = recálculo")
    smn_m = pd.merge_asof(fn[["fecha"]], smn.rename(columns={"fecha_vigencia": "fecha"}), on="fecha")
    lit = (smn_m.importe_pesos_uy / fn.rec).where(fn.mes >= N["cifras"]["smn_desde"])
    ok(((fn.litros_smn - lit).abs() / lit).max() < 1e-8 and fn.litros_smn[fn.mes < N["cifras"]["smn_desde"]].isna().all(),
       "Nafta web: litros por salario mínimo = recálculo (y vacío antes de 2010)")
    # Definición única: cociente de promedios (salario real promedio ÷ precio real promedio del período).
    fn["real"], fn["anio"] = real, fn.fecha.dt.year
    fn["smnr"] = smn_m.importe_pesos_uy.where(fn.mes >= N["cifras"]["smn_desde"]).values * ipcs[u] / ipcs[fn.fecha].values
    fn["sr"] = fn[["fecha"]].merge(ims[["fecha", "sr_web"]], on="fecha", how="left").sr_web.values
    ok((fn.salario_real - fn.sr).abs().max() < 1e-6, "Nafta web: salario real = la del capítulo 01")
    ven = fn[fn.fecha > u - pd.DateOffset(months=12)]
    ok(abs(N["cifras"]["litros_smn_prom_reciente"] - ven.smnr.mean() / ven.real.mean()) < 1e-8,
       f"Nafta web: litros por salario mínimo (12 meses) = promedio del salario mínimo real ÷ promedio del precio real "
       f"({N['cifras']['litros_smn_prom_reciente']:.1f})")
    for anio, c in N["cifras"]["comparaciones"].items():
        a = fn[fn.anio == int(anio)]
        rp = ven.real.mean() / a.real.mean()
        for clave, x in (("precio_real_var_pct", rp), ("litros_smn_var_pct", ven.smnr.mean() / a.smnr.mean() / rp),
                         ("poder_compra_var_pct", ven.sr.mean() / a.sr.mean() / rp)):
            ok(abs((x - 1) * 100 - c[clave]) < 1e-8, f"Nafta web: {clave} vs {anio} = {c[clave]:.4f} (recalculado {(x - 1) * 100:.4f})")
        # Coherencia con el capítulo 01: (1 + var litros) = (1 + var salario real) / (1 + var precio real)
        c1 = W["cifras"]["comparaciones"][anio]
        for k1, k2 in (("smn_real_var_pct", "litros_smn_var_pct"), ("salario_real_var_pct", "poder_compra_var_pct")):
            ded = ((1 + c1[k1] / 100) / (1 + c["precio_real_var_pct"] / 100) - 1) * 100
            ok(abs(ded - c[k2]) < 1e-6, f"Nafta web: {k2} vs {anio} se deduce del capítulo 01 ({ded:.2f} %)")
    # Dos fuentes: promedio mensual de ANCAP vs precio medio de la nafta en el IPC, todos los meses
    # (dic-2010 a oct-2022 directo; después, proyectado con el índice base 2022).
    n10 = p10[p10.codigo == "07221010"].set_index("fecha").precio_medio.dropna()
    n22 = p22[p22.codigo == "07222001"].set_index("fecha").indice
    proy = n10.iloc[-1] * n22 / n22[n10.index[-1]]
    ref = pd.concat([n10, proy[proy.index > n10.index[-1]]])
    dif = (fn.set_index("fecha").rec.reindex(ref.index) / ref - 1).abs() * 100
    ok(dif.notna().all() and dif.max() < 0.5,
       f"Nafta: ANCAP vs precio medio del IPC en {len(dif)} meses ({ref.index[0]:%Y-%m} a {ref.index[-1]:%Y-%m}), dif. máx. {dif.max():.2f} %")
    ok(N["cifras"]["precio_vigente"]["precio"] == v.iloc[-1], f"Nafta web: precio vigente = último de ANCAP ({v.iloc[-1]})")

# ================================================================ F) alquiler (capítulo 03)
print("\nF) Alquiler")
import math
import unicodedata

# Valores publicados en los boletines técnicos del INE "Mercado de alquileres" (leídos el 2/12/2026).
# URL: https://www5.ine.gub.uy/documents/Estadísticaseconómicas/HTML/IAI/Alquileres/<año>/IAI Alquileres <Mes> <año>.html
# Desde el boletín de junio 2026 la serie abierta usa media recortada al 95 % y corrige las cantidades
# desde set-2025: por eso el boletín de abril 2026 ($22.432) ya no coincide y no se usa.
BOLETINES = {("cerrada", "2025-09"): (20937, 88878), ("cerrada", "2025-12"): (21177, 88969),
             ("cerrada", "2026-03"): (21400, 89404), ("abierta", "2026-06"): (22245, 149789),
             ("abierta", "2026-07"): (22278, 152943)}
for (serie, m), (precio, cant) in BOLETINES.items():
    x = alq[(alq.serie == serie) & (alq.codigo_depto == "00") & (alq.fecha == pd.Timestamp(m + "-01"))]
    ok(len(x) == 1 and x.precio_promedio.iloc[0] == precio and x.contratos_vigentes.iloc[0] == cant,
       f"Alquileres {serie} {m}: ${precio} y {cant} contratos = boletín técnico del INE")
# Boletín de julio 2026: participación de cada departamento en los contratos vigentes (%, 2 decimales).
PART_JUL26 = {"Canelones": 11.66, "Maldonado": 4.22, "Colonia": 2.69, "Paysandú": 1.96, "San José": 1.92}
j = alq[(alq.serie == "abierta") & (alq.fecha == "2026-07-01")].set_index("departamento").contratos_vigentes
calc = {d: round(j[d] / j["Total país"] * 100, 2) for d in PART_JUL26}
ok(calc == PART_JUL26, f"Alquileres abierta jul-2026: participación por departamento = boletín ({calc})")

ruta_a = os.path.join(RAIZ, "web", "public", "data", "alquiler.json")
ruta_g = os.path.join(RAIZ, "web", "public", "data", "departamentos.geojson")
if not (os.path.exists(ruta_a) and os.path.exists(ruta_g)):
    ok(False, "faltan alquiler.json o departamentos.geojson (correr scripts/exportar_web.py)")
else:
    A = json.load(open(ruta_a, encoding="utf-8"))
    # --- serie larga: empalme rehecho desde las tablas por producto (no desde ipc_producto_empalme)
    b10 = p10[p10.codigo.str.zfill(8) == "04110010"].set_index("fecha").indice.dropna()
    b22 = p22[p22.codigo.str.zfill(8) == "04110000"].set_index("fecha").indice.dropna()
    corte = pd.Timestamp("2022-10-01")
    ok(abs(b22[corte] - 100) < 1e-6, "Alquiler IPC: el índice base 2022 vale 100 en oct-2022")
    rec = pd.concat([b10[b10.index <= corte] * 100 / b10[corte], b22[b22.index > corte]])
    fa = pd.DataFrame(A["ipc"])
    fa["fecha"] = pd.to_datetime(fa.mes + "-01")
    fa = fa.set_index("fecha")
    ok(((fa.ipc_alquiler / rec.reindex(fa.index) - 1).abs() < 1e-8).all(),
       f"Alquiler web: índice del IPC = empalme rehecho desde base 2010 y base 2022 ({len(fa)} meses)")
    ok((fa.ipc - I.reindex(fa.index)).abs().max() < 1e-6, "Alquiler web: IPC general = serie oficial")
    sr_of = ims.set_index("fecha").sr_web
    ok((fa.salario_real - sr_of.reindex(fa.index)).abs().max() < 1e-6, "Alquiler web: salario real = la del capítulo 01")
    real = rec.reindex(fa.index) / I.reindex(fa.index)
    u = fa.index.max()
    ven = fa.index[fa.index > u - pd.DateOffset(months=12)]
    for anio, c in A["cifras"]["ipc"]["comparaciones"].items():
        en = fa.index[fa.index.year == int(anio)]
        ok(len(en) == 12 and len(ven) == 12, f"Alquiler web: {anio} y últimos 12 meses completos")
        ra = real[ven].mean() / real[en].mean()
        rs = sr_of[ven].mean() / sr_of[en].mean()
        for clave, x in (("alquiler_real_var_pct", ra), ("salario_real_var_pct", rs), ("poder_compra_var_pct", rs / ra)):
            ok(abs((x - 1) * 100 - c[clave]) < 1e-8, f"Alquiler web: {clave} vs {anio} = {c[clave]:.4f} (recalculado {(x - 1) * 100:.4f})")
    # Salario real vs 2020 debe ser el mismo número del capítulo 01 (misma ventana, misma serie).
    ok(abs(A["cifras"]["ipc"]["comparaciones"]["2020"]["salario_real_var_pct"] - W["cifras"]["comparaciones"]["2020"]["salario_real_var_pct"]) < 1e-9,
       "Alquiler web: salario real vs 2020 = cifra del capítulo 01")

    # --- panel: relectura del Excel original de la serie abierta (openpyxl), TODOS los departamentos
    def norm(t):
        return "".join(ch for ch in unicodedata.normalize("NFKD", str(t)) if not unicodedata.combining(ch)).upper().strip()
    ult = A["cifras"]["panel"]["ultimo_mes"]
    leido = {}
    for arch, campo in (("precio_promedio", "precio"), ("cantidad", "contratos")):
        ws = openpyxl.load_workbook(ruta("05_Alquileres_INE", f"Alquileres_vigentes_{arch}_por_departamento_desde2025-09.xlsx"), read_only=True).active
        rr = list(ws.iter_rows(values_only=True))
        anios, a_ = [], None
        for v_ in rr[0][1:]:
            a_ = v_ if v_ is not None else a_
            anios.append(int(a_))
        fe = [f"{y}-{MESES[str(m).strip().lower()]:02d}" for y, m in zip(anios, rr[1][1:])]
        col = fe.index(ult) + 1
        for r in rr[2:]:
            if r[0] and r[col] is not None:
                leido.setdefault(norm(r[0]).replace("TOTAL GENERAL", "TOTAL PAIS"), {})[campo] = float(r[col])
    web = {norm(d["departamento"]): d for d in A["departamentos"]}
    coinc = all(web[k]["precio"] == leido[k]["precio"] and web[k]["contratos"] == leido[k]["contratos"] for k in web)
    ok(set(web) <= set(leido) and len(web) == 20 and coinc,
       f"Alquiler web: precio y contratos de {ult} en los 19 departamentos + total = Excel original releído con openpyxl")
    sm = smn.sort_values("fecha_vigencia")
    sm_mes = lambda m: sm[sm.fecha_vigencia <= pd.Timestamp(m + "-01")].importe_pesos_uy.iloc[-1]
    ok(all(abs(d["en_smn"] - d["precio"] / sm_mes(ult)) < 1e-12 for d in A["departamentos"]),
       f"Alquiler web: alquiler en salarios mínimos = precio ÷ salario mínimo vigente en {ult} (${sm_mes(ult):.0f})")
    pn = pd.DataFrame(A["panel"])
    ok(all(abs(r.en_smn - r.precio / sm_mes(r.mes)) < 1e-12 and r.smn == sm_mes(r.mes) for r in pn.itertuples()),
       f"Alquiler web: panel ({len(pn)} meses de las dos series) en salarios mínimos = recálculo")
    ok(set(pn.serie) == {"cerrada", "abierta"} and not pn.duplicated(["serie", "mes"]).any(),
       "Alquiler web: las dos series del panel van separadas (sin empalme)")
    ant = A["cifras"]["panel"]["mes_12_antes"]
    a12 = alq[(alq.serie == "abierta") & (alq.fecha == pd.Timestamp(ant + "-01"))].set_index("codigo_depto").precio_promedio
    ok(all(abs(d["precio_var12_pct"] - (d["precio"] / a12[d["codigo_depto"]] - 1) * 100) < 1e-9 for d in A["departamentos"]),
       f"Alquiler web: variación en 12 meses ({ant} a {ult}) dentro de la serie abierta = recálculo")
    # Coherencia entre fuentes distintas (no deben ser iguales, sí parecidas): variación de la serie
    # cerrada en todo su período vs variación del índice de alquiler del IPC en el mismo período.
    cz = pn[pn.serie == "cerrada"].set_index("mes").precio
    v_panel = (cz.iloc[-1] / cz.iloc[0] - 1) * 100
    v_ipc = (rec[pd.Timestamp(cz.index[-1] + "-01")] / rec[pd.Timestamp(cz.index[0] + "-01")] - 1) * 100
    ok(abs(v_panel - v_ipc) < 5, f"Alquiler: serie cerrada {v_panel:+.1f} % vs índice del IPC {v_ipc:+.1f} % ({cz.index[0]} a {cz.index[-1]}), dif. < 5 puntos")

    # --- pocos contratos, saltos mensuales y corrección de set-2025
    umb = A["cifras"]["panel"]["umbral_pocos_contratos"]
    ok(all(d["pocos"] == (d["codigo_depto"] != "00" and d["contratos"] < umb) for d in A["departamentos"]),
       f"Alquiler web: marca de pocos contratos (< {umb}) en {sum(d['pocos'] for d in A['departamentos'])} departamentos")
    piv = alq[alq.serie == "abierta"].pivot(index="fecha", columns="codigo_depto", values="precio_promedio").sort_index()
    sal = (piv / piv.shift(1) - 1).abs().max() * 100
    ok(all(abs(d["max_salto_pct"] - sal[d["codigo_depto"]]) < 1e-9 for d in A["departamentos"]),
       "Alquiler web: mayor variación mensual de cada departamento = recálculo")
    ab4 = alq[(alq.serie == "abierta") & (alq.codigo_depto == "00") & (alq.fecha == "2026-04-01")].iloc[0]
    ok((ab4.precio_promedio, ab4.contratos_vigentes) != (22432, 143989),
       f"Alquileres abierta abr-2026: el archivo (${ab4.precio_promedio:.0f}, {ab4.contratos_vigentes:.0f}) ya no es el del boletín de abril "
       f"($22432, 143989), anterior a la corrección de set-2025 (documentado)")
    # --- saltos anuales del poder de compra: variación media por mes del año (salarios en pesos e índice de alquiler)
    aj = A["cifras"]["ipc"]["ajustes"]
    imsn = ims.set_index("fecha").ims_nominal.reindex(fa.index)
    vi = (imsn / imsn.shift(1) - 1).dropna() * 100
    va = (rec.reindex(fa.index) / rec.reindex(fa.index).shift(1) - 1).dropna() * 100
    pm = vi.groupby(vi.index.month).mean()
    top = list(pm.sort_values(ascending=False).index[:2])
    ok(top == aj["meses_ajuste"] and all(abs(pm[m] - v_) < 1e-9 for m, v_ in zip(top, aj["ims_var_media_meses_ajuste"]))
       and abs(pm.drop(top).max() - aj["ims_var_media_otros_max"]) < 1e-9 and abs(va.mean() - aj["alquiler_var_media"]) < 1e-9,
       f"Alquiler web: ajustes salariales en los meses {top} ({pm[top[0]]:.2f} % y {pm[top[1]]:.2f} %; resto ≤ {pm.drop(top).max():.2f} %), "
       f"alquiler {va.mean():.2f} % por mes = recálculo")

    # --- saltos anuales en la nafta (capítulo 02): mismo cálculo, otro camino (fn del bloque E)
    ajn = N["cifras"]["ajustes"]
    cn = fn[fn.mes >= N["cifras"]["contraste_ipc"]["desde"]].set_index("fecha")
    imc = ims.set_index("fecha").ims_nominal.reindex(cn.index)
    vin = (imc / imc.shift(1) - 1).dropna() * 100
    pmn = vin.groupby(vin.index.month).mean()
    topn = list(pmn.sort_values(ascending=False).index[:2])
    vpn = (cn.precio_nominal / cn.precio_nominal.shift(1) - 1).dropna() * 100
    ok(topn == ajn["meses_ajuste"] and abs(pmn.drop(topn).max() - ajn["ims_var_media_otros_max"]) < 1e-9
       and all(abs(pmn[m] - v_) < 1e-9 for m, v_ in zip(topn, ajn["ims_var_media_meses_ajuste"]))
       and abs((vpn.abs() < 1e-9).mean() * 100 - ajn["nafta_meses_sin_cambio_pct"]) < 1e-9
       and abs((vpn < -1e-9).mean() * 100 - ajn["nafta_meses_baja_pct"]) < 1e-9,
       f"Nafta web: saltos anuales (ajustes en {topn}; nafta sin cambio {ajn['nafta_meses_sin_cambio_pct']:.1f} % y con baja "
       f"{ajn['nafta_meses_baja_pct']:.1f} % de los meses) = recálculo")
    sinb = [m for m in [A["cifras"]["panel"]["ultimo_mes"]] if m not in {b_["mes"] for b_ in A["meta"]["boletines"]}]
    print(f"  AVISO Alquiler: meses mostrados sin boletín técnico del INE: {sinb} (la página lo dice; revisar a mediados de diciembre)")

    # --- mapa: 19 polígonos, códigos INE, anillos cerrados en sentido horario, áreas vs Censo
    G = json.load(open(ruta_g, encoding="utf-8"))
    cods = sorted(f["properties"]["codigo_depto"] for f in G["features"])
    ok(cods == [f"{i:02d}" for i in range(1, 20)], "Mapa: 19 departamentos con código INE 01-19, sin repetir")
    ok(set(cods) == {d["codigo_depto"] for d in A["departamentos"]} - {"00"}, "Mapa: los códigos del mapa = los del panel")
    R = 6371007.2
    def area_km2(r):
        s_ = sum(math.radians(x2 - x1) * (2 + math.sin(math.radians(y1)) + math.sin(math.radians(y2)))
                 for (x1, y1), (x2, y2) in zip(r, r[1:]))
        return s_ * R * R / 2 / 1e6
    sup = pob.set_index("codigo_depto").area_km2
    difs = {}
    for f in G["features"]:
        r = f["geometry"]["coordinates"][0]
        # Sentido horario = área plana (fórmula del cordón, lon/lat) negativa.
        plana = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(r, r[1:])) / 2
        ok(r[0] == r[-1] and plana < 0, f"Mapa {f['properties']['departamento']}: anillo cerrado y en sentido horario")
        difs[f["properties"]["codigo_depto"]] = (abs(area_km2(r)) / sup[f["properties"]["codigo_depto"]] - 1) * 100
    peor = max(difs, key=lambda k: abs(difs[k]))
    ok(max(abs(v_) for v_ in difs.values()) < 3.5,
       f"Mapa: área de cada polígono vs superficie del Censo 2023 dentro de ±3,5 % (peor: {peor}, {difs[peor]:+.2f} %)")
    ok(abs(A["meta"]["geo"]["dif_area_max_pct"] - abs(difs[peor])) < 1e-6,
       f"Mapa: la diferencia máxima de área que muestra la página ({A['meta']['geo']['dif_area_max_pct']:.2f} %) = recálculo")

    # --- Censo 2023 en el mapa (agregados de los microdatos; el recálculo completo desde los microdatos
    #     está en scripts/verificar_censo_microdatos.py). Acá: totales del país vs tabulado publicado del INE.
    dep_c = [d for d in A["departamentos"] if d["codigo_depto"] != "00"]
    tot_c = next(d for d in A["departamentos"] if d["codigo_depto"] == "00")
    pub = T[(T.area == "Total") & (T.categoria_vivienda == "Total")].set_index("tenencia").hogares
    hog_dep = sum(d["censo"]["hogares"] for d in dep_c)
    inq_dep = sum(d["censo"]["hogares"] * d["censo"]["pct_tenencia"]["inquilino"] / 100 for d in dep_c)
    pro_dep = sum(d["censo"]["hogares"] * d["censo"]["pct_tenencia"]["propietario"] / 100 for d in dep_c)
    ok(abs(hog_dep - pub["Total"]) <= 19 and abs(inq_dep - pub["Inquilino o arrendatario"]) < 20
       and abs(pro_dep - pub["Propietario"]) < 20,
       f"Censo web: suma de los 19 deptos = tabulado INE (hogares {hog_dep:,} vs {pub['Total']:,.0f}; inquilinos "
       f"{inq_dep:,.0f} vs {pub['Inquilino o arrendatario']:,.0f}; propietarios {pro_dep:,.0f} vs {pub['Propietario']:,.0f}; redondeo)")
    ok(all(abs(sum(d["censo"]["pct_tenencia"].values()) - 100) < 1e-9 for d in A["departamentos"]),
       "Censo web: en cada departamento las tenencias suman 100 %")
    desoc_dep = sum(sum(d["censo"]["desocupadas"].values()) for d in dep_c)
    ok(sum(d["censo"]["viviendas"] for d in dep_c) == tot_c["censo"]["viviendas"] == 1_646_618 and desoc_dep == 315_114,
       "Censo web: viviendas particulares 1.646.618 y desocupadas 315.114 = documento de microdatos del INE (Cuadro 3)")
    ok(all(abs(d["pct_desocupadas"] - sum(d["censo"]["desocupadas"].values()) / d["censo"]["viviendas"] * 100) < 1e-9
           and abs(d["pct_inquilinos"] - d["censo"]["pct_tenencia"]["inquilino"]) < 1e-12 for d in A["departamentos"]),
       "Censo web: porcentajes del mapa = recálculo desde los conteos")

print("\nG) Canasta")
cba_t = leer("canasta_basica_ine.csv", ["fecha"])
c17 = cba_t[(cba_t.metodologia == 2017) & (cba_t.canasta == "cba")].pivot(index="fecha", columns="region", values="valor")
# --- relectura independiente de la planilla (xlrd), todas las celdas de las dos metodologías
for met, archivo, ncols in (("2017", "INE_CBA_LP_LI_percapita_metodologia2017_desde2016.xls", 12),
                            ("2006", "INE_CBA_LP_LI_percapita_metodologia2006_2001-2025.xls", 12)):
    sh = xlrd.open_workbook(ruta("03_Canasta_Super_SIPC", archivo)).sheet_by_index(0)
    lim = cba_t[cba_t.metodologia == int(met)]
    cols = sorted({(r_, c_) for r_, c_ in zip(lim.region, lim.canasta)})
    n_cel, dif = 0, 0.0
    # mapa columna -> (región, canasta) igual al del script de limpieza, leído del encabezado con xlrd
    fila_reg, fila_can = (3, 4) if met == "2017" else (4, 5)
    reg_act, mapa = None, {}
    for j in range(1, ncols):
        rv = str(sh.cell_value(fila_reg, j)).strip()
        if rv:
            reg_act = {"Interior Urbano": "Interior urbano", "Interior Rural": "Interior rural"}.get(rv, rv)
        cv = str(sh.cell_value(fila_can, j)).strip()
        if not cv:
            continue
        sub = str(sh.cell_value(fila_can + 1, j)).strip() if met == "2017" else ""
        base_ = cv.split(" ")[0].lower()
        mapa[j] = (reg_act, base_ + ("_" + sub.replace(" ", "_") if sub else ""))
    piv = lim.pivot_table(index="fecha", columns=["region", "canasta"], values="valor", dropna=False)
    for i in range(sh.nrows):
        if sh.cell_type(i, 0) != xlrd.XL_CELL_DATE:
            continue
        f = pd.Timestamp(xlrd.xldate_as_datetime(sh.cell_value(i, 0), 0))
        for j, k in mapa.items():
            v = sh.cell_value(i, j)
            lv = piv.loc[f, k]
            if str(v).strip() == "..":
                dif = max(dif, 0 if pd.isna(lv) else float("inf"))
            else:
                dif = max(dif, abs(float(v) - lv))
            n_cel += 1
    ok(n_cel == len(lim) and dif < 1e-9 and set(mapa.values()) == set(cols),
       f"CBA metodología {met}: relectura con xlrd = tabla limpia ({n_cel} celdas, dif. máx. {dif:.1e})")
ok(len(c17) == 130 and meses_continuos(c17.index) and str(c17.index[0].date()) == "2016-01-01",
   f"CBA 2017: {len(c17)} meses continuos desde ene-2016 hasta {c17.index[-1]:%Y-%m}")
# --- A) metodología 2017 del INE: valores de mayo 2017 ($3.369 Montevideo, $2.904 Interior, redondeados)
ok(round(c17.loc["2017-05-01", "Montevideo"]) == 3369 and round(c17.loc["2017-05-01", "Interior"]) == 2904,
   "CBA mayo 2017 = $3.369 (Montevideo) y $2.904 (Interior), metodología 2017 del INE")
# --- A) informe de pobreza 1er semestre 2026, Cuadro 3 (60 valores). El informe rotula por mes de encuesta:
# cada fila coincide con la planilla del MES ANTERIOR (mes de los precios). Se controla que coincidan así y no
# en el mismo mes.
import html as _html
t_ = open(ruta("03_Canasta_Super_SIPC", "documentos", "INE_informe_pobreza_primer_semestre_2026.html"), encoding="utf-8", errors="replace").read()
t_ = re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>|<style.*?</style>", "", t_, flags=re.S))))
seg = t_[t_.find("Cuadro 3:"):][:1500]
c17t = cba_t[cba_t.metodologia == 2017].pivot_table(index="fecha", columns=["region", "canasta"], values="valor")
orden = [(r_, k_) for r_ in ("Montevideo", "Interior") for k_ in ("cba", "cbna_inquilinos", "cbna_no_inquilinos", "cbt_inquilinos", "cbt_no_inquilinos")]
d_ant, d_mismo, n_inf = 0.0, 0.0, 0
for k_, mn in enumerate(["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio"]):
    mm = re.search(mn + r" ((?:[\d.]+ ){10})", seg)
    if not mm:
        continue
    vals = [int(z.replace(".", "")) for z in mm.group(1).split()]
    f_ = pd.Timestamp(2026, k_ + 1, 1)
    d_ant = max(d_ant, max(abs(v - c17t.loc[f_ - pd.DateOffset(months=1), o]) for v, o in zip(vals, orden)))
    d_mismo = max(d_mismo, max(abs(v - c17t.loc[f_, o]) for v, o in zip(vals, orden)))
    n_inf += 10
ok(n_inf == 60 and d_ant <= 0.5 and d_mismo > 5,
   f"Informe de pobreza 1er sem. 2026, Cuadro 3: 60 valores = planilla del mes anterior (dif. máx. {d_ant:.2f}; mismo mes: {d_mismo:.0f})")
# --- B) recálculo independiente: valor de mayo 2017 × índices de clase del IPC (ponderadores del Cuadro 4.1)
CUADRO_41 = [("0111", "0111", 12.417, 12.576), ("0111", "0111", 5.639, 6.152), ("0112", "0112", 20.290, 21.753),
             ("0112", "0112", 5.387, 4.279), ("0113", "0113", 1.154, 0.813), ("0114", "0114", 9.649, 9.294),
             ("0114", "0114", 1.699, 1.726), ("0116", "0116", 3.662, 3.830), ("0117", "0117", 5.590, 5.806),
             ("0117", "0117", 2.739, 2.990), ("0117", "0117", 0.427, 0.577), ("0118", "0118", 2.420, 2.719),
             ("0119", "0119", 0.410, 0.488), ("0115", "0115", 2.333, 2.628), ("0121", "012", 2.612, 3.926),
             ("0119", "0119", 2.817, 1.626), ("0122", "012", 8.472, 6.366), ("021", "021", 1.986, 1.205),
             ("1111", "1111", 10.296, 11.247)]
ok(abs(sum(w[2] for w in CUADRO_41) - 100) < 0.01 and abs(sum(w[3] for w in CUADRO_41) - 100) < 0.01,
   "CBA: los 19 ponderadores del Cuadro 4.1 suman 100 (Montevideo e Interior)")
corte = pd.Timestamp("2022-10-01")
def clase(c10, c22):
    a_ = p10[p10.codigo == c10].drop_duplicates("fecha").set_index("fecha").indice.sort_index()
    b_ = p22[p22.codigo == c22].drop_duplicates("fecha").set_index("fecha").indice.sort_index()
    a_ = a_[a_.index <= corte]
    return pd.concat([a_, b_[b_.index > corte] * a_[corte] / 100])
b17 = pd.Timestamp("2017-05-01")
for reg_, j_, v0 in (("Montevideo", 2, 3369), ("Interior", 3, 2904)):
    rc = v0 * sum(w[j_] / 100 * clase(w[0], w[1]) / clase(w[0], w[1])[b17] for w in CUADRO_41)
    d_ = (rc.reindex(c17.index) / c17[reg_] - 1) * 100
    vi, vr = c17[reg_].pct_change(), rc.reindex(c17.index).pct_change()
    err = {L: (vi - vr.shift(L)).abs().mean() * 100 for L in (-1, 0, 1)}
    ok(d_.notna().all() and d_.abs().max() < 1.0 and min(err, key=err.get) == 0,
       f"CBA {reg_}: reconstrucción aproximada con índices de clase del IPC (no exacta) dentro de ±1 % en {d_.notna().sum()} meses "
       f"(máx. {d_.abs().max():.2f} %); los meses coinciden con los del IPC (error var. mensual {err[0]:.2f} pp vs {err[-1]:.2f}/{err[1]:.2f})")
# --- C) las dos metodologías (no se unen) crecen parecido en el período común
c06 = cba_t[(cba_t.metodologia == 2006) & (cba_t.canasta == "cba") & (cba_t.region == "Montevideo")].set_index("fecha").valor
g06, g17 = c06["2025-04-01"] / c06["2016-01-01"], c17.loc["2025-04-01", "Montevideo"] / c17.loc["2016-01-01", "Montevideo"]
ok(abs(g06 / g17 - 1) < 0.01, f"CBA Montevideo ene-2016 a abr-2025: metodología 2006 ×{g06:.3f} vs 2017 ×{g17:.3f} (dentro de 1 %)")
# --- A) IPC de alimentos: informe técnico del IPC de octubre 2026 (Alimentos +1,05 %, Carne +1,73 % en el mes)
d01 = div[div.division == "01"].set_index("fecha").indice
carne = p22[p22.codigo == "0112"].drop_duplicates("fecha").set_index("fecha").indice
ok(round((d01["2026-10-01"] / d01["2026-09-01"] - 1) * 100, 2) == 1.05 and round((carne["2026-10-01"] / carne["2026-09-01"] - 1) * 100, 2) == 1.73,
   "IPC oct-2026: Alimentos +1,05 % y Carne +1,73 % en el mes = informe técnico del INE")

ruta_c = os.path.join(RAIZ, "web", "public", "data", "canasta.json")
if not os.path.exists(ruta_c):
    ok(False, "falta canasta.json (correr scripts/exportar_web.py)")
else:
    C = json.load(open(ruta_c, encoding="utf-8"))
    cc = C["cifras"]["cba"]
    f_u = pd.Timestamp(cc["ultimo_mes"] + "-01")
    sm_ = smn.sort_values("fecha_vigencia").set_index("fecha_vigencia").importe_pesos_uy
    smv = lambda f: float(sm_[sm_.index <= f].iloc[-1])
    H_ = cc["horas_mes_supuesto"]
    for k_, reg_ in (("mvd", "Montevideo"), ("int", "Interior")):
        v_ = c17.loc[f_u, reg_]
        rec = {"cba": v_, "pct_smn": v_ / smv(f_u) * 100, "horas_smn": v_ / (smv(f_u) / H_),
               "var12_pct": (v_ / c17.loc[f_u - pd.DateOffset(months=12), reg_] - 1) * 100}
        w12 = c17.loc[f_u - pd.DateOffset(months=11):f_u, reg_]
        w0 = c17[c17.index.year == cc["anio_base"]][reg_]
        s12 = pd.Series([smv(f) for f in w12.index], index=w12.index)
        s0 = pd.Series([smv(f) for f in w0.index], index=w0.index)
        rec["pct_smn_reciente"] = w12.mean() / s12.mean() * 100
        rec["pct_smn_base"] = w0.mean() / s0.mean() * 100
        # Conclusión (7b): canasta 2020 y horas promedio, misma fórmula (cociente de promedios) desde los originales
        w2 = c17[c17.index.year == cc["anio_2"]][reg_]
        s2 = pd.Series([smv(f) for f in w2.index], index=w2.index)
        rec["pct_smn_2020"] = w2.mean() / s2.mean() * 100
        rec["horas_smn_reciente"] = w12.mean() / s12.mean() * H_
        rec["horas_smn_base"] = w0.mean() / s0.mean() * H_
        rec["horas_smn_2020"] = w2.mean() / s2.mean() * H_
        rec["cba_real_var_pct"] = ((w12 / I.reindex(w12.index)).mean() / (w0 / I.reindex(w0.index)).mean() - 1) * 100
        dif = max(abs(rec[x] - cc[k_][x]) for x in rec)
        ok(dif < 1e-6, f"Canasta web {reg_} {cc['ultimo_mes']}: ${v_:.0f}, {rec['pct_smn']:.1f} % del SMN, {rec['horas_smn']:.1f} h = recálculo (dif. {dif:.1e})")
    ok(cc["smn"] == smv(f_u) == 25383, f"Canasta web: salario mínimo de {cc['ultimo_mes']} = $25.383 (Decreto 319/025)")
    serie_ok = all(abs(r_["mvd"] - c17.loc[pd.Timestamp(r_["mes"] + "-01"), "Montevideo"]) < 1e-5 and
                   abs(r_["int"] - c17.loc[pd.Timestamp(r_["mes"] + "-01"), "Interior"]) < 1e-5 and r_["smn"] == smv(pd.Timestamp(r_["mes"] + "-01"))
                   for r_ in C["cba"])
    ok(serie_ok and len(C["cba"]) == len(c17), f"Canasta web: serie de {len(C['cba'])} meses = planilla del INE y salario mínimo vigente")
    # Poder de compra en comida: recálculo desde IPC por división, IPC general y salario real del capítulo 01
    al_r = (d01 / I).dropna()
    sr_ = ims.set_index("fecha").sr_web     # (R se reutiliza como radio terrestre en la sección del mapa)
    mm_ = al_r.index[al_r.index.isin(sr_.dropna().index)]
    fu = mm_[-1]
    u12 = mm_[(mm_ > fu - pd.DateOffset(months=12))]
    dmax = 0.0
    for a_, x_ in C["cifras"]["ipc"]["comparaciones"].items():
        ya_ = mm_[mm_.year == int(a_)]
        ra, rs = al_r[u12].mean() / al_r[ya_].mean(), sr_[u12].mean() / sr_[ya_].mean()
        dmax = max(dmax, abs((ra - 1) * 100 - x_["alimentos_real_var_pct"]), abs((rs - 1) * 100 - x_["salario_real_var_pct"]),
                   abs((rs / ra - 1) * 100 - x_["poder_compra_var_pct"]))
    pc = C["cifras"]["ipc"]["comparaciones"]
    ok(dmax < 1e-6 and C["cifras"]["ipc"]["ultimo_mes"] == f"{fu:%Y-%m}",
       f"Canasta web: comida real y poder de compra vs {', '.join(pc)} = recálculo (2011: comida real {pc['2011']['alimentos_real_var_pct']:+.2f} %, "
       f"poder de compra {pc['2011']['poder_compra_var_pct']:+.2f} %)")
    D_ = C["cifras"]["doc"]
    ok(D_["fuera_del_hogar"] == {"Montevideo": CUADRO_41[-1][2], "Interior": CUADRO_41[-1][3]}
       and D_["alcohol"] == {"Montevideo": CUADRO_41[-2][2], "Interior": CUADRO_41[-2][3]} and D_["kcal_dia"] == 2217,
       "Canasta web: ponderadores citados (comidas fuera del hogar, alcohol) y 2.217 kcal = metodología 2017")

# ---- Afirmaciones de texto con cifra, agregadas tras la auditoría independiente (2/12/2026)
print("\nAfirmaciones de texto (auditoría independiente)")
_j = lambda n: json.load(open(ruta("web", "public", "data", n), encoding="utf-8"))
if all(os.path.exists(ruta("web", "public", "data", n)) for n in ("nafta.json", "alquiler.json", "canasta.json")):
    N7, A7, C7 = _j("nafta.json"), _j("alquiler.json"), _j("canasta.json")
    cota = lambda v, d=1: math.floor(abs(v) * 10 ** d + 1) / 10 ** d      # misma regla que menosDe() en formato.ts
    oms = [x["cifras"]["ajustes"]["ims_var_media_otros_max"] for x in (N7,)] + \
          [x["cifras"]["ipc"]["ajustes"]["ims_var_media_otros_max"] for x in (A7, C7)]
    ok(len(set(oms)) == 1 and oms[0] < cota(oms[0]) == 0.5,
       f"«menos de 0,5 %» en los demás meses (notas de saltos de los caps. 02-04): máximo real {oms[0]:.4f} %")
    da = A7["meta"]["geo"]["dif_area_max_pct"]
    ok(da < cota(da, 0) == 3, f"Mapa: «difiere menos de 3 %» de la superficie del Censo (máximo {da:.2f} %)")
    # Nota web del INE «Censo 2023: Viviendas desocupadas» (consultada el 2/12/2026): cuenta también las colectivas,
    # así que sus porcentajes deben ser mayores que los de la página (solo particulares) en todos los que publica.
    NOTA_INE = {"Montevideo": 9.6, "Maldonado": 45.2, "Rocha": 42.1, "Lavalleja": 28.4, "Treinta y Tres": 26.7,
                "Colonia": 24.0, "Salto": 13.9, "Paysandú": 16.2}
    pag = {d["departamento"]: d["pct_desocupadas"] for d in A7["departamentos"]}
    ok(A7["meta"]["nota_desocupadas"]["titulo"] == "Censo 2023: Viviendas desocupadas" and all(NOTA_INE[k] > pag[k] for k in NOTA_INE),
       "Metodología: la nota del INE da % de desocupadas mayores que la página en los 8 departamentos que publica "
       f"(dif. {min(NOTA_INE[k] - pag[k] for k in NOTA_INE):.1f} a {max(NOTA_INE[k] - pag[k] for k in NOTA_INE):.1f} puntos)")
    P7 = pd.DataFrame(A7["panel"])
    subas = {s: (g.sort_values("mes").precio.diff().dropna() > 0) for s, g in P7.groupby("serie")}
    ok(all(v.mean() >= 0.95 for v in subas.values()),
       "Panel: «el alquiler promedio sube casi todos los meses» (" +
       "; ".join(f"{s}: sube en {int(v.sum())} de {len(v)}" for s, v in subas.items()) + ")")
    I7 = pd.DataFrame(A7["ipc"]); I7["a"] = I7.mes.str[:4].astype(int)
    anual = I7[I7.a.between(2011, 2025)].groupby("a").alquiler_real.mean()
    pico = A7["cifras"]["ipc"]["anio_pico_alquiler_real"]
    vent = I7[(I7.mes >= "2025-11") & (I7.mes <= "2026-10")].alquiler_real.mean()
    ok(anual.idxmax() == pico and (anual[anual.index > pico] < anual[pico]).all() and vent < anual[pico],
       f"Alquiler real: máximo en {pico} y «desde entonces por debajo de ese máximo» (todos los años siguientes y los últimos 12 meses)")
    cn = N7["cifras"]
    ok(cn["contraste_ipc"]["desde"] < N7["meta"]["ipc_base_actual"] < cn["contraste_ipc"]["hasta"]
       and cn["precio_fijo_mas_largo"]["hasta"][:7] < cn["contraste_ipc"]["desde"],
       f"Nafta: el contraste con el IPC cruza la base {N7['meta']['ipc_base_actual']} (precio medio publicado antes, proyectado después) "
       f"y el tramo sin cambios citado ({cn['precio_fijo_mas_largo']['dias']} días) es anterior a {cn['contraste_ipc']['desde'][:4]}")

# ------------------------------------------------------------------ 05 Conclusión (7b)
print("\n== Conclusión: «¿Cuánto te alcanza hoy?» ==")
_s = smn.sort_values("fecha_vigencia").set_index("fecha_vigencia").importe_pesos_uy
_m20 = [float(_s[_s.index <= pd.Timestamp(f"2020-{m:02d}-01")].iloc[-1]) for m in range(1, 13)]
ok(_m20 == [16300.0] * 12 and float(_s[pd.Timestamp("2021-01-01")]) == 17930 and float(_s[pd.Timestamp("2019-07-01")]) == 15650,
   "SMN 2020: un solo tramo, $16.300 los 12 meses (Decreto 156/019, art. 2, IMPO); siguiente: $17.930 desde 1/1/2021 (Decreto 360/020)")
ruta_k = ruta("web", "public", "data", "conclusion.json")
if not os.path.exists(ruta_k):
    ok(False, "falta conclusion.json (correr scripts/exportar_web.py)")
else:
    K = _j("conclusion.json")
    fuentes_k = {n: _j(n) for n in ("salario_real.json", "nafta.json", "alquiler.json", "canasta.json")}
    def _clave(d, r):
        for p in r.split("."):
            d = d[p]
        return d
    ids = [f["id"] for f in K["filas"]]
    ok(ids == ["salario_real", "smn_real", "litros_smn", "nafta_poder", "alquiler_poder", "alquiler_garantia",
               "canasta_horas", "alimentos_poder"], f"Conclusión: 8 filas en el orden acordado ({', '.join(ids)})")
    ok(all((fu["cifras"].get("ventana_reciente") or fu["cifras"]["ipc"]["ventana_reciente"]) == K["ventana_reciente"]
           for fu in fuentes_k.values()) and K["ventana_reciente"] == {"desde": "2025-11", "hasta": "2026-10"},
       "Conclusión: «hoy» = nov-2025 a oct-2026 en los cuatro capítulos")
    errores = []
    for f in K["filas"]:
        if f["hoy"]:
            h = f["hoy"]
            v = float(_clave(fuentes_k[h["fuente"]], h["clave"])) * (100 if h["unidad"] == "fraccion_pct" else 1)
            if abs(v - h["valor"]) > 1e-9:
                errores.append(f"{f['id']} hoy")
        for i, c in enumerate(f["comp"]):
            if c is None:
                continue
            d = fuentes_k[c["fuente"]]
            v = (float(_clave(d, c["clave"])) if "clave" in c else (_clave(d, c["nuevo"]) / _clave(d, c["viejo"]) - 1) * 100)
            anio_ok = (str(c["anio"]) in c["clave"]) if "clave" in c else c["anio"] == (_clave(d, "cifras.cba.anio_base") if i == 0
                                                                                      else _clave(d, "cifras.cba.anio_2"))
            mejora = v * f["sentido"] > 0
            if abs(v - c["var_pct"]) > 1e-9 or not anio_ok or c["mejora"] != mejora or c["color"] != ("verde" if mejora else "rojo") \
                    or c["anio"] not in ((2010, 2011, 2016) if i == 0 else (2020,)):
                errores.append(f"{f['id']} {c['anio']}")
    ok(not errores, "Conclusión: cada cifra = su clave del JSON del capítulo; cada flecha verde solo si mejora el poder de compra "
                    "(salario y litros suben, horas bajan), roja si empeora" + (f" — FALLAN: {errores}" if errores else ""))
    vacias = [f["id"] for f in K["filas"] if any(c is None for c in f["comp"])]
    ok(vacias == ["alquiler_garantia"], "Conclusión: «—» solo en alquiler con garantía (panel desde nov-2019; series cerrada y abierta no se unen)")
    # Titular: cada rubro en la parte «más» o «menos» según su signo, en cada una de las dos oraciones
    t1, t2 = K["titular"].split(" Frente a 2020, ")
    rub = [f for f in K["filas"] if f.get("rubro")]
    def _en_menos(oracion, r):
        return r in oracion.split("menos en")[1] if "menos en" in oracion else False
    tit_ok = all(_en_menos(o, f["rubro"]) == (not f["comp"][i]["mejora"]) and f["rubro"] in o
                 for i, o in ((0, t1), (1, t2)) for f in rub)
    algo_ok = ("algo menos" not in K["titular"]) or all(abs(f["comp"][1]["var_pct"]) < K["meta"]["umbral_algo_pct"]
                                                        for f in rub if not f["comp"][1]["mejora"])
    ok(tit_ok and algo_ok, f"Conclusión: titular coherente con los signos («algo» solo si |var| < {K['meta']['umbral_algo_pct']} %): {K['titular']}")
    cm = C["cifras"]["cba"]
    ok(round(cm["mvd"]["pct_smn_2020"], 2) == 28.12 and round(cm["mvd"]["horas_smn_2020"], 1) == 53.4
       and round(cm["int"]["pct_smn_2020"], 2) == 24.18 and round(cm["int"]["horas_smn_2020"], 1) == 45.9
       and round(cm["mvd"]["horas_smn_reciente"], 1) == 51.9,
       "Canasta 2020 (valor fijado tras recálculo independiente): Montevideo 28,12 % del SMN = 53,4 h; Interior 24,18 % = 45,9 h; hoy Mvd 51,9 h")

# ------------------------------------------------------------------ 7e: selector de año, Montevideo e Interior
print("\n== Fase 7e: selector de año, Montevideo e Interior ==")
if os.path.exists(ruta_k):
    S7, N7e, A7e, C7e = (_j(n) for n in ("salario_real.json", "nafta.json", "alquiler.json", "canasta.json"))
    K7 = _j("conclusion.json")

    def _prom(filas, a, f):
        """Promedio simple de un año con 12 meses (camino propio: listas de Python, sin pandas)."""
        xs = [f(r) for r in filas if r["mes"].startswith(f"{a}-")]
        return sum(xs) / 12 if len(xs) == 12 and all(x is not None for x in xs) else None

    def _ventana(filas, v):
        xs = [r for r in filas if v["desde"] <= r["mes"] <= v["hasta"]]
        assert len(xs) == 12
        return xs

    def _rel(a, b):
        return abs(a / b - 1)

    # 1) Cada variación del selector, recalculada desde las series mensuales del JSON para todos los años
    sr, nf, aq, al = S7["series"], N7e["series"], A7e["ipc"], C7e["ipc"]
    w_sr, w_nf = _ventana(sr, S7["cifras"]["ventana_reciente"]), _ventana(nf, N7e["cifras"]["ventana_reciente"])
    w_aq, w_al = _ventana(aq, A7e["cifras"]["ipc"]["ventana_reciente"]), _ventana(al, C7e["cifras"]["ipc"]["ventana_reciente"])
    def _m(xs, f):
        return sum(f(r) for r in xs) / len(xs)
    def _poder(w, filas, a, kp):
        b_s, b_p = _prom(filas, a, lambda r: r["salario_real"]), _prom(filas, a, lambda r: r[kp])
        return None if b_s is None or b_p is None else ((_m(w, lambda r: r["salario_real"]) / b_s) / (_m(w, lambda r: r[kp]) / b_p) - 1) * 100
    cba = C7e["cba"]
    w_cb = _ventana(cba, C7e["cifras"]["cba"]["ventana_reciente"])
    h12 = _m(w_cb, lambda r: r["mvd"]) / _m(w_cb, lambda r: r["smn"]) * C7e["cifras"]["cba"]["horas_mes_supuesto"]
    def _horas(a):
        b_c, b_s = _prom(cba, a, lambda r: r["mvd"]), _prom(cba, a, lambda r: r["smn"])
        return None if b_c is None else (h12 / (b_c / b_s * C7e["cifras"]["cba"]["horas_mes_supuesto"]) - 1) * 100
    nafta_desde = int(N7e["cifras"]["contraste_ipc"]["desde"][:4])
    recalc = {
        "salario_real": lambda a: (None if _prom(sr, a, lambda r: r["salario_real"]) is None else
                                   (_m(w_sr, lambda r: r["salario_real"]) / _prom(sr, a, lambda r: r["salario_real"]) - 1) * 100),
        "smn_real": lambda a: (None if _prom(sr, a, lambda r: r["smn_real"]) is None else
                               (_m(w_sr, lambda r: r["smn_real"]) / _prom(sr, a, lambda r: r["smn_real"]) - 1) * 100),
        "nafta_poder": lambda a: _poder(w_nf, nf, a, "precio_real") if a >= nafta_desde else None,
        "alquiler_poder": lambda a: _poder(w_aq, aq, a, "alquiler_real"),
        "canasta_horas": _horas,
        "alimentos_poder": lambda a: _poder(w_al, al, a, "alimentos_real"),
    }
    sel = K7["selector"]
    ok([i["id"] for i in sel["indicadores"]] == list(recalc), "Selector: seis indicadores (salario real, SMN real, nafta, alquiler, canasta en horas, comida)")
    errores, n_val, dif_max = [], 0, 0.0
    for ind in sel["indicadores"]:
        for a in sel["anios"]:
            r = recalc[ind["id"]](a)
            v = ind["var_pct"].get(str(a))
            if (r is None) != (v is None):
                errores.append(f"{ind['id']} {a}: JSON {v} / recálculo {r}")
            elif r is not None:
                n_val += 1
                dif_max = max(dif_max, abs(r - v))
                if abs(r - v) > 1e-4 or ind["mejora"][str(a)] != (v * next(f["sentido"] for f in K7["filas"] if f["id"] == ind["id"]) > 0):
                    errores.append(f"{ind['id']} {a}")
    ok(not errores, f"Selector: {n_val} variaciones recalculadas desde las series mensuales (otro camino), dif. máx. {dif_max:.1e} pp; "
                    "«—» exactamente donde falta un año completo" + (f" — FALLAN: {errores[:5]}" if errores else ""))
    # 2) En 2010 y 2020 (y 2011/2016 donde la tabla compara con esos años) el selector da lo mismo que la tabla auditada
    errores = []
    for ind in sel["indicadores"]:
        fila = next(f for f in K7["filas"] if f["id"] == ind["id"])
        for c in fila["comp"]:
            if c is not None and abs(ind["var_pct"][str(c["anio"])] - c["var_pct"]) > 1e-9:
                errores.append(f"{ind['id']} {c['anio']}")
    ok(not errores and sel["atajos"] == [2010, 2020] and sel["inicial"] == 2010,
       "Selector = tabla auditada en 2010 y 2020 (y en 2011 y 2016, primeros años de alquiler, comida y canasta)"
       + (f" — FALLAN: {errores}" if errores else ""))
    _v = {i["id"]: i["var_pct"] for i in sel["indicadores"]}
    ok("2010" not in _v["alquiler_poder"] and "2010" not in _v["alimentos_poder"] and "2010" not in _v["canasta_horas"]
       and "2009" not in _v["nafta_poder"] and "2010" in _v["nafta_poder"],
       f"Selector: alquiler y comida desde 2011, canasta desde 2016, nafta desde {nafta_desde} (contraste con el IPC); antes, «—»")
    ok(abs(sel["indicadores"][4]["valor_anio"]["2016"] - C7e["cifras"]["cba"]["mvd"]["horas_smn_base"]) < 1e-9
       and abs(sel["indicadores"][4]["valor_anio"]["2020"] - C7e["cifras"]["cba"]["mvd"]["horas_smn_2020"]) < 1e-9,
       "Selector: horas de la canasta en 2016 y 2020 = las auditadas (56,1 h y 53,4 h)")

    # 4) Montevideo e Interior: canasta (último mes) y alquiler (rango de los otros 18 departamentos), desde las tablas limpias
    cb_l = leer("canasta_basica_ine.csv", ["fecha"])
    cb_l = cb_l[(cb_l.metodologia == 2017) & (cb_l.canasta == "cba")]
    f_u = cb_l.fecha.max()
    v_m = float(cb_l[(cb_l.fecha == f_u) & (cb_l.region == "Montevideo")].valor.iloc[0])
    v_i = float(cb_l[(cb_l.fecha == f_u) & (cb_l.region == "Interior")].valor.iloc[0])
    cc7 = C7e["cifras"]["cba"]
    ok(f_u.strftime("%Y-%m") == cc7["ultimo_mes"] and abs((v_i / v_m - 1) * 100 - cc7["int_vs_mvd_pct"]) < 1e-9
       and round(cc7["int_vs_mvd_pct"], 1) == -14.1,
       f"Canasta: Interior {(v_i / v_m - 1) * 100:+.1f} % frente a Montevideo en {cc7['ultimo_mes']} (${v_i:,.0f} vs ${v_m:,.0f}; tabla limpia del INE)")
    pa = A7e["cifras"]["panel"]
    u_l = alq[(alq.serie == "abierta") & (alq.fecha == alq[alq.serie == "abierta"].fecha.max())]
    u_l = u_l[~u_l.codigo_depto.isin(["00", "01"])]
    lo_l, hi_l = u_l.loc[u_l.precio_promedio.idxmin()], u_l.loc[u_l.precio_promedio.idxmax()]
    it = pa["interior"]
    ok(len(u_l) == 18 == it["n_deptos"] and (lo_l.departamento, float(lo_l.precio_promedio)) == (it["min"]["departamento"], it["min"]["precio"])
       and (hi_l.departamento, float(hi_l.precio_promedio)) == (it["max"]["departamento"], it["max"]["precio"]),
       f"Alquiler fuera de Montevideo ({pa['ultimo_mes']}): de ${it['min']['precio']:,.0f} ({it['min']['departamento']}) "
       f"a ${it['max']['precio']:,.0f} ({it['max']['departamento']}), tabla limpia del INE")
    # 5) Calculadora de canasta con sus valores por defecto (7f: 4 personas, Interior, 190 h, salario mínimo vigente)
    ts_c = open(ruta("web", "src", "canasta.ts"), encoding="utf-8").read()
    n_def = int(re.search(r"PERSONAS_DEFECTO = (\d+)", ts_c).group(1))
    r_def = re.search(r'REGION_DEFECTO = "(\w+)"', ts_c).group(1)
    _sv = smn.sort_values("fecha_vigencia")
    smn_u = float(_sv[_sv.fecha_vigencia <= f_u].importe_pesos_uy.iloc[-1])
    desde_u = _sv[_sv.fecha_vigencia <= f_u].fecha_vigencia.iloc[-1].strftime("%Y-%m")
    hh = cc7["horas_mes_supuesto"]
    canasta_l = n_def * v_i
    web = n_def * cc7["int"]["cba"]
    ok(n_def == 4 and r_def == "int" and smn_u == cc7["smn"] and desde_u == cc7["smn_desde"] == S7["cifras"]["smn_vigente"]["desde"]
       and abs(canasta_l - web) < 1e-6,
       f"Calculadora de canasta por defecto ({n_def} personas, Interior, {hh} h, SMN ${smn_u:,.0f} desde {desde_u}): "
       f"${canasta_l:,.0f} = {canasta_l / smn_u * 100:.1f} % del sueldo, {canasta_l / (smn_u / hh):.0f} h, cubre {smn_u / canasta_l:.1f} veces")
    # 5) Supuesto de horas: 190 h por mes = 44 h semanales × 52 semanas ÷ 12, redondeado
    ok(C7e["cifras"]["cba"]["horas_mes_supuesto"] == N7e["cifras"]["horas_mes_supuesto"] == int(44 * 52 / 12) == 190,
       f"Supuesto de 190 horas por mes en nafta y canasta: 44 h semanales × 52 ÷ 12 = {44 * 52 / 12:.1f}, sin decimales")

print()
if FALLAS:
    print(f"FALLARON {len(FALLAS)} chequeos.")
    sys.exit(1)
print("Todos los chequeos pasan.")
