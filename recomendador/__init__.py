"""Sistema web de recomendación de laptops — enfoque multiparadigma."""
from __future__ import annotations

from flask import Flask

from recomendador.controller import RecomendadorController
from recomendador.data import repositorios_por_defecto


def create_app(controlador: RecomendadorController | None = None) -> Flask:
    app = Flask(__name__, static_folder=None)   # los estáticos los sirve el blueprint de ui
    if controlador is None:
        repos = repositorios_por_defecto()      # único punto donde se eligen las fuentes de datos
        controlador = RecomendadorController(repos.catalogo, repos.historial, repos.preguntas)
    app.extensions["recomendador"] = controlador

    from recomendador.ui.routes import bp
    app.register_blueprint(bp)
    return app
