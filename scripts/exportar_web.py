#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Exporta los datos que usa la página web - Proyecto Datos UY

Uso:
  python scripts/exportar_web.py     (antes: limpiar_datos.py y chequeos.py)

Lee las tablas de 10_datos_limpios/ y escribe web/public/data/*.json.
Todas las cifras que aparecen en la página salen de estos archivos: ningún
número se escribe a mano en el código de la web.

Capítulo 01 - Salario real (salario_real.json):
  - salario_real: índice de salario real OFICIAL del INE (base jul-2008 = 100).
    Jun-1974 y jun-1990 van marcados (no coinciden con IMS / IPC; ver METODOLOGIA.md).
  - smn_real: CÁLCULO PROPIO, solo desde SMN_DESDE (2010). Salario mínimo nacional vigente en el mes
    (último ajuste con fecha de vigencia <= día 1 del mes) llevado a pesos del
    último mes con IPC:  smn_nominal_mes * IPC_ultimo / IPC_mes.
  - Variaciones: promedio de los últimos 12 meses disponibles contra el
    promedio de un año calendario completo (2010 y 2020). Comparar ciclos de
    12 meses evita el efecto de los meses de ajuste salarial (enero y julio).
"""
import csv
import datetime as dt
import json
import os
import sys

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIMPIOS = os.path.join(RAIZ, "10_datos_limpios")
SALIDA = os.path.join(RAIZ, "web", "public", "data")
ANIOS_COMPARACION = (2010, 2020)
IPC_BASE = "2022-10"
# El salario mínimo anterior a esta fecha no se publica en la página hasta tener una
# segunda fuente que confirme la serie (decisión del 1/12/2026).
SMN_DESDE = "2010-01"   # "IPC ... base octubre 2022 = 100" (INE)


def leer(nombre, fechas):
    return pd.read_csv(os.path.join(LIMPIOS, nombre + ".csv"), parse_dates=fechas)


def sig(x, n=10):
    """Redondeo a n cifras significativas (el IPC de 1968 es del orden de 1e-6)."""
    return None if pd.isna(x) else float(f"{x:.{n}g}")


def log_descargas():
    with open(os.path.join(RAIZ, "00_LOG_descargas.csv"), encoding="utf-8-sig") as f:
        return {r["archivo"]: r for r in csv.DictReader(f)}


def fuente(log, archivo, organismo, titulo):
    r = log[archivo]
    return {"organismo": organismo, "titulo": titulo, "archivo": archivo,
            "url": r["url_fuente"], "consultado": r["fecha_descarga"][:10]}


def var_pct(nuevo, viejo):
    return (nuevo / viejo - 1) * 100


def main():
    ims = leer("ims_nominal_real", ["fecha"]).set_index("fecha")
    ipc = leer("ipc_general", ["fecha"]).set_index("fecha").indice
    smn = leer("salario_minimo", ["fecha_vigencia"]).sort_values("fecha_vigencia")
    assert (smn.fecha_vigencia.dt.day == 1).all(), "un ajuste del salario mínimo no rige desde el día 1"

    # Período común: meses con salario real oficial y con IPC.
    meses = ims.index[ims.index.isin(ipc.index)]
    assert meses.is_monotonic_increasing and len(pd.date_range(meses[0], meses[-1], freq="MS")) == len(meses)
    ultimo = meses[-1]
    assert round(ipc[pd.Timestamp(IPC_BASE + "-01")], 6) == 100, "el IPC no vale 100 en su mes base"
    ipc_ult = ipc[ultimo]

    # Salario mínimo vigente en cada mes (último ajuste con vigencia <= mes).
    vig = smn.set_index("fecha_vigencia").importe_pesos_uy
    smn_nom = vig.reindex(meses, method="ffill")           # NaN antes de dic-1969
    smn_nom[smn_nom.index < pd.Timestamp(SMN_DESDE + "-01")] = float("nan")
    smn_real = smn_nom * ipc_ult / ipc[meses]

    df = pd.DataFrame({
        "salario_real": ims.salario_real[meses],
        "smn_nominal": smn_nom,
        "smn_real": smn_real,
        "ims_nominal": ims.ims_nominal[meses],
        "ipc": ipc[meses],
        "nota": ims.nota[meses],
    })

    # ---------------------------------------------------------------- cifras
    u12 = df.loc[ultimo - pd.DateOffset(months=11):ultimo]
    assert len(u12) == 12
    anual = df.groupby(df.index.year)[["salario_real", "smn_real", "ims_nominal", "ipc"]].agg(["mean", "count"])

    def prom(col, anio):
        assert anual.loc[anio, (col, "count")] == 12, f"{col} {anio} incompleto"
        return anual.loc[anio, (col, "mean")]

    comparaciones = {}
    for a in ANIOS_COMPARACION:
        comparaciones[str(a)] = {
            "salario_real_var_pct": var_pct(u12.salario_real.mean(), prom("salario_real", a)),
            "smn_real_var_pct": var_pct(u12.smn_real.mean(), prom("smn_real", a)),
            "ims_nominal_var_pct": var_pct(u12.ims_nominal.mean(), prom("ims_nominal", a)),
            "ipc_var_pct": var_pct(u12.ipc.mean(), prom("ipc", a)),
            "salario_real_prom_anio": prom("salario_real", a),
            "smn_real_prom_anio": prom("smn_real", a),
        }

    ult_ajuste = smn.iloc[-1]
    cifras = {
        "ultimo_mes": ultimo.strftime("%Y-%m"),
        "ventana_reciente": {"desde": u12.index[0].strftime("%Y-%m"), "hasta": ultimo.strftime("%Y-%m")},
        "salario_real_prom_reciente": u12.salario_real.mean(),
        "smn_real_prom_reciente": u12.smn_real.mean(),
        "comparaciones": comparaciones,
        "smn_vigente": {"importe": float(ult_ajuste.importe_pesos_uy),
                        "desde": ult_ajuste.fecha_vigencia.strftime("%Y-%m")},
        "smn_desde": SMN_DESDE,
        # Años base posibles: con las dos series completas / solo salario real (serie larga).
        "anios_base_sr": [int(a) for a in anual.index if anual.loc[a, ("salario_real", "count")] == 12],
        "anios_base": [int(a) for a in anual.index
                       if anual.loc[a, ("salario_real", "count")] == 12 and anual.loc[a, ("smn_real", "count")] == 12],
    }

    log = log_descargas()
    salida = {
        "meta": {
            "generado": dt.date.today().isoformat(),
            "pesos_de": ultimo.strftime("%Y-%m"),
            # Mes base del IPC vigente (= 100), según el título del archivo del INE: desde
            # ese mes rige la canasta nueva. Se comprueba contra el propio índice.
            "ipc_base_actual": IPC_BASE,
            "fuentes": [
                fuente(log, "IMS_SALARIO_REAL_general_desde1968.xls", "INE",
                       "Índice Medio de Salarios: salario real, general (base julio 2008 = 100)"),
                fuente(log, "SALARIO_MINIMO_NACIONAL_historico.xls", "INE",
                       "Salario Mínimo Nacional, histórico"),
                fuente(log, "IPC_general_desde1937_base2022.xlsx", "INE",
                       "Índice de los Precios del Consumo, total país (base octubre 2022 = 100)"),
                fuente(log, "IMS_indice_general_desde1968.xls", "INE",
                       "Índice Medio de Salarios, general, sin deflactar (base julio 2008 = 100)"),
                fuente(log, "IMS_nota_metodologica_base2008.pdf", "INE",
                       "IMS: nota metodológica del cambio de base (julio 2008)"),
            ],
        },
        "cifras": cifras,
        "series": [
            {"mes": f.strftime("%Y-%m"),
             "salario_real": sig(r.salario_real),
             "smn_real": sig(r.smn_real),
             "smn_nominal": sig(r.smn_nominal),
             "ims_nominal": sig(r.ims_nominal),
             "ipc": sig(r.ipc),
             **({"nota": r.nota} if isinstance(r.nota, str) else {})}
            for f, r in df.iterrows()
        ],
    }

    os.makedirs(SALIDA, exist_ok=True)
    ruta = os.path.join(SALIDA, "salario_real.json")
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, separators=(",", ":"), default=float)
        f.write("\n")

    print(f"Escrito {os.path.relpath(ruta, RAIZ)} ({os.path.getsize(ruta) / 1024:.0f} KB, {len(df)} meses)")
    print(f"  Últimos 12 meses: {cifras['ventana_reciente']['desde']} a {cifras['ventana_reciente']['hasta']}")
    for a, c in comparaciones.items():
        print(f"  vs {a}: salario real {c['salario_real_var_pct']:+.2f} %, salario mínimo real {c['smn_real_var_pct']:+.2f} %, "
              f"IMS nominal {c['ims_nominal_var_pct']:+.2f} %, IPC {c['ipc_var_pct']:+.2f} %")


if __name__ == "__main__":
    main()
