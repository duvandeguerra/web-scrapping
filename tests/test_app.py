import pytest

from app import create_app


@pytest.fixture
def cliente():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_salud(cliente):
    r = cliente.get("/salud")
    assert r.status_code == 200
    assert r.get_json()["estado"] == "ok"


@pytest.mark.parametrize("ruta", ["/", "/calculadora", "/productos"])
def test_paginas(cliente, ruta):
    assert cliente.get(ruta).status_code == 200


def test_api_costos(cliente):
    datos = cliente.get("/api/costos").get_json()
    assert datos["taza_capsulas"] > 0
    assert datos["taza_grano_molido"] > 0


def test_api_comparar(cliente):
    datos = cliente.get("/api/comparar?personas=2&tazas=2").get_json()
    assert datos["tazas_mes"] == 120


def test_parametros_fuera_de_rango(cliente):
    datos = cliente.get("/api/comparar?personas=99&tazas=-1").get_json()
    assert datos["personas"] == 10
    assert datos["tazas_por_persona"] == 1