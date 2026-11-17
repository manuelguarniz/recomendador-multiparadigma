"""
Interfaz web (Flask). Sólo traduce peticiones HTTP a llamadas del controlador
y resultados a plantillas; no contiene lógica de negocio.
"""
from __future__ import annotations

from flask import Blueprint, abort, current_app, render_template, request

from recomendador.controller import ErrorValidacion, RecomendadorController
from recomendador.processor import razones
from recomendador.ui import etiquetas

bp = Blueprint("ui", __name__, template_folder="templates", static_folder="static",
               static_url_path="/static")


def controlador() -> RecomendadorController:
    return current_app.extensions["recomendador"]


@bp.app_context_processor
def textos():
    return {"txt": etiquetas}


@bp.get("/")
def cuestionario():
    return render_template("cuestionario.html", valores=etiquetas.VALORES_INICIALES,
                           excluidas=[], marcas=controlador().marcas_disponibles(), errores={})


@bp.post("/recomendar")
def recomendar():
    try:
        resultado = controlador().procesar(request.form)
    except ErrorValidacion as error:
        valores = {**etiquetas.VALORES_INICIALES, **request.form.to_dict()}
        return render_template("cuestionario.html", valores=valores,
                               excluidas=request.form.getlist("marcas_excluidas"),
                               marcas=controlador().marcas_disponibles(),
                               errores=error.errores), 400
    return render_template("resultado.html", r=resultado, razones=razones,
                           categorias=resultado.inferencia.categorias)


@bp.get("/catalogo")
def catalogo():
    marca = request.args.get("marca", "")
    so = request.args.get("so", "")
    orden = request.args.get("orden", "precio_asc")
    ctrl = controlador()
    return render_template("catalogo.html", laptops=ctrl.catalogo(marca, so, orden),
                           categorias=ctrl.categorias(), marcas=ctrl.marcas_disponibles(),
                           sistemas=ctrl.sistemas_disponibles(),
                           filtro={"marca": marca, "so": so, "orden": orden})


@bp.get("/laptop/<int:laptop_id>")
def detalle(laptop_id: int):
    laptop = controlador().detalle(laptop_id)
    if laptop is None:
        abort(404)
    return render_template("detalle.html", l=laptop,
                           categorias=controlador().categorias().get(laptop_id, ()))


@bp.get("/historial")
def historial():
    ctrl = controlador()
    return render_template("historial.html", registros=ctrl.historial, stats=ctrl.estadisticas())


@bp.app_errorhandler(404)
def no_encontrado(_error):
    return render_template("error.html", titulo="No encontramos esa página",
                           mensaje="Revisa la dirección o vuelve al cuestionario."), 404
