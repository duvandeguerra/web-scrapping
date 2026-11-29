import pandas as pd
import pytest

from scraping.limpieza import (
    cantidad_capsulas,
    comparar,
    gramos,
    limpiar_capsulas,
    limpiar_grano,
    limpiar_maquinas,
    resumen_costos,
)
from scraping.parsers import leer_listados


@pytest.mark.parametrize(
    "titulo, esperado",
    [
        ("Pack Milk x 50 cápsulas de café original Nespresso", 50),
        ("Pack 3 x 10 Cápsulas Vertuo", 30),
        ("Cápsulas Nespresso Colombia x 10", 10),
        ("10 Cáps. Nespresso Original", 10),
        ("Café molido 500 g", None),
    ],
    ids=["x-50", "3x10", "al-final", "abreviado", "sin-capsulas"],
)
def test_cantidad_capsulas(titulo, esperado):
    assert cantidad_capsulas(titulo) == esperado


@pytest.mark.parametrize(
    "titulo, esperado",
    [
        ("Café en grano 500 g", 500),
        ("Café Especial 1 Kg Origen Huila", 1000),
        ("Café molido 2 x 250 gr", 500),
        ("Café en grano 1.000 g", 1000),
        ("Café en grano 2,5 kilos", 2500),
        ("Café especial origen Huila", None),
    ],
    ids=["gramos", "kilo", "multiplo", "miles", "decimal", "sin-peso"],
)
def test_gramos(titulo, esperado):
    assert gramos(titulo) == esperado


def _df(filas):
    return pd.DataFrame(filas, columns=["tipo", "titulo", "url", "precio"])


def test_maquinas_reclasifica_y_filtra():
    df = _df([
        ("maquina_grano_molido", "Cafetera Nespresso Essenza Mini", "u1", 450_000),
        ("maquina_grano_molido", "Cafetera Espresso Oster 15 bar", "u2", 500_000),
        ("maquina_capsulas", "Cafetera Espresso Oster 15 bar", "u2", 500_000),  # duplicada
        ("maquina_capsulas", "Portafiltro de repuesto para cafetera", "u3", 60_000),
        ("maquina_grano_molido", "Cafetera industrial 2 grupos", "u4", 22_000_000),
    ])
    m = limpiar_maquinas(df)
    assert list(m["url"]) == ["u1", "u2"]
    assert list(m["clase"]) == ["capsulas", "grano_molido"]


def test_costo_por_taza():
    df = _df([
        ("insumo_capsulas", "Pack x 50 cápsulas Nespresso", "c1", 175_000),
        ("insumo_capsulas", "Cápsulas reutilizables pack x 4", "c2", 40_000),
        ("insumo_grano", "Café en grano 500 g", "g1", 40_000),
        ("insumo_grano", "Café en grano 25 kilos", "g2", 900_000),
    ])
    assert limpiar_capsulas(df)["costo_taza"].tolist() == [3500]
    assert limpiar_grano(df, gramos_por_taza=8)["costo_taza"].tolist() == pytest.approx([640])

def test_capsulas_excluye_accesorios():
    """Regresión: accesorios con números en el título no deben contarse como cápsulas."""
    df = _df([
        ("insumo_capsulas", "Pack x 50 cápsulas Nespresso", "c1", 175_000),
        ("insumo_capsulas", "100 Sticker Foil Sello Aluminio Compatible Cápsulas", "c2", 25_000),
        ("insumo_capsulas", "Organizador De Cápsulas Para Nespresso x 40", "c3", 60_000),
        ("insumo_capsulas", "Cafetera Nespresso Citiz Negra", "c4", 650_000),
    ])
    assert limpiar_capsulas(df)["url"].tolist() == ["c1"]

COSTOS = {"taza_capsulas": 3000, "taza_grano_molido": 500,
          "maquina_capsulas": 400_000, "maquina_grano_molido": 700_000}


def test_comparar_familia():
    r = comparar(COSTOS, personas=2, tazas_por_persona=2)
    assert r["tazas_mes"] == 120
    assert r["mes_capsulas"] == 360_000
    assert r["mes_grano_molido"] == 60_000
    assert r["meses_equilibrio"] == 1.0


def test_comparar_casos_limite():
    assert comparar(COSTOS | {"maquina_grano_molido": 300_000})["meses_equilibrio"] == 0
    assert comparar(COSTOS | {"taza_grano_molido": 4000})["meses_equilibrio"] is None


def test_resumen_con_datos_reales():
    filas = leer_listados("html")
    if not filas:
        pytest.skip("no hay listados guardados")
    r = resumen_costos(pd.DataFrame(filas))
    for clave in ("n_maquinas_capsulas", "n_maquinas_grano_molido", "n_capsulas", "n_grano_molido"):
        assert r[clave] >= 5, clave