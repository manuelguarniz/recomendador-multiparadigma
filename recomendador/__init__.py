"""Sistema web de recomendación de laptops — enfoque multiparadigma."""
from __future__ import annotations

from flask import Flask

from recomendador.controller import RecomendadorController, RepositorioLaptops


def create_app(controlador: RecomendadorController | None = None) -> Flask:
    app = Flask(__name__, static_folder=None)   # los estáticos los sirve el blueprint de ui
    app.extensions["recomendador"] = controlador or RecomendadorController(RepositorioLaptops())

    from recomendador.ui.routes import bp
    app.register_blueprint(bp)
    return app
