#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Censo 2023: tablas agregadas por departamento desde los microdatos del INE.

Uso:
  python scripts/censo_microdatos.py

Necesita los microdatos del Censo 2023 (versión noviembre 2026) en 06_Censo_2023/microdatos/,
tal como se bajan del catálogo ANDA del INE (requiere usuario y aceptar sus términos de uso):
  personas_ext_11_2026.rar  y  viviendas_ext_05_2026.rar
Los .rar se leen en streaming (tar de Windows / libarchive): no se descomprimen y los microdatos
no se copian a ningún otro lado. Solo se escriben tablas agregadas por departamento:

  10_datos_limpios/censo_tenencia_depto.csv   hogares particulares por tenencia (ponderados, W)
  10_datos_limpios/censo_viviendas_depto.csv  viviendas particulares por condición de ocupación
                                               (recuento SIN ponderar: el INE no pondera viviendas)

Reglas del INE aplicadas (Documento de uso de microdatos, nov-2026):
  - hogar particular = UNIVERSO == 1 y PERID == 1 (una fila por hogar), ponderador W del hogar;
  - la tabla de viviendas no tiene ponderador: las desocupadas y las ocupadas con moradores
    ausentes no se ajustan por omisión censal, por eso se cuentan tal cual;
  - los ponderadores se suman con todos sus decimales; se redondea solo el resultado.
Categorías: cuestionario censal 2023 (HOGTE01) y diccionario ANDA (VIVVO00, VIVVO03).
"""
import datetime
import hashlib
import json
import os
import subprocess
import sys

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETA = os.path.join(RAIZ, "06_Censo_2023", "microdatos")
SALIDA = os.path.join(RAIZ, "10_datos_limpios")
PERSONAS = os.path.join(CARPETA, "personas_ext_11_2026.rar")
VIVIENDAS = os.path.join(CARPETA, "viviendas_ext_05_2026.rar")
URL_ANDA = "https://www4.ine.gub.uy/anda/index.php/catalog/786"
TAR = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "tar.exe")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from limpiar_datos import DEPARTAMENTOS  # noqa: E402  (mismos códigos INE y nombres)

# HOGTE01 (cuestionario de hogar, pregunta 1). 8888 y 9898 = sin dato (no relevado / ignorado).
TENENCIA = {"1": "propietario", "2": "cooperativa", "3": "inquilino", "4": "ocupante"}
# VIVVO03 (estado de ocupación de la vivienda)
CONDICION = {
    "1": "ocupada_presentes", "2": "ocupada_ausentes",
    "3": "desocupada_uso_temporal", "4": "desocupada_alquiler_venta",
    "5": "desocupada_construccion", "6": "desocupada_ruinosa",
    "7": "desocupada_vacante", "8": "desocupada_ignorado",
}


def leer_rar(rar, columnas):
    """Lee columnas de un CSV dentro de un .rar sin descomprimirlo a disco."""
    if not os.path.exists(rar):
        sys.exit(f"Falta {rar}. Bajarlo del catálogo ANDA del INE (ver 06_Censo_2023/LEEME_manual.md).")
    p = subprocess.Popen([TAR, "-xOf", rar], stdout=subprocess.PIPE)
    d = pd.read_csv(p.stdout, usecols=columnas, dtype=str, encoding="latin-1", low_memory=False)
    p.stdout.close()
    p.wait()
    return d


def tenencia_por_depto():
    d = leer_rar(PERSONAS, ["DEPARTAMENTO", "UNIVERSO", "PERID", "HOGTE01", "W"])
    assert abs(d.W.astype(float).sum() - 3_499_451) < 0.01, "W no suma la población oficial"
    h = d[(d.UNIVERSO == "1") & (d.PERID == "1")].copy()
    h["w"] = h.W.astype(float)
    h["tenencia"] = h.HOGTE01.map(TENENCIA).fillna("sin_dato")
    assert set(h.HOGTE01[h.tenencia == "sin_dato"].unique()) <= {"8888", "9898"}, "código de tenencia nuevo"
    t = (h.groupby(["DEPARTAMENTO", "tenencia"])
          .agg(hogares=("w", "sum"), hogares_sin_ponderar=("w", "size")).reset_index())
    t = t.rename(columns={"DEPARTAMENTO": "codigo_depto"})
    t["departamento"] = t.codigo_depto.map(DEPARTAMENTOS)
    assert t.departamento.notna().all()
    return t[["codigo_depto", "departamento", "tenencia", "hogares", "hogares_sin_ponderar"]]


def viviendas_por_depto():
    v = leer_rar(VIVIENDAS, ["DEPARTAMENTO", "VIVVO00", "VIVVO03"])
    assert len(v) == 1_659_044, "el total de viviendas no coincide con el Cuadro 3 del INE"
    v = v[v.VIVVO00 == "1"]  # solo viviendas particulares
    assert set(v.VIVVO03.unique()) <= set(CONDICION), "código de ocupación nuevo"
    v["condicion"] = v.VIVVO03.map(CONDICION)
    t = v.groupby(["DEPARTAMENTO", "condicion"]).size().rename("viviendas").reset_index()
    t = t.rename(columns={"DEPARTAMENTO": "codigo_depto"})
    t["departamento"] = t.codigo_depto.map(DEPARTAMENTOS)
    assert t.departamento.notna().all()
    return t[["codigo_depto", "departamento", "condicion", "viviendas"]]


def origen():
    """Hash y fecha de los .rar usados (trazabilidad: no contiene datos de personas)."""
    salida = []
    for rar in (PERSONAS, VIVIENDAS):
        h = hashlib.sha256()
        with open(rar, "rb") as f:
            for bloque in iter(lambda: f.read(1 << 20), b""):
                h.update(bloque)
        salida.append({"archivo": os.path.basename(rar), "bytes": os.path.getsize(rar), "sha256": h.hexdigest(),
                       "fecha_descarga": datetime.date.fromtimestamp(os.path.getmtime(rar)).isoformat(),
                       "url_fuente": URL_ANDA})
    return salida


def main():
    print("Censo 2023: microdatos -> tablas agregadas por departamento")
    with open(os.path.join(SALIDA, "censo_microdatos_origen.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(origen(), f, ensure_ascii=False, indent=1)
        f.write("\n")
    for nombre, tabla in (("censo_tenencia_depto.csv", tenencia_por_depto()),
                          ("censo_viviendas_depto.csv", viviendas_por_depto())):
        tabla.to_csv(os.path.join(SALIDA, nombre), index=False, encoding="utf-8", lineterminator="\n")
        print(f"  {nombre}: {len(tabla)} filas")
    print("Listo.")


if __name__ == "__main__":
    main()
