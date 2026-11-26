"""
Interfaz web (Flask). Sólo traduce peticiones HTTP a llamadas del controlador
y resultados a plantillas; no contiene lógica de negocio.
"""
from __future__ import annotations

from dataclasses import asdict

from flask import Blueprint, abort, current_app, render_template, request

from recomendador.controller import ErrorValidacion, RecomendadorController
from recomendador.processor import razones
from recomendador.ui import etiquetas

bp = Blueprint("ui", __name__, template_folder="templates", static_folder="static",
               static_url_path="/static")

CAMPOS_PERSONALES = ("nombre", "edad")
PLANTILLA_DATOS = "datos_personales.html"


def controlador() -> RecomendadorController:
    return current_app.extensions["recomendador"]


@bp.app_context_processor
def textos():
    return {"txt": etiquetas}


@bp.get("/")
@bp.get("/inicio")
def inicio():
    return render_template("inicio.html")


@bp.get("/cuestionario")
def cuestionario():
    """Pantalla inicial: nombre y edad."""
    return render_template(PLANTILLA_DATOS, valores={}, errores={}, **_limites_edad())


@bp.post("/cuestionario")
def empezar():
    """Valida nombre y edad y abre el wizard (una pregunta por pantalla)."""
    try:
        personales = controlador().datos_personales(request.form)
    except ErrorValidacion as error:
        return render_template(PLANTILLA_DATOS, valores=request.form.to_dict(),
                               errores=error.errores, **_limites_edad()), 400
    return _wizard(personales, valores={}, excluidas=[], errores={})


@bp.post("/recomendar")
def recomendar():
    ctrl = controlador()
    try:
        resultado = ctrl.procesar(request.form)
    except ErrorValidacion as error:
        if set(error.errores) & set(CAMPOS_PERSONALES):
            return render_template(PLANTILLA_DATOS, valores=request.form.to_dict(),
                                   errores=error.errores, **_limites_edad()), 400
        personales = ctrl.datos_personales(request.form)
        return _wizard(personales, valores=request.form.to_dict(),
                       excluidas=request.form.getlist("marcas_excluidas"), errores=error.errores), 400
    return render_template("resultado.html", r=resultado, razones=razones,
                           categorias=resultado.inferencia.categorias)


@bp.get("/catalogo")
def catalogo():
    marca = request.args.get("marca", "")
    so = request.args.get("so", "")
    orden = request.args.get("orden", "precio_asc")
    tienda = request.args.get("tienda", "")
    ctrl = controlador()
    return render_template("catalogo.html", laptops=ctrl.catalogo(marca, so, orden, tienda),
                           categorias=ctrl.categorias(), marcas=ctrl.marcas_disponibles(),
                           sistemas=ctrl.sistemas_disponibles(), tiendas=ctrl.tiendas_disponibles(),
                           filtro={"marca": marca, "so": so, "orden": orden, "tienda": tienda})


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


# ---------------------------------------------------------------------------
def _limites_edad() -> dict[str, int]:
    arbol = controlador().arbol()
    return {"edad_min": arbol.edad_minima, "edad_max": arbol.edad_maxima}


def _wizard(personales: dict, valores: dict, excluidas: list, errores: dict):
    ctrl = controlador()
    arbol = ctrl.arbol()
    # Lo que necesita wizard.js para evaluar las mismas reglas que el servidor
    datos_js = {
        "base": {"edad": personales["edad"], "etapa": personales["etapa"], "tono": personales["tono"]},
        "rama": {"campos": list(arbol.campos_rama), "tecnico_si": [asdict(c) for c in arbol.rama_tecnica_si]},
        "preguntas": [{**asdict(p), "condicion": [asdict(c) for c in p.condicion_completa]}
                      for p in arbol.preguntas],
        "alertas": [asdict(a) for a in arbol.alertas],
        "mapaMarcas": ctrl.mapa_marcas(),
        "errores": list(errores),
    }
    return render_template("cuestionario.html", arbol=arbol, personales=personales,
                           tono=personales["tono"], valores=valores, excluidas=excluidas,
                           errores=errores, marcas=ctrl.marcas_disponibles(), datos_js=datos_js)
