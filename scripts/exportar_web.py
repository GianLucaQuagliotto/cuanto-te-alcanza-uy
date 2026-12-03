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
  - salario_real: serie publicada por el INE (base jul-2008 = 100) en todos los meses, salvo los dos en
    que no coincide con IMS nominal ÷ IPC (jun-1974 y jun-1990): ahí se usa IMS ÷ IPC (decisión del
    2/12/2026; METODOLOGIA.md, «Diferencias conocidas»).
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


def ajustes_salariales(ims_nominal):
    """Variación mensual promedio de los salarios en pesos (IMS nominal) por mes del año: los dos meses
    con más suba (meses de ajuste) y el máximo de los demás. Explica los saltos anuales de los gráficos
    de poder de compra. ims_nominal: serie mensual del período del gráfico."""
    v = ims_nominal.pct_change().dropna() * 100
    pm = v.groupby(v.index.month).mean()
    top = [int(m) for m in pm.sort_values(ascending=False).index[:2]]
    return {"desde": v.index[0].strftime("%Y-%m"), "hasta": v.index[-1].strftime("%Y-%m"), "meses_ajuste": top,
            "ims_var_media_meses_ajuste": [float(pm[m]) for m in top], "ims_var_media_otros_max": float(pm.drop(top).max())}


SR_BASE = "2008-07"     # base del IMS y del salario real del INE (julio 2008 = 100)


SR_TOLERANCIA_PCT = 0.06  # diferencia máxima entre INE e IMS ÷ IPC atribuible al redondeo
SR_DIFERENCIAS = ["1974-06", "1990-06"]   # meses en que el INE no coincide con IMS ÷ IPC


def leer_salario(ipc):
    """IMS del INE con salario_real = serie publicada por el INE, salvo en los meses que no coinciden con
    IMS nominal ÷ IPC (ambos con julio 2008 = 100, la definición del INE): ahí se usa IMS ÷ IPC
    (decisión del 2/12/2026; ver METODOLOGIA.md, «Diferencias conocidas»). Guarda las dos versiones."""
    t = leer("ims_nominal_real", ["fecha"]).set_index("fecha")
    b = pd.Timestamp(SR_BASE + "-01")
    t = t[t.index.isin(ipc.index)].copy()
    t["sr_ine"] = t.salario_real
    t["sr_formula"] = (t.ims_nominal / t.ims_nominal[b]) / (ipc[t.index] / ipc[b]) * 100
    dif = (t.sr_formula / t.sr_ine - 1) * 100
    distintos = dif.index[dif.abs() > SR_TOLERANCIA_PCT]
    assert [f.strftime("%Y-%m") for f in distintos] == SR_DIFERENCIAS, f"cambiaron los meses distintos: {list(distintos)}"
    t.loc[distintos, "salario_real"] = t.sr_formula[distintos]
    return t.drop(columns=["nota"])


def var_pct(nuevo, viejo):
    return (nuevo / viejo - 1) * 100


def main():
    ipc = leer("ipc_general", ["fecha"]).set_index("fecha").indice
    ims = leer_salario(ipc)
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
    # Selector «Comparar con el año…» de la Conclusión (7e): misma fórmula para cada año completo.
    por_anio = {}
    for a in anual.index:
        if anual.loc[a, ("salario_real", "count")] == 12:
            por_anio[str(a)] = {"salario_real_var_pct": var_pct(u12.salario_real.mean(), prom("salario_real", a))}
            if anual.loc[a, ("smn_real", "count")] == 12:
                por_anio[str(a)]["smn_real_var_pct"] = var_pct(u12.smn_real.mean(), prom("smn_real", a))

    # Contraste del salario real publicado por el INE con IMS ÷ IPC: meses que difieren más que el redondeo.
    sr_ine, sr_f = ims.sr_ine[meses], ims.sr_formula[meses]
    dif = (sr_f / sr_ine - 1) * 100
    distintos = dif[dif.abs() > SR_TOLERANCIA_PCT].index
    contraste_ine = {
        "meses": int(len(dif)), "coinciden": int(len(dif) - len(distintos)),
        "dif_max_resto_pct": float(dif.drop(distintos).abs().max()),
        "diferencias": [{"mes": f.strftime("%Y-%m"), "ine": float(sr_ine[f]), "recalculado": float(sr_f[f]),
                         "dif": float(sr_f[f] - sr_ine[f]), "dif_pct": float(dif[f])} for f in distintos],
    }

    ult_ajuste = smn.iloc[-1]
    cifras = {
        "ultimo_mes": ultimo.strftime("%Y-%m"),
        "contraste_ine": contraste_ine,
        "ventana_reciente": {"desde": u12.index[0].strftime("%Y-%m"), "hasta": ultimo.strftime("%Y-%m")},
        "salario_real_prom_reciente": u12.salario_real.mean(),
        "smn_real_prom_reciente": u12.smn_real.mean(),
        "comparaciones": comparaciones,
        "por_anio": por_anio,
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
                {"organismo": "IMPO", "titulo": "Decreto 319/025: salario mínimo nacional desde el 1/1/2026 y desde el 1/7/2026",
                 "archivo": "texto de la norma", "url": "https://www.impo.com.uy/bases/decretos/319-2025",
                 "consultado": "2026-12-02"},
            ],
        },
        "cifras": cifras,
        "series": [
            {"mes": f.strftime("%Y-%m"),
             "salario_real": sig(r.salario_real),
             "smn_real": sig(r.smn_real),
             "smn_nominal": sig(r.smn_nominal),
             "ims_nominal": sig(r.ims_nominal),
             "ipc": sig(r.ipc)}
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
    tims = leer_salario(ipc)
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
        "salario_real": tims.salario_real[meses],                # la del capítulo 01 (INE; IMS ÷ IPC en 2 meses)
        "ims_nominal": tims.ims_nominal[meses],
        "precio_alt": precio_alt,
    })

    u12 = df.loc[ultimo - pd.DateOffset(months=11):ultimo]
    assert len(u12) == 12
    anual = df.drop(columns=["ims_nominal"]).groupby(df.index.year).agg(["mean", "count"])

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
    # Selector de la Conclusión (7e): poder de compra en nafta contra cada año completo, solo desde el año en
    # que el precio de ANCAP se pudo contrastar con el del IPC (antes es una serie de una sola fuente).
    por_anio = {str(a): {"poder_compra_var_pct": ((u12.salario_real.mean() / prom("salario_real", a))
                                                  / (u12.precio_real.mean() / prom("precio_real", a)) - 1) * 100}
                for a in anual.index if a >= ref.index[0].year
                and anual.loc[a, ("precio_real", "count")] == 12 and anual.loc[a, ("salario_real", "count")] == 12}
    # Sensibilidad a la elección de nafta 1993-2003 (la página la menciona).
    sens = (df.precio_alt / df.precio_nominal - 1)[(df.index >= "1993-03-01") & (df.index < "2004-01-01")] * 100

    # Tramos entre cambios de precio (fechas con precio distinto al anterior), antes del contraste.
    cambios = vig.precio_pesos_uy[vig.precio_pesos_uy.diff() != 0]
    largo = cambios.index.to_series().diff().dt.days
    largo = largo[cambios.index < ref.index[0]]
    fin = largo.idxmax()
    tramo_largo = {"desde": cambios.index[cambios.index.get_loc(fin) - 1].strftime("%Y-%m-%d"),
                   "hasta": fin.strftime("%Y-%m-%d"), "dias": int(largo.max())}

    # Saltos anuales del poder de compra (gráfico por defecto: desde el contraste con el IPC).
    corto = df[df.index >= ref.index[0]]
    vn = corto.precio_nominal.pct_change().dropna() * 100
    # Tolerancia: el promedio ponderado por días deja restos de redondeo (~1e-15) en meses sin cambio de precio.
    ajustes = {**ajustes_salariales(corto.ims_nominal), "nafta_meses_sin_cambio_pct": float((vn.abs() < 1e-9).mean() * 100),
               "nafta_meses_baja_pct": float((vn < -1e-9).mean() * 100)}

    ult = vig.iloc[-1]
    smn_vig = smn.iloc[-1]
    cifras = {
        "ultimo_mes": ultimo.strftime("%Y-%m"),
        "ventana_reciente": {"desde": u12.index[0].strftime("%Y-%m"), "hasta": ultimo.strftime("%Y-%m")},
        "precio_real_prom_reciente": u12.precio_real.mean(),
        "litros_smn_prom_reciente": u12.smn_real.mean() / u12.precio_real.mean(),
        "definicion_periodos": "cociente de promedios",
        "comparaciones": comparaciones,
        "por_anio": por_anio,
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
        "ajustes": ajustes,
        "anios_base": [int(a) for a in anual.index if anual.loc[a, ("precio_real", "count")] == 12],
        "anios_base_smn": [int(a) for a in anual.index if anual.loc[a, ("litros_smn", "count")] == 12],
    }

    log = log_descargas()
    salida = {
        "meta": {
            "generado": dt.date.today().isoformat(),
            "pesos_de": ultimo.strftime("%Y-%m"),
            "ipc_base_actual": IPC_BASE,   # desde la base 2022 el INE no publica precio medio: el contraste usa el índice
            "cadena_productos": [
                {"producto": nombre, "desde": vig[vig.producto_original == nombre].index.min().strftime("%Y-%m-%d"),
                 "hasta": vig[vig.producto_original == nombre].index.max().strftime("%Y-%m-%d")}
                for nombre in CADENA_NAFTA],
            "cambios_moneda": [
                {"fecha": "1975-07-01", "de": "pesos", "a": "nuevo peso (N$)", "equivalencia": 1000,
                 "norma": "Decreto-Ley 14.316 (16/12/1974), art. 1",
                 "url": "https://www.impo.com.uy/bases/decretos-ley/14316-1974/1",
                 "normas": [{"texto": "Decreto-Ley 14.316 (16/12/1974), art. 1",
                             "url": "https://www.impo.com.uy/bases/decretos-ley/14316-1974/1"}], "consultado": "2026-12-01"},
                {"fecha": "1993-03-01", "de": "nuevos pesos", "a": "peso uruguayo ($)", "equivalencia": 1000,
                 "norma": "Ley 16.226 (29/10/1991), art. 498 y Decreto 636/992, art. 1",
                 "url": "https://www.impo.com.uy/bases/decretos/636-1992/1",
                 "normas": [{"texto": "Ley 16.226 (29/10/1991), art. 498", "url": "https://www.impo.com.uy/bases/leyes/16226-1991/498"},
                            {"texto": "Decreto 636/992, art. 1", "url": "https://www.impo.com.uy/bases/decretos/636-1992/1"}],
                 "consultado": "2026-12-01"},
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
             "salario_real": sig(r.salario_real)}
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


# ------------------------------------------------------------------ Capítulo 03: alquiler
# Dos fuentes que NO se mezclan:
#  1) Serie larga: índice "alquiler" del IPC (INE), dic-2010 en adelante, empalmado en oct-2022 con
#     el método del INE (ver ipc_producto_empalme). Mide cuánto cambian los precios de los alquileres.
#  2) Panel de alquileres vigentes del INE (registros de garantías), en pesos corrientes:
#     serie "cerrada" (SGA + ANDA, nov-2019 a mar-2026) y serie "abierta" (más fuentes, media
#     recortada al 95 %, desde set-2025). Cobertura y método distintos: nunca se empalman ni se
#     comparan entre sí; cada una se compara solo consigo misma.
ANIOS_ALQ = (2011, 2020)       # el índice arranca en dic-2010: 2011 es el primer año completo
# Departamentos con "pocos contratos" en el mapa: los 12 con menos de 1.000 (el siguiente, Salto, tiene
# ~2.000). En la serie desde set-2025 sus promedios saltan hasta ~1,9 % en un mes; los demás, hasta ~1,2 %.
POCOS_CONTRATOS = 1000
GEO_TOLERANCIA = 0.003         # grados (~300 m): simplificación del mapa; a la escala de la página 1 px ≈ 0,01°
GEO_DECIMALES = 4              # ~10 m
BOLETINES_ALQ = [              # boletines técnicos del INE usados para verificar (cifras en chequeos.py)
    ("2025-09", "cerrada", "2025/IAI%20Alquileres%20Setiembre%202025.html"),
    ("2025-12", "cerrada", "2025/IAI%20Alquileres%20Diciembre%202025.html"),
    ("2026-03", "cerrada", "2026/IAI%20Alquileres%20Marzo%202026.html"),
    ("2026-06", "abierta", "2026/IAI%20Alquileres%20Junio%202026.html"),
    ("2026-07", "abierta", "2026/IAI%20Alquileres%20Julio%202026.html"),
]
URL_BOLETIN = "https://www5.ine.gub.uy/documents/Estad%C3%ADsticasecon%C3%B3micas/HTML/IAI/Alquileres/"
BOLETINES_CONSULTADO = "2026-12-02"   # última vez que se abrieron los 5 boletines (responden y coinciden)
# Nota web del INE que la página cita en Metodología (cuenta también las viviendas colectivas; control en chequeos.py).
NOTA_DESOCUPADAS = {"titulo": "Censo 2023: Viviendas desocupadas",
                    "url": "https://www.gub.uy/instituto-nacional-estadistica/comunicacion/noticias/censo-2023-viviendas-desocupadas"}


def _simplificar(pts, tol):
    """Douglas-Peucker iterativo sobre un anillo cerrado (conserva primer y último punto)."""
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    pila = [(0, len(pts) - 1)]
    while pila:
        a, b = pila.pop()
        (x1, y1), (x2, y2) = pts[a], pts[b]
        dx, dy = x2 - x1, y2 - y1
        n = (dx * dx + dy * dy) ** 0.5
        dmax, imax = 0.0, None
        for i in range(a + 1, b):
            x, y = pts[i]
            d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / n if n else ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5
            if d > dmax:
                dmax, imax = d, i
        if imax is not None and dmax > tol:
            keep[imax] = True
            pila += [(a, imax), (imax, b)]
    return [p for p, k in zip(pts, keep) if k]


def mapa_web():
    """Polígonos simplificados para la web. Anillo exterior en sentido horario (convención de d3-geo)."""
    with open(os.path.join(LIMPIOS, "departamentos.geojson"), encoding="utf-8") as f:
        g = json.load(f)
    feats = []
    for ft in g["features"]:
        anillo = ft["geometry"]["coordinates"][0]
        # El anillo es cerrado: se simplifica en dos mitades para no colapsar el primer punto.
        m = len(anillo) // 2
        s = _simplificar(anillo[:m + 1], GEO_TOLERANCIA)[:-1] + _simplificar(anillo[m:], GEO_TOLERANCIA)
        s = [[round(x, GEO_DECIMALES), round(y, GEO_DECIMALES)] for x, y in s]
        s = [p for i, p in enumerate(s) if i == 0 or p != s[i - 1]]
        assert s[0] == s[-1] and len(s) >= 4
        area2 = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(s, s[1:]))
        if area2 > 0:      # antihorario en lon/lat -> se invierte
            s = s[::-1]
        feats.append({"type": "Feature", "properties": {"codigo_depto": ft["properties"]["codigo_depto"],
                                                        "departamento": ft["properties"]["departamento"]},
                      "geometry": {"type": "Polygon", "coordinates": [s]}})
    return {"type": "FeatureCollection", "features": feats}


MOTIVOS_DESOCUPADA = ("uso_temporal", "alquiler_venta", "construccion", "ruinosa", "vacante", "ignorado")


def censo_por_depto():
    """Censo 2023 por departamento (de scripts/censo_microdatos.py; agregados, nunca microdatos).
    Tenencia: hogares particulares ponderados (W). Viviendas: recuento sin ponderar (el INE no las pondera).
    Devuelve {codigo_depto: campos}, con "00" = total país (suma de los 19)."""
    ten = pd.read_csv(os.path.join(LIMPIOS, "censo_tenencia_depto.csv"), dtype={"codigo_depto": str})
    viv = pd.read_csv(os.path.join(LIMPIOS, "censo_viviendas_depto.csv"), dtype={"codigo_depto": str})
    t = ten.pivot_table(index="codigo_depto", columns="tenencia", values="hogares", aggfunc="sum").fillna(0)
    v = viv.pivot_table(index="codigo_depto", columns="condicion", values="viviendas", aggfunc="sum").fillna(0)
    assert len(t) == 19 and len(v) == 19
    t.loc["00"], v.loc["00"] = t.sum(), v.sum()
    # Totales nacionales publicados por el INE (Cuadro 1 de hogares; Cuadro 3 del documento de microdatos).
    assert round(t.loc["00"].sum()) == 1_373_546 and round(t.loc["00", "inquilino"]) == 348_768
    assert v.loc["00"].sum() == 1_646_618
    salida = {}
    for c in t.index:
        hog, nviv = t.loc[c].sum(), v.loc[c].sum()
        desoc = {m: int(v.loc[c, f"desocupada_{m}"]) for m in MOTIVOS_DESOCUPADA}
        pct_t = {k: float(t.loc[c, k] / hog * 100) for k in ("propietario", "inquilino", "cooperativa", "ocupante", "sin_dato")}
        salida[c] = {
            "pct_inquilinos": pct_t["inquilino"], "pct_propietarios": pct_t["propietario"],
            "pct_desocupadas": sum(desoc.values()) / nviv * 100,
            "censo": {"hogares": int(round(hog)), "pct_tenencia": pct_t, "viviendas": int(nviv),
                      "ocupadas_ausentes": int(v.loc[c, "ocupada_ausentes"]), "desocupadas": desoc},
        }
    return salida


def alquiler():
    emp = leer("ipc_producto_empalme", ["fecha"])
    ipc = leer("ipc_general", ["fecha"]).set_index("fecha").indice
    tims = leer_salario(ipc)
    smn = leer("salario_minimo", ["fecha_vigencia"]).set_index("fecha_vigencia").importe_pesos_uy.sort_index()
    alq = leer("alquileres", ["fecha"])
    alq["codigo_depto"] = alq.codigo_depto.astype(int).map(lambda c: f"{c:02d}")

    # ---------------------------------------------------------------- 1) serie larga (IPC)
    ia = emp[emp.producto == "alquiler"].set_index("fecha").indice
    meses = ia.index[ia.index.isin(tims.index) & ia.index.isin(ipc.index)]
    assert len(pd.date_range(meses[0], meses[-1], freq="MS")) == len(meses)
    ultimo = meses[-1]
    df = pd.DataFrame({"ipc_alquiler": ia[meses], "ipc": ipc[meses], "salario_real": tims.salario_real[meses],
                       "ims_nominal": tims.ims_nominal[meses]})
    df["alquiler_real"] = df.ipc_alquiler / df.ipc          # en unidades de IPC; la web lo pasa a año base = 100
    u12 = df.loc[ultimo - pd.DateOffset(months=11):ultimo]
    assert len(u12) == 12
    anual = df[["alquiler_real", "salario_real"]].groupby(df.index.year).agg(["mean", "count"])

    def prom(col, anio):
        assert anual.loc[anio, (col, "count")] == 12, f"{col} {anio} incompleto"
        return anual.loc[anio, (col, "mean")]

    comparaciones = {}
    for a in ANIOS_ALQ:            # cociente de promedios, igual que los capítulos 01 y 02
        r_alq = u12.alquiler_real.mean() / prom("alquiler_real", a)
        r_sr = u12.salario_real.mean() / prom("salario_real", a)
        comparaciones[str(a)] = {"alquiler_real_var_pct": (r_alq - 1) * 100,
                                 "salario_real_var_pct": (r_sr - 1) * 100,
                                 "poder_compra_var_pct": (r_sr / r_alq - 1) * 100}
    # Selector de la Conclusión (7e): misma fórmula contra cada año completo del índice.
    por_anio = {str(a): {"poder_compra_var_pct": ((u12.salario_real.mean() / prom("salario_real", a))
                                                  / (u12.alquiler_real.mean() / prom("alquiler_real", a)) - 1) * 100}
                for a in anual.index if anual.loc[a, ("alquiler_real", "count")] == 12
                and anual.loc[a, ("salario_real", "count")] == 12}
    # Año de máximo del alquiler real (promedio anual, años completos): describe la trayectoria.
    completos = anual[anual[("alquiler_real", "count")] == 12][("alquiler_real", "mean")]
    pico = int(completos.idxmax())
    # Por qué el poder de compra salta una vez por año: variación mensual promedio, por mes del año, de los
    # salarios en pesos (IMS nominal) y del índice de alquiler, en todo el período del gráfico.
    va = df.ipc_alquiler.pct_change().dropna() * 100
    ajustes = {**ajustes_salariales(df.ims_nominal), "alquiler_var_media": float(va.mean()),
               "alquiler_meses_suba_pct": float((va > 0).mean() * 100)}

    # ---------------------------------------------------------------- 2) panel del INE
    smn_mes = lambda f: float(smn[smn.index <= f].iloc[-1])
    tot = alq[alq.codigo_depto == "00"].sort_values(["serie", "fecha"])
    panel = []
    for s, g in tot.groupby("serie"):
        fs = pd.date_range(g.fecha.min(), g.fecha.max(), freq="MS")
        assert list(g.fecha) == list(fs), f"serie {s}: meses faltantes"
        for _, r in g.iterrows():
            sm = smn_mes(r.fecha)
            panel.append({"serie": s, "mes": r.fecha.strftime("%Y-%m"), "precio": float(r.precio_promedio),
                          "contratos": int(r.contratos_vigentes), "smn": sm, "en_smn": float(r.precio_promedio) / sm})
    cerr = [p for p in panel if p["serie"] == "cerrada"]
    abie = [p for p in panel if p["serie"] == "abierta"]

    # Mapa: último mes de la serie abierta, por departamento, y variación contra 12 meses antes (misma serie).
    ab = alq[alq.serie == "abierta"]
    f_ult = ab.fecha.max()
    f_ant = f_ult - pd.DateOffset(months=12)
    assert (ab.fecha == f_ant).any(), "la serie abierta no tiene 12 meses atrás"
    sm_ult = smn_mes(f_ult)
    # Mayor variación mensual del precio (en valor absoluto) de cada departamento en la serie desde set-2025.
    saltos = ab.pivot(index="fecha", columns="departamento", values="precio_promedio").pct_change().abs().max() * 100
    u = ab[ab.fecha == f_ult].set_index("codigo_depto")
    a12 = ab[ab.fecha == f_ant].set_index("codigo_depto")
    total_contratos = u.loc["00", "contratos_vigentes"]
    deptos = [{"codigo_depto": c, "departamento": r.departamento, "precio": float(r.precio_promedio),
               "contratos": int(r.contratos_vigentes), "participacion_pct": float(r.contratos_vigentes / total_contratos * 100),
               "en_smn": float(r.precio_promedio / sm_ult),
               "precio_var12_pct": float((r.precio_promedio / a12.loc[c, "precio_promedio"] - 1) * 100),
               "pocos": bool(c != "00" and r.contratos_vigentes < POCOS_CONTRATOS),
               "max_salto_pct": float(saltos[r.departamento])}
              for c, r in u.iterrows()]
    censo = censo_por_depto()
    for d in deptos:
        d.update(censo[d["codigo_depto"]])
    # Montevideo e Interior (7e): rango de los otros 18 departamentos en el último mes (valores del mapa, sin cálculo nuevo).
    resto = [d for d in deptos if d["codigo_depto"] not in ("00", "01")]
    assert len(resto) == 18
    lo, hi = min(resto, key=lambda d: d["precio"]), max(resto, key=lambda d: d["precio"])
    interior = {"n_deptos": len(resto), "min": {"departamento": lo["departamento"], "precio": lo["precio"]},
                "max": {"departamento": hi["departamento"], "precio": hi["precio"]}}

    cifras = {
        "ipc": {"ultimo_mes": ultimo.strftime("%Y-%m"),
                "ventana_reciente": {"desde": u12.index[0].strftime("%Y-%m"), "hasta": ultimo.strftime("%Y-%m")},
                "comparaciones": comparaciones, "por_anio": por_anio, "anio_pico_alquiler_real": pico, "ajustes": ajustes,
                "anios_base": [int(a) for a in completos.index],
                "definicion_periodos": "cociente de promedios"},
        "panel": {"ultimo_mes": f_ult.strftime("%Y-%m"), "mes_12_antes": f_ant.strftime("%Y-%m"),
                  "smn_en_ultimo_mes": sm_ult, "interior": interior, "umbral_pocos_contratos": POCOS_CONTRATOS, "precio_total": float(u.loc["00", "precio_promedio"]),
                  "contratos_total": int(total_contratos), "en_smn_total": float(u.loc["00", "precio_promedio"] / sm_ult),
                  "precio_var12_pct_total": float((u.loc["00", "precio_promedio"] / a12.loc["00", "precio_promedio"] - 1) * 100),
                  "cerrada": {"desde": cerr[0]["mes"], "hasta": cerr[-1]["mes"], "en_smn_ini": cerr[0]["en_smn"],
                              "en_smn_fin": cerr[-1]["en_smn"], "contratos_fin": cerr[-1]["contratos"]},
                  "abierta": {"desde": abie[0]["mes"], "hasta": abie[-1]["mes"], "contratos_ini": abie[0]["contratos"]},
                  # Cobertura declarada por el INE en sus boletines (texto, no cálculo):
                  # (boletín de julio 2026, "Datos metodológicos"; estimación del INE con la ECH)
                  "cobertura": {"cerrada": "alrededor del 33,5 % de los contratos de alquiler de vivienda",
                                "abierta": "alrededor del 55,4 % del mercado en el primer semestre de 2025",
                                "aseguradoras": "Mapfre, Porto Seguros y Sancor Seguros"}},
    }

    # Control del mapa: área de cada polígono (simplificado) vs superficie del Censo 2023 (fórmula esférica).
    geo_web = mapa_web()
    sup = leer("censo_poblacion", []).assign(codigo_depto=lambda d: d.codigo_depto.map(lambda c: f"{int(c):02d}")).set_index("codigo_depto").area_km2

    def area_km2(r):
        rad = 3.141592653589793 / 180
        import math
        return abs(sum((x2 - x1) * rad * (2 + math.sin(y1 * rad) + math.sin(y2 * rad))
                       for (x1, y1), (x2, y2) in zip(r, r[1:]))) * 6371007.2 ** 2 / 2 / 1e6
    dif_area = max(abs(area_km2(f["geometry"]["coordinates"][0]) / sup[f["properties"]["codigo_depto"]] - 1) * 100
                   for f in geo_web["features"])
    assert dif_area < 3.5, f"un polígono difiere {dif_area:.1f} % de la superficie del Censo"

    log = log_descargas()
    salida = {
        "meta": {
            "generado": dt.date.today().isoformat(),
            "fuentes": [
                fuente(log, "IPC_por_producto_Pais_2011-2022_base2010.xls", "INE",
                       "IPC por producto, base diciembre 2010 (alquiler de vivienda principal; nafta, para el contraste con ANCAP)"),
                fuente(log, "IPC_por_producto_Pais_desde2022-11_base2022.xlsx", "INE",
                       "IPC por producto, base octubre 2022 (alquileres; nafta, para el contraste con ANCAP)"),
                fuente(log, "Alquileres_vigentes_precio_promedio_por_departamento_2019-2026_serie_cerrada.xlsx", "INE",
                       "Alquileres vigentes: precio promedio por departamento (serie cerrada)"),
                fuente(log, "Alquileres_vigentes_cantidad_por_departamento_2019-2026_serie_cerrada.xlsx", "INE",
                       "Alquileres vigentes: cantidad por departamento (serie cerrada)"),
                fuente(log, "Alquileres_vigentes_precio_promedio_por_departamento_desde2025-09.xlsx", "INE",
                       "Alquileres vigentes: precio promedio por departamento (desde setiembre 2025)"),
                fuente(log, "Alquileres_vigentes_cantidad_por_departamento_desde2025-09.xlsx", "INE",
                       "Alquileres vigentes: cantidad por departamento (desde setiembre 2025)"),
                fuente(log, "Limites_departamentales_IDE.geojson", "IDE Uruguay",
                       "Límites departamentales (escala 1:50.000, datos del 21/06/2019)"),
                fuente(log, "Censo2023_viviendas_por_area_y_tenencia.xlsx", "INE",
                       "Censo 2023: hogares particulares por tenencia de la vivienda (tabulado, control del total)"),
                fuente(log, "Censo2023_poblacion_superficie_densidad_por_departamento.xlsx", "INE",
                       "Censo 2023: población y superficie por departamento (control del área del mapa)"),
                *[{"organismo": "INE", "archivo": o["archivo"], "url": o["url_fuente"], "consultado": o["fecha_descarga"],
                   "titulo": f"Censo 2023: microdatos de {'personas' if 'personas' in o['archivo'] else 'viviendas'} "
                             f"(catálogo ANDA; solo se publican agregados por departamento)"}
                  for o in json.load(open(os.path.join(LIMPIOS, "censo_microdatos_origen.json"), encoding="utf-8"))],
            ],
            "boletines": [{"mes": m, "serie": s, "url": URL_BOLETIN + p, "consultado": BOLETINES_CONSULTADO}
                          for m, s, p in BOLETINES_ALQ],
            "nota_desocupadas": NOTA_DESOCUPADAS,
            "geo": {"tolerancia_grados": GEO_TOLERANCIA, "decimales": GEO_DECIMALES,
                    "dif_area_max_pct": dif_area},
            "ipc_base_actual": IPC_BASE,       # mes del cambio de canasta del IPC (y del rubro alquiler)
        },
        "cifras": cifras,
        "ipc": [{"mes": f.strftime("%Y-%m"), "ipc_alquiler": sig(r.ipc_alquiler), "ipc": sig(r.ipc), "ims_nominal": sig(r.ims_nominal),
                 "alquiler_real": sig(r.alquiler_real), "salario_real": sig(r.salario_real)} for f, r in df.iterrows()],
        "panel": panel,
        "departamentos": deptos,
    }
    for nombre, obj in (("alquiler.json", salida), ("departamentos.geojson", geo_web)):
        ruta = os.path.join(SALIDA, nombre)
        with open(ruta, "w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f, ensure_ascii=False, separators=(",", ":"), default=float)
            f.write("\n")
        print(f"Escrito {os.path.relpath(ruta, RAIZ)} ({os.path.getsize(ruta) / 1024:.0f} KB)")
    p = cifras["panel"]
    print(f"  Ajustes: {ajustes}")
    print(f"  Pocos contratos (<{POCOS_CONTRATOS}): " + ", ".join(f"{d['departamento']} {d['contratos']} (salto máx. {d['max_salto_pct']:.2f} %)" for d in deptos if d["pocos"]))
    print(f"  Panel (abierta) {p['ultimo_mes']}: ${p['precio_total']:.0f} = {p['en_smn_total']:.3f} salarios mínimos "
          f"(SMN ${p['smn_en_ultimo_mes']:.0f}); var 12 meses {p['precio_var12_pct_total']:+.2f} %")
    print(f"  Cerrada: {p['cerrada']['desde']} {p['cerrada']['en_smn_ini']:.3f} -> {p['cerrada']['hasta']} {p['cerrada']['en_smn_fin']:.3f} SMN")
    for a, c in comparaciones.items():
        print(f"  IPC vs {a}: alquiler real {c['alquiler_real_var_pct']:+.2f} %, salario real {c['salario_real_var_pct']:+.2f} %, "
              f"poder de compra en alquiler {c['poder_compra_var_pct']:+.2f} %  (pico del alquiler real: {pico})")


# ------------------------------------------------------------------ Capítulo 04: canasta
# Dos fuentes del INE que miden cosas distintas y no se mezclan:
#  1) IPC división 01 "Alimentos y bebidas no alcohólicas" (dic-2010 en adelante): cuánto cambian los
#     precios de la comida. Alimentos real = IPC 01 ÷ IPC general.
#  2) Canasta Básica Alimentaria (CBA) per cápita, metodología 2017 (ene-2016 en adelante), en pesos: el
#     valor de la línea de indigencia. Montevideo e Interior. La planilla de la metodología 2006 NO se usa en
#     la página (otra canasta); solo sirve de control en chequeos.py.
# El SIPC (precios por comercio y marca, MEF) queda fuera de la página: ver METODOLOGIA.md.
ANIOS_ALIM = (2011, 2020)      # IPC por división desde dic-2010: 2011 es el primer año completo
ANIO_CBA = 2016                # primer año completo de la CBA metodología 2017
ANIO_CBA_2 = 2020              # segunda comparación (conclusión). SMN 2020: un solo tramo, $16.300 desde el
                               # 1/1/2020 (Decreto 156/019, art. 2); el siguiente rige desde el 1/1/2021 (Decreto 360/020)
# Datos de la metodología 2017 del INE (Cuadro 4.1, ponderadores de mayo 2017, % del valor de la CBA).
# Texto citado en la página; chequeos.py controla que la suma de los 19 ponderadores dé 100.
CBA_PESOS_DOC = {"fuera_del_hogar": {"Montevideo": 10.296, "Interior": 11.247},
                 "alcohol": {"Montevideo": 1.986, "Interior": 1.205},
                 "kcal_dia": 2217, "productos_lista": 130, "valor_mayo_2017": {"Montevideo": 3369, "Interior": 2904}}
URL_MET_POBREZA = ("https://www5.ine.gub.uy/documents/Demograf%C3%ADayEESS/PDF/ECH/Pobreza/"
                   "Metodolog%C3%ADa%202017%20final%20v140525.pdf")


def canasta():
    div = leer("ipc_division", ["fecha"])
    ipc = leer("ipc_general", ["fecha"]).set_index("fecha").indice
    tims = leer_salario(ipc)
    smn = leer("salario_minimo", ["fecha_vigencia"]).set_index("fecha_vigencia").importe_pesos_uy.sort_index()
    cb = leer("canasta_basica_ine", ["fecha"])
    cb = cb[(cb.metodologia == 2017) & (cb.canasta == "cba")].pivot(index="fecha", columns="region", values="valor")
    assert not cb.isna().any().any() and len(pd.date_range(cb.index[0], cb.index[-1], freq="MS")) == len(cb)

    # ---------------------------------------------------------------- 1) IPC alimentos vs salario real
    ia = div[div.division.astype(int) == 1].set_index("fecha").indice     # el CSV se lee con "01" como número
    meses = ia.index[ia.index.isin(tims.index) & ia.index.isin(ipc.index)]
    assert len(pd.date_range(meses[0], meses[-1], freq="MS")) == len(meses)
    ultimo = meses[-1]
    df = pd.DataFrame({"ipc_alimentos": ia[meses], "ipc": ipc[meses], "salario_real": tims.salario_real[meses],
                       "ims_nominal": tims.ims_nominal[meses]})
    df["alimentos_real"] = df.ipc_alimentos / df.ipc
    u12 = df.loc[ultimo - pd.DateOffset(months=11):ultimo]
    assert len(u12) == 12
    anual = df[["alimentos_real", "salario_real"]].groupby(df.index.year).agg(["mean", "count"])

    def prom(col, anio):
        assert anual.loc[anio, (col, "count")] == 12, f"{col} {anio} incompleto"
        return anual.loc[anio, (col, "mean")]

    comparaciones = {}
    for a in ANIOS_ALIM:           # cociente de promedios, igual que los capítulos anteriores
        r_al = u12.alimentos_real.mean() / prom("alimentos_real", a)
        r_sr = u12.salario_real.mean() / prom("salario_real", a)
        comparaciones[str(a)] = {"alimentos_real_var_pct": (r_al - 1) * 100, "salario_real_var_pct": (r_sr - 1) * 100,
                                 "poder_compra_var_pct": (r_sr / r_al - 1) * 100}
    por_anio = {str(a): {"poder_compra_var_pct": ((u12.salario_real.mean() / prom("salario_real", a))
                                                  / (u12.alimentos_real.mean() / prom("alimentos_real", a)) - 1) * 100}
                for a in anual.index if anual.loc[a, ("alimentos_real", "count")] == 12
                and anual.loc[a, ("salario_real", "count")] == 12}
    completos = anual[anual[("alimentos_real", "count")] == 12][("alimentos_real", "mean")]
    va = df.ipc_alimentos.pct_change().dropna() * 100
    ajustes = {**ajustes_salariales(df.ims_nominal), "alimentos_var_media": float(va.mean())}

    # ---------------------------------------------------------------- 2) CBA en pesos y en salarios mínimos
    smn_mes = pd.Series([float(smn[smn.index <= f].iloc[-1]) for f in cb.index], index=cb.index)
    cba = pd.DataFrame({"mvd": cb["Montevideo"], "int": cb["Interior"], "smn": smn_mes, "ipc": ipc.reindex(cb.index)})
    assert not cba.ipc.isna().any()
    f_cba = cba.index[-1]
    c12 = cba.loc[f_cba - pd.DateOffset(months=11):f_cba]
    c0 = cba[cba.index.year == ANIO_CBA]
    c2 = cba[cba.index.year == ANIO_CBA_2]
    assert len(c12) == 12 and len(c0) == 12 and len(c2) == 12
    a12 = cba.loc[f_cba - pd.DateOffset(months=12)]
    ult = cba.loc[f_cba]
    reg = {}
    for k in ("mvd", "int"):
        reg[k] = {
            "cba": float(ult[k]), "pct_smn": float(ult[k] / ult.smn * 100),
            "horas_smn": float(ult[k] / (ult.smn / HORAS_MES)),
            "var12_pct": float((ult[k] / a12[k] - 1) * 100),
            # cociente de promedios: CBA promedio ÷ salario mínimo promedio, últimos 12 meses vs ANIO_CBA
            "pct_smn_reciente": float(c12[k].mean() / c12.smn.mean() * 100),
            "pct_smn_base": float(c0[k].mean() / c0.smn.mean() * 100),
            "pct_smn_2020": float(c2[k].mean() / c2.smn.mean() * 100),
            # Horas de salario mínimo (supuesto HORAS_MES): % del SMN × HORAS_MES / 100, mismos promedios
            "horas_smn_reciente": float(c12[k].mean() / c12.smn.mean() * HORAS_MES),
            "horas_smn_base": float(c0[k].mean() / c0.smn.mean() * HORAS_MES),
            "horas_smn_2020": float(c2[k].mean() / c2.smn.mean() * HORAS_MES),
            # CBA real (÷ IPC general): si la comida básica se encareció más o menos que el resto
            "cba_real_var_pct": float(((c12[k] / c12.ipc).mean() / (c0[k] / c0.ipc).mean() - 1) * 100),
        }
    ipc_var12 = float((ult.ipc / a12.ipc - 1) * 100)
    # Selector de la Conclusión (7e): horas de salario mínimo para la canasta de Montevideo en cada año completo
    # (cociente de promedios, igual que horas_smn_base y horas_smn_2020) y su variación contra los últimos 12 meses.
    horas_por_anio = {}
    for a, g in cba.groupby(cba.index.year):
        if len(g) == 12:
            h = float(g.mvd.mean() / g.smn.mean() * HORAS_MES)
            horas_por_anio[str(a)] = {"horas_smn": h, "var_pct": (reg["mvd"]["horas_smn_reciente"] / h - 1) * 100}
    # Montevideo e Interior (7e): diferencia del valor de la canasta por persona en el último mes.
    int_vs_mvd_pct = float((ult["int"] / ult["mvd"] - 1) * 100)

    cifras = {
        "ipc": {"ultimo_mes": ultimo.strftime("%Y-%m"),
                "ventana_reciente": {"desde": u12.index[0].strftime("%Y-%m"), "hasta": ultimo.strftime("%Y-%m")},
                "comparaciones": comparaciones, "por_anio": por_anio, "anio_pico_alimentos_real": int(completos.idxmax()),
                "anio_min_alimentos_real": int(completos.idxmin()), "ajustes": ajustes,
                "definicion_periodos": "cociente de promedios"},
        "cba": {"ultimo_mes": f_cba.strftime("%Y-%m"), "mes_12_antes": (f_cba - pd.DateOffset(months=12)).strftime("%Y-%m"),
                "anio_base": ANIO_CBA, "anio_2": ANIO_CBA_2, "desde": cba.index[0].strftime("%Y-%m"),
                "ventana_reciente": {"desde": c12.index[0].strftime("%Y-%m"), "hasta": f_cba.strftime("%Y-%m")},
                "smn": float(ult.smn), "smn_desde": smn[smn.index <= f_cba].index[-1].strftime("%Y-%m"),
                "horas_mes_supuesto": HORAS_MES, "ipc_var12_pct": ipc_var12,
                "horas_por_anio": horas_por_anio, "int_vs_mvd_pct": int_vs_mvd_pct, **reg},
        "doc": CBA_PESOS_DOC,
    }

    log = log_descargas()
    salida = {
        "meta": {
            "generado": dt.date.today().isoformat(),
            "fuentes": [
                fuente(log, "INE_CBA_LP_LI_percapita_metodologia2017_desde2016.xls", "INE",
                       "Líneas de pobreza e indigencia per cápita, Montevideo e Interior, metodología 2017"),
                fuente(log, "IPC_por_division_Pais_desde2010_base2022.xlsx", "INE",
                       "IPC por división, base octubre 2022 (Alimentos y bebidas no alcohólicas)"),
                fuente(log, "INE_pobreza_metodologia_2017.pdf", "INE",
                       "Líneas de pobreza, metodología 2017 (requerimiento calórico y ponderadores de la canasta)"),
            ],
            "metodologia_url": URL_MET_POBREZA,
            "ipc_base_actual": IPC_BASE,
        },
        "cifras": cifras,
        "ipc": [{"mes": f.strftime("%Y-%m"), "ipc_alimentos": sig(r.ipc_alimentos), "ipc": sig(r.ipc), "ims_nominal": sig(r.ims_nominal),
                 "alimentos_real": sig(r.alimentos_real), "salario_real": sig(r.salario_real)} for f, r in df.iterrows()],
        "cba": [{"mes": f.strftime("%Y-%m"), "mvd": sig(r.mvd), "int": sig(r["int"]), "smn": float(r.smn)} for f, r in cba.iterrows()],
    }
    ruta = os.path.join(SALIDA, "canasta.json")
    with open(ruta, "w", encoding="utf-8", newline="\n") as f:
        json.dump(salida, f, ensure_ascii=False, separators=(",", ":"), default=float)
        f.write("\n")
    print(f"Escrito {os.path.relpath(ruta, RAIZ)} ({os.path.getsize(ruta) / 1024:.0f} KB)")
    c = cifras["cba"]
    for k, n in (("mvd", "Montevideo"), ("int", "Interior")):
        r = c[k]
        print(f"  CBA {n} {c['ultimo_mes']}: ${r['cba']:.2f} = {r['pct_smn']:.2f} % del SMN (${c['smn']:.0f}) = {r['horas_smn']:.1f} h; "
              f"var 12m {r['var12_pct']:+.2f} % (IPC {ipc_var12:+.2f} %); % SMN {ANIO_CBA} {r['pct_smn_base']:.2f} -> "
              f"{r['pct_smn_reciente']:.2f}; CBA real {r['cba_real_var_pct']:+.2f} %")
    for a, x in comparaciones.items():
        print(f"  IPC vs {a}: alimentos real {x['alimentos_real_var_pct']:+.2f} %, salario real {x['salario_real_var_pct']:+.2f} %, "
              f"poder de compra en alimentos {x['poder_compra_var_pct']:+.2f} %")
    print(f"  Alimentos real: pico {cifras['ipc']['anio_pico_alimentos_real']}, mínimo {cifras['ipc']['anio_min_alimentos_real']}; ajustes {ajustes}")


# =============================================================================================== conclusión
# «05 · ¿Cuánto te alcanza hoy?»: una sola lista de filas, armada con claves de los cuatro JSON de arriba
# (ninguna cifra nueva salvo la variación de horas de la canasta, cociente de dos claves). chequeos.py
# resuelve cada clave, recalcula cada variación y controla signo y color de cada flecha.
# sentido = +1 si subir es mejora del poder de compra (salario, litros, poder de compra);
#           -1 si bajar es mejora (horas de trabajo para la canasta).
# Una comparación es {"anio", "fuente", "clave"} (variación % ya calculada en el capítulo) o
# {"anio", "fuente", "nuevo", "viejo"} (variación = nuevo ÷ viejo − 1). None = no hay dato comparable («—»).
FILAS_CONCLUSION = [
    {"id": "salario_real", "cap": "01", "ancla": "salario", "indicador": "Salario real promedio",
     "detalle": "índice del INE, julio 2008 = 100", "sentido": 1,
     "hoy": {"fuente": "salario_real.json", "clave": "cifras.salario_real_prom_reciente", "unidad": "indice"},
     "comp": [{"anio": 2010, "fuente": "salario_real.json", "clave": "cifras.comparaciones.2010.salario_real_var_pct"},
              {"anio": 2020, "fuente": "salario_real.json", "clave": "cifras.comparaciones.2020.salario_real_var_pct"}]},
    {"id": "smn_real", "cap": "01", "ancla": "salario", "indicador": "Salario mínimo real",
     "detalle": "en pesos de {pesos_de}", "sentido": 1,
     "hoy": {"fuente": "salario_real.json", "clave": "cifras.smn_real_prom_reciente", "unidad": "pesos"},
     "comp": [{"anio": 2010, "fuente": "salario_real.json", "clave": "cifras.comparaciones.2010.smn_real_var_pct"},
              {"anio": 2020, "fuente": "salario_real.json", "clave": "cifras.comparaciones.2020.smn_real_var_pct"}]},
    {"id": "litros_smn", "cap": "02", "ancla": "nafta", "indicador": "Litros de nafta súper por salario mínimo",
     "detalle": "por mes", "sentido": 1,
     "hoy": {"fuente": "nafta.json", "clave": "cifras.litros_smn_prom_reciente", "unidad": "litros"},
     "comp": [{"anio": 2010, "fuente": "nafta.json", "clave": "cifras.comparaciones.2010.litros_smn_var_pct",
               "valor_anio": "cifras.comparaciones.2010.litros_smn_prom_anio"},
              {"anio": 2020, "fuente": "nafta.json", "clave": "cifras.comparaciones.2020.litros_smn_var_pct",
               "valor_anio": "cifras.comparaciones.2020.litros_smn_prom_anio"}]},
    {"id": "nafta_poder", "cap": "02", "ancla": "nafta", "rubro": "nafta",
     "indicador": "Poder de compra del salario promedio en nafta", "detalle": "salario real ÷ precio real de la nafta súper",
     "sentido": 1, "hoy": None,
     "comp": [{"anio": 2010, "fuente": "nafta.json", "clave": "cifras.comparaciones.2010.poder_compra_var_pct"},
              {"anio": 2020, "fuente": "nafta.json", "clave": "cifras.comparaciones.2020.poder_compra_var_pct"}]},
    {"id": "alquiler_poder", "cap": "03", "ancla": "alquiler", "rubro": "alquiler",
     "indicador": "Poder de compra del salario promedio en alquiler", "detalle": "salario real ÷ índice de alquiler del IPC",
     "sentido": 1, "hoy": None,
     "comp": [{"anio": 2011, "fuente": "alquiler.json", "clave": "cifras.ipc.comparaciones.2011.poder_compra_var_pct"},
              {"anio": 2020, "fuente": "alquiler.json", "clave": "cifras.ipc.comparaciones.2020.poder_compra_var_pct"}]},
    {"id": "alquiler_garantia", "cap": "03", "ancla": "alquiler",
     "indicador": "Alquiler con garantía registrada, en % del salario mínimo", "detalle": "panel del INE (no es todo el mercado)",
     "sentido": -1,
     "hoy": {"fuente": "alquiler.json", "clave": "cifras.panel.en_smn_total", "unidad": "fraccion_pct",
             "mes": "cifras.panel.ultimo_mes"},
     "comp": [None, None]},
    {"id": "canasta_horas", "cap": "04", "ancla": "canasta",
     "indicador": "Canasta básica de alimentos (INE) en horas de salario mínimo",
     "detalle": "una persona, Montevideo; supuesto de {horas} horas por mes", "sentido": -1,
     "hoy": {"fuente": "canasta.json", "clave": "cifras.cba.mvd.horas_smn_reciente", "unidad": "horas"},
     "comp": [{"anio": 2016, "fuente": "canasta.json", "nuevo": "cifras.cba.mvd.horas_smn_reciente",
               "viejo": "cifras.cba.mvd.horas_smn_base", "valor_anio": "cifras.cba.mvd.horas_smn_base"},
              {"anio": 2020, "fuente": "canasta.json", "nuevo": "cifras.cba.mvd.horas_smn_reciente",
               "viejo": "cifras.cba.mvd.horas_smn_2020", "valor_anio": "cifras.cba.mvd.horas_smn_2020"}]},
    {"id": "alimentos_poder", "cap": "04", "ancla": "canasta", "rubro": "comida",
     "indicador": "Poder de compra del salario promedio en alimentos", "detalle": "salario real ÷ IPC de alimentos",
     "sentido": 1, "hoy": None,
     "comp": [{"anio": 2011, "fuente": "canasta.json", "clave": "cifras.ipc.comparaciones.2011.poder_compra_var_pct"},
              {"anio": 2020, "fuente": "canasta.json", "clave": "cifras.ipc.comparaciones.2020.poder_compra_var_pct"}]},
]
# Selector «Comparar con el año…» (7e): seis indicadores, cada uno con su variación contra cada año completo
# (la misma fórmula que la tabla de 2010 y 2020; chequeos.py controla que en esos años den lo mismo).
SELECTOR_CONCLUSION = [
    ("salario_real", "salario_real.json", "cifras.por_anio", "salario_real_var_pct"),
    ("smn_real", "salario_real.json", "cifras.por_anio", "smn_real_var_pct"),
    ("nafta_poder", "nafta.json", "cifras.por_anio", "poder_compra_var_pct"),
    ("alquiler_poder", "alquiler.json", "cifras.ipc.por_anio", "poder_compra_var_pct"),
    ("canasta_horas", "canasta.json", "cifras.cba.horas_por_anio", "var_pct"),
    ("alimentos_poder", "canasta.json", "cifras.ipc.por_anio", "poder_compra_var_pct"),
]
ATAJOS_SELECTOR = (2010, 2020)
MESES_LARGOS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
                "setiembre", "octubre", "noviembre", "diciembre"]
UMBRAL_ALGO_PCT = 5   # «algo más/menos» en el titular solo si todas las variaciones de ese grupo son menores a 5 %


def clave_json(obj, ruta):
    for p in ruta.split("."):
        obj = obj[p]
    return obj


def lista_y(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " y " + xs[-1]


def titular_conclusion(filas):
    """Titular armado solo con los signos de las filas con rubro (poder de compra del salario promedio)."""
    rub = [f for f in filas if f.get("rubro")]
    partes = []
    for i, inicio in ((0, "Hoy el salario rinde {} que a comienzos de la década de 2010"), (1, "Frente a 2020, rinde {}")):
        mas = [f["rubro"] for f in rub if f["comp"][i]["mejora"]]
        menos = [f for f in rub if not f["comp"][i]["mejora"]]
        algo = lambda grupo: "algo " if all(abs(f["comp"][i]["var_pct"]) < UMBRAL_ALGO_PCT for f in grupo) else ""
        if mas and menos:
            txt = inicio.format("más") + f" en {lista_y(mas)}, y {algo(menos)}menos en {lista_y([f['rubro'] for f in menos])}"
        elif mas:
            txt = inicio.format("más") + f" en {lista_y(mas)}"
        else:
            txt = inicio.format(f"{algo(menos)}menos") + f" en {lista_y([f['rubro'] for f in menos])}"
        partes.append(txt + ".")
    return " ".join(partes)


def conclusion():
    datos = {}
    for n in ("salario_real.json", "nafta.json", "alquiler.json", "canasta.json"):
        with open(os.path.join(SALIDA, n), encoding="utf-8") as f:
            datos[n] = json.load(f)
    S, A, C = datos["salario_real.json"]["cifras"], datos["alquiler.json"]["cifras"], datos["canasta.json"]["cifras"]
    ventanas = {(d["cifras"].get("ventana_reciente") or d["cifras"]["ipc"]["ventana_reciente"])["desde"] for d in datos.values()}
    assert len(ventanas) == 1, ventanas          # los cuatro capítulos usan la misma ventana de 12 meses
    assert C["cba"]["ventana_reciente"] == S["ventana_reciente"]
    filas = []
    for spec in FILAS_CONCLUSION:
        fila = {k: v for k, v in spec.items() if k not in ("hoy", "comp")}
        pd_ = datos["salario_real.json"]["meta"]["pesos_de"]
        fila["detalle"] = fila["detalle"].format(pesos_de=f"{MESES_LARGOS[int(pd_[5:7]) - 1]} de {pd_[:4]}",
                                                 horas=C["cba"]["horas_mes_supuesto"])
        h = spec["hoy"]
        if h:
            d = datos[h["fuente"]]
            fila["hoy"] = {**h, "valor": float(clave_json(d, h["clave"])) * (100 if h["unidad"] == "fraccion_pct" else 1),
                           "periodo": ({"mes": clave_json(d, h["mes"])} if "mes" in h else S["ventana_reciente"])}
        else:
            fila["hoy"] = None
        fila["comp"] = []
        for c in spec["comp"]:
            if c is None:
                fila["comp"].append(None)
                continue
            d = datos[c["fuente"]]
            v = (float(clave_json(d, c["clave"])) if "clave" in c
                 else (clave_json(d, c["nuevo"]) / clave_json(d, c["viejo"]) - 1) * 100)
            mejora = v * spec["sentido"] > 0
            fila["comp"].append({**c, "var_pct": v, "mejora": mejora, "color": "verde" if mejora else "rojo",
                                 "valor_anio": float(clave_json(d, c["valor_anio"])) if "valor_anio" in c else None})
        filas.append(fila)
    por_id = {f["id"]: f for f in filas}
    indicadores = []
    for id_, fuente_, clave, campo in SELECTOR_CONCLUSION:
        tabla = clave_json(datos[fuente_], clave)
        f = por_id[id_]
        indicadores.append({
            "id": id_, "fuente": fuente_, "clave": f"{clave}.<año>.{campo}",
            "var_pct": {a: float(v[campo]) for a, v in tabla.items() if campo in v},
            "valor_anio": ({a: float(v["horas_smn"]) for a, v in tabla.items()} if id_ == "canasta_horas" else None),
            "mejora": {a: bool(float(v[campo]) * f["sentido"] > 0) for a, v in tabla.items() if campo in v},
        })
    anios_sel = sorted({int(a) for i in indicadores for a in i["var_pct"]})
    assert all(a in anios_sel for a in ATAJOS_SELECTOR)
    selector = {"anios": anios_sel, "atajos": list(ATAJOS_SELECTOR), "inicial": ATAJOS_SELECTOR[0], "indicadores": indicadores}
    salida = {
        "meta": {"generado": dt.date.today().isoformat(), "pesos_de": datos["salario_real.json"]["meta"]["pesos_de"],
                 "regla_color": "verde = mejora del poder de compra; rojo = pérdida",
                 "umbral_algo_pct": UMBRAL_ALGO_PCT},
        "ventana_reciente": S["ventana_reciente"],
        "titular": titular_conclusion(filas),
        "filas": filas,
        "selector": selector,
        # Cifras sueltas que usan las frases (copiadas de los capítulos, con su clave de origen)
        "extra": {
            "panel_precio_total": A["panel"]["precio_total"], "panel_ultimo_mes": A["panel"]["ultimo_mes"],
            "cba_pct_smn_reciente": C["cba"]["mvd"]["pct_smn_reciente"], "cba_pct_smn_base": C["cba"]["mvd"]["pct_smn_base"],
            "cba_pct_smn_2020": C["cba"]["mvd"]["pct_smn_2020"], "cba_anio_base": C["cba"]["anio_base"],
            "horas_mes_supuesto": C["cba"]["horas_mes_supuesto"], "cba_desde": C["cba"]["desde"],
        },
    }
    ruta = os.path.join(SALIDA, "conclusion.json")
    with open(ruta, "w", encoding="utf-8", newline="\n") as f:
        json.dump(salida, f, ensure_ascii=False, indent=1, default=float)
        f.write("\n")
    print(f"Escrito {os.path.relpath(ruta, RAIZ)}")
    print(f"  Titular: {salida['titular']}")
    for fl in filas:
        cs = " | ".join("—" if c is None else f"{c['anio']}: {c['var_pct']:+.2f} % {c['color']}" for c in fl["comp"])
        print(f"  {fl['id']:<18} hoy {fl['hoy']['valor'] if fl['hoy'] else '—'} | {cs}")


if __name__ == "__main__":
    main()
    nafta()
    alquiler()
    canasta()
    conclusion()
