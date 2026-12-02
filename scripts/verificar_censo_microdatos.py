#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verificación independiente de scripts/censo_microdatos.py (segundo camino).

Uso:
  python scripts/verificar_censo_microdatos.py

No usa pandas ni reutiliza código de censo_microdatos.py: recorre los microdatos fila por fila con
el módulo csv de la biblioteca estándar, suma los ponderadores con math.fsum y compara:
  1) contra las tablas agregadas que produjo censo_microdatos.py (10_datos_limpios/);
  2) contra valores publicados por el INE:
     - Tabulado de hogares, Cuadro 1 (hogares particulares por tenencia, Total País), leído con openpyxl;
     - Tabulado de población por departamento (06_Censo_2023), contra la población ponderada;
     - Documento de uso de microdatos (nov-2026), Cuadro 3: viviendas por condición de ocupación.
Sale con código 1 si algo no coincide.
"""
import csv
import io
import math
import os
import subprocess
import sys
from collections import defaultdict

import openpyxl

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETA = os.path.join(RAIZ, "06_Censo_2023", "microdatos")
TAR = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "tar.exe")
fallas = []


def ok(cond, texto):
    print(("  OK    " if cond else "  FALLA ") + texto)
    if not cond:
        fallas.append(texto)


def filas(rar):
    p = subprocess.Popen([TAR, "-xOf", os.path.join(CARPETA, rar)], stdout=subprocess.PIPE)
    lector = csv.reader(io.TextIOWrapper(p.stdout, encoding="latin-1", newline=""))
    cab = next(lector)
    yield {n: i for i, n in enumerate(cab)}
    yield from lector
    p.wait()


# ---------------------------------------------------------------- recálculo desde los microdatos
print("Recorriendo personas (puede tardar 1-2 minutos)...")
it = filas("personas_ext_11_2026.rar")
c = next(it)
iD, iU, iP, iT, iW = c["DEPARTAMENTO"], c["UNIVERSO"], c["PERID"], c["HOGTE01"], c["W"]
pob = defaultdict(list)          # depto -> pesos de todas las personas
hog = defaultdict(list)          # (depto, código HOGTE01) -> pesos de los hogares particulares
nhog = defaultdict(int)
for f in it:
    w = float(f[iW])
    pob[f[iD]].append(w)
    if f[iU] == "1" and f[iP] == "1":
        hog[(f[iD], f[iT])].append(w)
        nhog[(f[iD], f[iT])] += 1

print("Recorriendo viviendas...")
it = filas("viviendas_ext_05_2026.rar")
c = next(it)
viv = defaultdict(int)           # (depto, tipo VIVVO00, estado VIVVO03) -> cantidad
for f in it:
    viv[(f[c["DEPARTAMENTO"]], f[c["VIVVO00"]], f[c["VIVVO03"]])] += 1

# ---------------------------------------------------------------- 1) contra lo publicado por el INE
print("\n1) Contra valores publicados por el INE")
total_pob = math.fsum(math.fsum(v) for v in pob.values())
ok(round(total_pob) == 3_499_451, f"Población ponderada = 3.499.451 (Censo)  -> {total_pob:,.3f}")

wb = openpyxl.load_workbook(os.path.join(RAIZ, "06_Censo_2023",
                                         "Censo2023_poblacion_superficie_densidad_por_departamento.xlsx"),
                            read_only=True, data_only=True)
pub_pob = {}
for r in wb.active.iter_rows(values_only=True):
    if r[0] is not None and str(r[0]).strip().isdigit():
        pub_pob[str(r[0]).strip().zfill(2)] = float(r[2])
dif = max(abs(math.fsum(pob[d]) - pub_pob[d]) for d in pub_pob)
ok(len(pub_pob) == 19 and dif < 0.5,
   f"Población ponderada por departamento = tabulado INE en los 19 (máx. dif. {dif:.3f})")

wb = openpyxl.load_workbook(os.path.join(RAIZ, "06_Censo_2023", "Censo2023_viviendas_por_area_y_tenencia.xlsx"),
                            read_only=True, data_only=True)
pub_ten = {}
for r in wb.active.iter_rows(values_only=True):
    if r[0] is None:
        continue
    n = str(r[0]).strip()
    if n == "Urbana":
        break                    # solo el bloque Total País
    if n in ("Total", "Propietario", "Integrante de una cooperativa de vivienda",
             "Inquilino o arrendatario", "Usufructuario u ocupante"):
        pub_ten[n] = float(r[1])
codigo = {"Propietario": "1", "Integrante de una cooperativa de vivienda": "2",
          "Inquilino o arrendatario": "3", "Usufructuario u ocupante": "4"}
nac = lambda cod: math.fsum(math.fsum(v) for (d, t), v in hog.items() if t == cod)
for nombre, cod in codigo.items():
    x = nac(cod)
    ok(round(x) == pub_ten[nombre], f"Hogares '{nombre}' = {pub_ten[nombre]:,.0f} (INE)  -> {x:,.2f}")
tot = math.fsum(math.fsum(v) for v in hog.values())
ok(round(tot) == pub_ten["Total"], f"Hogares particulares = {pub_ten['Total']:,.0f} (INE)  -> {tot:,.2f}")

# Cuadro 3 del Documento de uso de microdatos (INE, nov-2026), viviendas particulares
part = lambda estados: sum(n for (d, t, e), n in viv.items() if t == "1" and e in estados)
ok(sum(viv.values()) == 1_659_044, f"Viviendas censadas = 1.659.044 (INE)  -> {sum(viv.values()):,}")
ok(part({"1"}) == 1_243_794, f"Particulares ocupadas con moradores presentes = 1.243.794  -> {part({'1'}):,}")
ok(part({"2"}) == 87_710, f"Particulares ocupadas con moradores ausentes = 87.710  -> {part({'2'}):,}")
des = part({"3", "4", "5", "6", "7", "8"})
ok(des == 315_114, f"Particulares desocupadas = 315.114 (INE)  -> {des:,}")

# Nota del INE "Censo 2023: Caracterización de las viviendas desocupadas" (10/01/2025): 5 departamentos,
# TODAS las viviendas (particulares + colectivas), versión anterior de los datos -> se toleran ±50 viviendas
# y ±0,15 puntos en la composición. El % del stock se informa pero no se exige: la nota no cierra en
# Montevideo (55.630 = "9,3 %") ni en Rocha (24.098 = "43,2 %") con ningún denominador de los microdatos.
NOTA = {"10": (69_110, 45.2, 72.5, 11.9, 4.3), "03": (56_625, 20.3, 46.9, 15.0, 9.3),
        "01": (55_630, 9.3, 13.6, 34.0, 7.4), "14": (24_098, 43.2, 57.4, 19.1, 4.9),
        "05": (17_019, 24.0, 40.7, 22.7, 7.6)}
for d, (n_, pct_, temp_, alq_, cons_) in NOTA.items():
    todas = sum(n for (dd, t, e), n in viv.items() if dd == d)
    des_d = {e: sum(n for (dd, t, ee), n in viv.items() if dd == d and ee == e) for e in "345678"}
    tot_d = sum(des_d.values())
    comp = [des_d[e] / tot_d * 100 for e in "345"]
    ok(abs(tot_d - n_) <= 50 and all(abs(a - b) <= 0.15 for a, b in zip(comp, (temp_, alq_, cons_))),
       f"Nota INE desocupadas, depto {d}: {n_:,} vs {tot_d:,}; uso temporal / alquilar-vender / construcción "
       f"{temp_}/{alq_}/{cons_} vs {comp[0]:.1f}/{comp[1]:.1f}/{comp[2]:.1f}  (% del stock: nota {pct_} vs {tot_d / todas * 100:.1f})")

# ---------------------------------------------------------------- 2) contra las tablas producidas
print("\n2) Contra las tablas de censo_microdatos.py")
ten_cod = {"propietario": "1", "cooperativa": "2", "inquilino": "3", "ocupante": "4"}
with open(os.path.join(RAIZ, "10_datos_limpios", "censo_tenencia_depto.csv"), encoding="utf-8") as fh:
    T = list(csv.DictReader(fh))
peor, n_ok = 0.0, 0
for r in T:
    d = r["codigo_depto"].zfill(2)
    cods = [ten_cod[r["tenencia"]]] if r["tenencia"] in ten_cod else ["8888", "9898"]
    w = math.fsum(math.fsum(hog.get((d, k), [])) for k in cods)
    n = sum(nhog.get((d, k), 0) for k in cods)
    peor = max(peor, abs(w - float(r["hogares"])))
    n_ok += n == int(r["hogares_sin_ponderar"])
ok(len(T) == 95 and peor < 1e-6 and n_ok == len(T),
   f"Tenencia: {len(T)} celdas (19 deptos x 5) iguales; máx. dif. ponderada {peor:.2e}")

cond = {"ocupada_presentes": "1", "ocupada_ausentes": "2", "desocupada_uso_temporal": "3",
        "desocupada_alquiler_venta": "4", "desocupada_construccion": "5", "desocupada_ruinosa": "6",
        "desocupada_vacante": "7", "desocupada_ignorado": "8"}
with open(os.path.join(RAIZ, "10_datos_limpios", "censo_viviendas_depto.csv"), encoding="utf-8") as fh:
    V = list(csv.DictReader(fh))
iguales = sum(viv.get((r["codigo_depto"].zfill(2), "1", cond[r["condicion"]]), 0) == int(r["viviendas"]) for r in V)
ok(len(V) == 152 and iguales == len(V), f"Viviendas: {len(V)} celdas (19 deptos x 8) iguales: {iguales}")

print(f"\n{'TODO OK' if not fallas else f'{len(fallas)} FALLAS'}")
sys.exit(1 if fallas else 0)
