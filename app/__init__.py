"""Aplicación web: compara cafeteras de cápsulas y de grano con datos de Mercado Libre."""
import json
import os
from pathlib import Path

import pandas as pd
from flask import Flask, jsonify, render_template, request

from scraping.limpieza import GRAMOS_POR_TAZA, comparar, resumen_costos, tabla_resumen

RAIZ = Path(__file__).resolve().parent.parent


def _entero(nombre, defecto, minimo=1, maximo=10):
    """Lee un parámetro entero de la URL y lo limita al rango permitido."""
    valor = request.args.get(nombre, defecto, type=int)
    return max(minimo, min(maximo, valor))


def _cop(valor):
    """Formato de pesos colombianos: 1299900 -> $1.299.900"""
    if valor is None or pd.isna(valor):
        return "-"
    return "$" + f"{valor:,.0f}".replace(",", ".")


def create_app(ruta_datos=None):
    app = Flask(__name__)

    # Configuración por variables de entorno
    ruta = Path(ruta_datos or os.environ.get("RUTA_DATOS", RAIZ / "datos"))
    gramos_taza = float(os.environ.get("GRAMOS_POR_TAZA", GRAMOS_POR_TAZA))
    version = os.environ.get("RENDER_GIT_COMMIT") or os.environ.get("APP_VERSION", "local")

    # Los datos se cargan y procesan una sola vez, al iniciar
    listados = pd.read_csv(ruta / "datos_beautifulsoup.csv")
    ruta_fichas = ruta / "fichas_selenium.json"
    fichas = json.loads(ruta_fichas.read_text(encoding="utf-8")) if ruta_fichas.exists() else []
    costos = resumen_costos(listados, gramos_taza)
    tabla = tabla_resumen(listados, gramos_taza)

    app.jinja_env.filters["cop"] = _cop

    @app.context_processor
    def contexto():
        return {"version": version}

    @app.get("/")
    def inicio():
        total = sum(fila["registros"] for fila in tabla)
        return render_template("index.html", costos=costos, tabla=tabla, total=total)

    @app.get("/calculadora")
    def calculadora():
        r = comparar(costos, _entero("personas", 2), _entero("tazas", 2))
        acumulado = [
            {
                "mes": m,
                "capsulas": r["maquina_capsulas"] + m * r["mes_capsulas"],
                "grano_molido": r["maquina_grano_molido"] + m * r["mes_grano_molido"],
            }
            for m in (0, 1, 3, 6, 12, 24)
        ]
        return render_template("calculadora.html", r=r, acumulado=acumulado)

    @app.get("/productos")
    def productos():
        return render_template("productos.html", fichas=fichas)

    @app.get("/api/costos")
    def api_costos():
        return jsonify(costos | {"gramos_por_taza": gramos_taza})

    @app.get("/api/comparar")
    def api_comparar():
        return jsonify(comparar(costos, _entero("personas", 2), _entero("tazas", 2)))

    @app.get("/salud")
    def salud():
        return jsonify(estado="ok", version=version, registros=len(listados))

    return app