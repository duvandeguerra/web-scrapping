"""Limpieza de los datos extraídos y cálculo del costo por taza.

Reglas:
- Se eliminan publicaciones repetidas (misma URL).
- Las máquinas se reclasifican por el título (cápsulas o grano/molido) y se descartan
  accesorios y precios fuera de rango.
- En los insumos se lee del título la cantidad (cápsulas o gramos) para calcular
  el costo de una taza.
"""
import re

import pandas as pd

GRAMOS_POR_TAZA = 8  # gramos de café por espresso (supuesto, configurable)

PALABRAS_CAPSULA = ("cápsula", "capsula", "nespresso", "dolce gusto", "vertuo", "tassimo", "k-fee")
PALABRAS_ACCESORIO = ("repuesto", "accesorio", "portafiltro", "jarra", "soporte", "dispensador",
                      "organizador", "funda", "reutilizable", "recargable", "industrial",
                      "sticker", "sello", "tapas")
RANGO_MAQUINA = (100_000, 5_000_000)   # pesos
RANGO_COSTO_CAPSULA = (500, 6_000)     # pesos por cápsula
RANGO_GRAMOS = (100, 2_500)            # presentaciones de hogar
RANGO_PRECIO_KG = (15_000, 300_000)    # pesos por kilo

_UNIDAD_PESO = r"(kg|kilos?|kilogramos?|gramos|grs?|g)\b"


def _contiene(serie, palabras):
    texto = serie.fillna("").str.lower()
    return texto.apply(lambda t: any(p in t for p in palabras)).astype(bool)


def _numero(texto):
    """'1.000' -> 1000 ; '2,5' -> 2.5 ; '500' -> 500"""
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", texto):
        return float(texto.replace(".", ""))
    return float(texto.replace(",", "."))


def cantidad_capsulas(titulo):
    """Número de cápsulas indicado en el título, o None."""
    t = (titulo or "").lower()
    m = re.search(r"(\d{1,2})\s*x\s*(\d{1,3})\s*c[aá]psulas", t)   # "3 x 10 cápsulas"
    if m:
        return int(m[1]) * int(m[2])
    m = re.search(r"(\d{1,3})\s*(?:c[aá]psulas|c[aá]ps\b|unidades|und\b|uds\b)", t)
    if m:
        return int(m[1])
    m = re.search(r"\bx\s*(\d{1,3})\b", t)                          # "pack x 50"
    return int(m[1]) if m else None


def gramos(titulo):
    """Peso en gramos indicado en el título, o None."""
    t = (titulo or "").lower()
    m = re.search(r"(\d{1,2})\s*x\s*(\d+(?:[.,]\d+)?)\s*" + _UNIDAD_PESO, t)   # "2 x 250 g"
    if m:
        multiplo, numero, unidad = int(m[1]), m[2], m[3]
    else:
        m = re.search(r"(\d+(?:[.,]\d+)?)\s*" + _UNIDAD_PESO, t)
        if not m:
            return None
        multiplo, numero, unidad = 1, m[1], m[2]
    valor = _numero(numero) * multiplo
    return valor * 1000 if unidad.startswith("k") else valor


def limpiar_maquinas(df):
    m = df[df["tipo"].str.startswith("maquina")].drop_duplicates("url")
    es_maquina = m["titulo"].fillna("").str.lower().str.contains("cafetera|máquina|maquina")
    m = m[es_maquina
          & ~_contiene(m["titulo"], PALABRAS_ACCESORIO)
          & m["precio"].between(*RANGO_MAQUINA)].copy()
    m["clase"] = ["capsulas" if any(p in t for p in PALABRAS_CAPSULA) else "grano_molido"
                  for t in m["titulo"].fillna("").str.lower()]
    return m


def limpiar_capsulas(df):
    c = df[df["tipo"] == "insumo_capsulas"].drop_duplicates("url")
    c = c[~_contiene(c["titulo"], PALABRAS_ACCESORIO + ("cafetera",))].copy()
    c["unidades"] = pd.to_numeric(c["titulo"].apply(cantidad_capsulas), errors="coerce")
    c["costo_taza"] = c["precio"] / c["unidades"]
    return c[c["costo_taza"].between(*RANGO_COSTO_CAPSULA)].copy()


def limpiar_grano(df, gramos_por_taza=GRAMOS_POR_TAZA):
    g = df[df["tipo"] == "insumo_grano"].drop_duplicates("url")
    g = g[~_contiene(g["titulo"], PALABRAS_CAPSULA + ("cafetera",))].copy()
    g["gramos"] = pd.to_numeric(g["titulo"].apply(gramos), errors="coerce")
    g["precio_kg"] = g["precio"] / g["gramos"] * 1000
    g = g[g["gramos"].between(*RANGO_GRAMOS) & g["precio_kg"].between(*RANGO_PRECIO_KG)].copy()
    g["costo_taza"] = g["precio"] / g["gramos"] * gramos_por_taza
    return g


def _mediana(serie):
    return round(float(serie.median())) if len(serie) else None


def resumen_costos(df, gramos_por_taza=GRAMOS_POR_TAZA):
    maq = limpiar_maquinas(df)
    cap = limpiar_capsulas(df)
    gra = limpiar_grano(df, gramos_por_taza)
    return {
        "maquina_capsulas": _mediana(maq.loc[maq["clase"] == "capsulas", "precio"]),
        "maquina_grano_molido": _mediana(maq.loc[maq["clase"] == "grano_molido", "precio"]),
        "taza_capsulas": _mediana(cap["costo_taza"]),
        "taza_grano_molido": _mediana(gra["costo_taza"]),
        "n_maquinas_capsulas": int((maq["clase"] == "capsulas").sum()),
        "n_maquinas_grano_molido": int((maq["clase"] == "grano_molido").sum()),
        "n_capsulas": len(cap),
        "n_grano_molido": len(gra),
    }


def tabla_resumen(df, gramos_por_taza=GRAMOS_POR_TAZA):
    maq = limpiar_maquinas(df)
    cap = limpiar_capsulas(df)
    gra = limpiar_grano(df, gramos_por_taza)
    grupos = {
        "Máquinas de cápsulas": maq.loc[maq["clase"] == "capsulas", "precio"],
        "Máquinas de grano o molido": maq.loc[maq["clase"] == "grano_molido", "precio"],
        "Cápsulas: costo por taza": cap["costo_taza"],
        "Grano o molido: costo por taza": gra["costo_taza"],
    }
    return [{
        "categoria": nombre,
        "registros": int(s.count()),
        "mediana": _mediana(s),
        "minimo": round(float(s.min())) if len(s) else None,
        "maximo": round(float(s.max())) if len(s) else None,
    } for nombre, s in grupos.items()]


def comparar(costos, personas=2, tazas_por_persona=2, dias_mes=30):
    """Gasto de una familia con cada tipo de cafetera."""
    tazas_mes = personas * tazas_por_persona * dias_mes
    mes_cap = tazas_mes * costos["taza_capsulas"]
    mes_gra = tazas_mes * costos["taza_grano_molido"]
    ahorro_mes = mes_cap - mes_gra
    diferencia_maquina = costos["maquina_grano_molido"] - costos["maquina_capsulas"]
    if ahorro_mes <= 0:
        equilibrio = None          # el grano no ahorra: nunca se recupera
    elif diferencia_maquina <= 0:
        equilibrio = 0             # la máquina de grano ya es más barata
    else:
        equilibrio = round(diferencia_maquina / ahorro_mes, 1)
    return {
        "personas": personas,
        "tazas_por_persona": tazas_por_persona,
        "tazas_mes": tazas_mes,
        "mes_capsulas": round(mes_cap),
        "mes_grano_molido": round(mes_gra),
        "ahorro_mes": round(ahorro_mes),
        "maquina_capsulas": costos["maquina_capsulas"],
        "maquina_grano_molido": costos["maquina_grano_molido"],
        "primer_ano_capsulas": round(costos["maquina_capsulas"] + 12 * mes_cap),
        "primer_ano_grano_molido": round(costos["maquina_grano_molido"] + 12 * mes_gra),
        "meses_equilibrio": equilibrio,
    }