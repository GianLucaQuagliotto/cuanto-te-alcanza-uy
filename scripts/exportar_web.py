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
    return pd.read_csv(os.path.join(LIMPIOS, nombre + ".csv"), parse_dates=fechas, low_memory=False)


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


# ------------------------------------------------------------------ Capítulo 02: nafta
# Cadena de la nafta "súper" de ANCAP (decisión documentada en METODOLOGIA.md):
# producto que rige en cada tramo; cada nombre aparece solo en su era.
CADENA_NAFTA = ["Super", "95 Supra", "Super 95 SP", "Super 95-SP", "Super 95- 30-S", "Super 95-30S"]
# Alternativa 1993-2003 (sensibilidad): la "95 EcoSupra" en lugar de la "95 Supra".
CADENA_NAFTA_ALT = ["Super", "95 EcoSupra", "Super 95 SP", "Super 95-SP", "Super 95- 30-S", "Super 95-30S"]
NAFTA_DESDE = "1975-01"   # el primer precio publicado es del 6/12/1974: dic-1974 queda incompleto
TANQUE_LITROS = 45        # supuesto editable en la calculadora (no es dato)
HORAS_MES = 190           # supuesto editable en la calculadora: unas 44 horas por semana (44 × 52 / 12 ≈ 190)


def precio_vigente(pvp, cadena):
    """Precios de la cadena, uno por fecha de vigencia (en pesos uruguayos)."""
    p = pvp[pvp.producto_original.isin(cadena)].dropna(subset=["precio_pesos_uy"])
    p = p.drop_duplicates(["fecha_vigencia", "precio_pesos_uy"])  # 04/04/2014 y cortes repetidos
    assert not p.fecha_vigencia.duplicated().any(), "dos precios distintos para la misma fecha en la cadena"
    return p.set_index("fecha_vigencia").sort_index()


def promedio_mensual(vig, hasta):
    """Precio promedio de cada mes ponderado por los días en que rigió cada precio
    (un precio rige desde su fecha hasta la fecha del siguiente). Así se compara con el
    IPC, que también promedia el mes."""
    dias = pd.date_range(vig.index[0], hasta + pd.offsets.MonthEnd(0), freq="D")
    diario = vig.precio_pesos_uy.reindex(dias, method="ffill")
    return diario.groupby(diario.index.to_period("M")).mean().to_timestamp()


def nafta():
    pvp = leer("pvp_combustibles", ["fecha_vigencia"])
    assert pvp.conversion_verificada.all()
    ipc = leer("ipc_general", ["fecha"]).set_index("fecha").indice
    tims = leer("ims_nominal_real", ["fecha"]).set_index("fecha")
    smn = leer("salario_minimo", ["fecha_vigencia"]).set_index("fecha_vigencia").importe_pesos_uy.sort_index()

    vig = precio_vigente(pvp, CADENA_NAFTA)
    ultimo = min(ipc.index[-1], tims.index[-1])         # último mes con IPC e IMS
    meses = pd.date_range(NAFTA_DESDE + "-01", ultimo, freq="MS")
    precio = promedio_mensual(vig, ultimo)[meses]
    precio_alt = promedio_mensual(precio_vigente(pvp, CADENA_NAFTA_ALT), ultimo)[meses]
    assert precio.notna().all()

    smn_nom = smn.reindex(meses, method="ffill")
    smn_nom[smn_nom.index < pd.Timestamp(SMN_DESDE + "-01")] = float("nan")
    precio_real = precio * ipc[ultimo] / ipc[meses]              # pesos del último mes
    smn_real = smn_nom * ipc[ultimo] / ipc[meses]                # igual que en el capítulo 01
    df = pd.DataFrame({
        "precio_nominal": precio,
        "precio_real": precio_real,
        "smn_real": smn_real,
        "litros_smn": smn_real / precio_real,                    # = salario mínimo ÷ precio del mes
        "salario_real": tims.salario_real[meses],                # serie oficial del INE (capítulo 01)
        "nota": tims.nota[meses],
        "precio_alt": precio_alt,
    })

    u12 = df.loc[ultimo - pd.DateOffset(months=11):ultimo]
    assert len(u12) == 12
    anual = df.drop(columns="nota").groupby(df.index.year).agg(["mean", "count"])

    def prom(col, anio):
        assert anual.loc[anio, (col, "count")] == 12, f"{col} {anio} incompleto"
        return anual.loc[anio, (col, "mean")]

    # Definición única (decisión del 1/12/2026): COCIENTE DE PROMEDIOS. Los litros y el poder de
    # compra de un período = promedio del salario real del período ÷ promedio del precio real.
    # Así las variaciones del capítulo 02 se deducen de las del capítulo 01:
    #   (1 + var litros) = (1 + var salario mínimo real) / (1 + var precio real).
    comparaciones = {}
    for a in ANIOS_COMPARACION:
        r_precio = u12.precio_real.mean() / prom("precio_real", a)
        r_smn = u12.smn_real.mean() / prom("smn_real", a)
        r_sr = u12.salario_real.mean() / prom("salario_real", a)
        comparaciones[str(a)] = {
            "precio_real_var_pct": (r_precio - 1) * 100,
            "smn_real_var_pct": (r_smn - 1) * 100,
            "salario_real_var_pct": (r_sr - 1) * 100,
            "litros_smn_var_pct": (r_smn / r_precio - 1) * 100,
            "poder_compra_var_pct": (r_sr / r_precio - 1) * 100,
            "litros_smn_prom_anio": prom("smn_real", a) / prom("precio_real", a),
            "precio_real_prom_anio": prom("precio_real", a),
        }
    # Contraste con el precio medio de la nafta que releva el INE para el IPC (dic-2010 a oct-2022
    # directo; después, proyectado con el índice de la nafta base 2022). chequeos.py lo repite.
    p10 = leer("ipc_producto_base2010", ["fecha"])
    p22 = leer("ipc_producto_base2022", ["fecha"])
    n10 = p10[p10.codigo.astype(str).str.zfill(8) == "07221010"].set_index("fecha").precio_medio.dropna()
    n22 = p22[p22.codigo.astype(str).str.zfill(8) == "07222001"].set_index("fecha").indice
    ref = pd.concat([n10, (n10.iloc[-1] * n22 / n22[n10.index[-1]]).loc[lambda s: s.index > n10.index[-1]]])
    dif_ipc = ((df.precio_nominal.reindex(ref.index) / ref - 1).abs() * 100)
    assert dif_ipc.notna().all() and len(ref) > 100
    # Sensibilidad a la elección de nafta 1993-2003 (la página la menciona).
    sens = (df.precio_alt / df.precio_nominal - 1)[(df.index >= "1993-03-01") & (df.index < "2004-01-01")] * 100

    # Tramos entre cambios de precio (fechas con precio distinto al anterior), antes del contraste.
    cambios = vig.precio_pesos_uy[vig.precio_pesos_uy.diff() != 0]
    largo = cambios.index.to_series().diff().dt.days
    largo = largo[cambios.index < ref.index[0]]
    fin = largo.idxmax()
    tramo_largo = {"desde": cambios.index[cambios.index.get_loc(fin) - 1].strftime("%Y-%m-%d"),
                   "hasta": fin.strftime("%Y-%m-%d"), "dias": int(largo.max())}

    ult = vig.iloc[-1]
    smn_vig = smn.iloc[-1]
    cifras = {
        "ultimo_mes": ultimo.strftime("%Y-%m"),
        "ventana_reciente": {"desde": u12.index[0].strftime("%Y-%m"), "hasta": ultimo.strftime("%Y-%m")},
        "precio_real_prom_reciente": u12.precio_real.mean(),
        "litros_smn_prom_reciente": u12.smn_real.mean() / u12.precio_real.mean(),
        "definicion_periodos": "cociente de promedios",
        "comparaciones": comparaciones,
        "precio_vigente": {"precio": float(ult.precio_pesos_uy), "desde": ult.name.strftime("%Y-%m-%d"),
                           "producto": ult.producto_original},
        "smn_vigente": {"importe": float(smn_vig), "desde": smn.index[-1].strftime("%Y-%m")},
        "smn_desde": SMN_DESDE,
        "tanque_litros_supuesto": TANQUE_LITROS,
        "horas_mes_supuesto": HORAS_MES,
        "contraste_ipc": {"desde": ref.index[0].strftime("%Y-%m"), "hasta": ref.index[-1].strftime("%Y-%m"),
                          "meses": int(len(ref)), "dif_max_pct": float(dif_ipc.max())},
        "sensibilidad_ecosupra_pct": {"min": float(sens.min()), "max": float(sens.max())},
        # Intervalo más largo sin cambio de precio antes del contraste con el IPC (no verificable).
        "precio_fijo_mas_largo": tramo_largo,
        "anios_base": [int(a) for a in anual.index if anual.loc[a, ("precio_real", "count")] == 12],
        "anios_base_smn": [int(a) for a in anual.index if anual.loc[a, ("litros_smn", "count")] == 12],
    }

    log = log_descargas()
    salida = {
        "meta": {
            "generado": dt.date.today().isoformat(),
            "pesos_de": ultimo.strftime("%Y-%m"),
            "cadena_productos": [
                {"producto": nombre, "desde": vig[vig.producto_original == nombre].index.min().strftime("%Y-%m-%d"),
                 "hasta": vig[vig.producto_original == nombre].index.max().strftime("%Y-%m-%d")}
                for nombre in CADENA_NAFTA],
            "cambios_moneda": [
                {"fecha": "1975-07-01", "de": "pesos", "a": "nuevo peso (N$)", "equivalencia": 1000,
                 "norma": "Decreto-Ley 14.316 (16/12/1974), art. 1",
                 "url": "https://www.impo.com.uy/bases/decretos-ley/14316-1974/1", "consultado": "2026-12-01"},
                {"fecha": "1993-03-01", "de": "nuevos pesos", "a": "peso uruguayo ($)", "equivalencia": 1000,
                 "norma": "Ley 16.226 (29/10/1991), art. 498 y Decreto 636/992, art. 1",
                 "url": "https://www.impo.com.uy/bases/decretos/636-1992/1", "consultado": "2026-12-01"},
            ],
            "fuentes": [
                fuente(log, "ANCAP_historico_precios_venta_al_publico_1974-2026.html", "ANCAP",
                       "Precios de venta al público de combustibles, histórico"),
                fuente(log, "IPC_general_desde1937_base2022.xlsx", "INE",
                       "Índice de los Precios del Consumo, total país (base octubre 2022 = 100)"),
                fuente(log, "IMS_SALARIO_REAL_general_desde1968.xls", "INE",
                       "Índice Medio de Salarios: salario real, general (base julio 2008 = 100)"),
                fuente(log, "SALARIO_MINIMO_NACIONAL_historico.xls", "INE",
                       "Salario Mínimo Nacional, histórico"),
            ],
        },
        "cifras": cifras,
        "series": [
            {"mes": f.strftime("%Y-%m"),
             "precio_nominal": sig(r.precio_nominal),
             "precio_real": sig(r.precio_real),
             "smn_real": sig(r.smn_real),
             "litros_smn": sig(r.litros_smn),
             "salario_real": sig(r.salario_real),
             **({"nota": r.nota} if isinstance(r.nota, str) else {})}
            for f, r in df.iterrows()
        ],
    }
    ruta = os.path.join(SALIDA, "nafta.json")
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, separators=(",", ":"), default=float)
        f.write("\n")
    print(f"Escrito {os.path.relpath(ruta, RAIZ)} ({os.path.getsize(ruta) / 1024:.0f} KB, {len(df)} meses)")
    print(f"  Precio vigente {cifras['precio_vigente']}; últimos 12 meses: precio real {u12.precio_real.mean():.2f}, "
          f"litros por SMN {cifras['litros_smn_prom_reciente']:.1f}; precio fijo más largo {tramo_largo}")
    for a, c in comparaciones.items():
        print(f"  vs {a}: precio real {c['precio_real_var_pct']:+.2f} %, litros por SMN {c['litros_smn_var_pct']:+.2f} %, "
              f"poder de compra del salario medio en nafta {c['poder_compra_var_pct']:+.2f} %")
    print(f"  EcoSupra vs Supra 1993-2003: {sens.min():+.1f} % a {sens.max():+.1f} %")


if __name__ == "__main__":
    main()
    nafta()
