"""Pruebas de la capa de datos: implementaciones intercambiables y validación al cargar."""
import copy
import json

import pytest

from recomendador.controller import RecomendadorController
from recomendador.data import (
    CatalogoEnMemoria, CatalogoJSON, ErrorCatalogo, ErrorPreguntas, HistorialEnMemoria, PreguntasJSON,
    RepositorioCatalogo, RepositorioHistorial, RepositorioPreguntas, construir_arbol,
)
from recomendador.data.preguntas_json import RUTA_PREGUNTAS
from recomendador.modelos import RegistroConsulta


def test_implementaciones_cumplen_los_contratos():
    assert isinstance(CatalogoJSON(), RepositorioCatalogo)
    assert isinstance(HistorialEnMemoria(), RepositorioHistorial)
    assert isinstance(PreguntasJSON(), RepositorioPreguntas)


def test_el_controlador_funciona_con_otro_catalogo(catalogo, formulario):
    # Simula "otra base de datos": el resto del sistema no cambia
    solo_lenovo_y_asus = CatalogoEnMemoria([l for l in catalogo if l.marca in ("Lenovo", "ASUS")])
    ctrl = RecomendadorController(solo_lenovo_y_asus, HistorialEnMemoria(), PreguntasJSON())
    r = ctrl.procesar(formulario())
    assert r.total_catalogo == 10
    assert {rec.laptop.marca for rec in r.recomendaciones} <= {"Lenovo", "ASUS"}


def test_historial_asigna_numero_y_lista_del_mas_reciente(catalogo):
    from datetime import datetime
    h = HistorialEnMemoria()
    for perfil in ("GAMER", "HOGAR"):
        h.agregar(RegistroConsulta(0, datetime.now(), perfil, "estricto", None, 1.0))
    assert [(r.numero, r.perfil) for r in h.listar()] == [(2, "HOGAR"), (1, "GAMER")]


# ---------------------------------------------------------------- catálogo
def test_catalogo_archivo_inexistente(tmp_path):
    with pytest.raises(ErrorCatalogo):
        CatalogoJSON(tmp_path / "no_existe.json").listar()


def test_catalogo_exige_diez_items(tmp_path):
    registros = json.loads(CatalogoJSON()._ruta.read_text(encoding="utf-8"))[:5]
    ruta = tmp_path / "corto.json"
    ruta.write_text(json.dumps(registros), encoding="utf-8")
    with pytest.raises(ErrorCatalogo):
        CatalogoJSON(ruta).listar()


def test_catalogo_detecta_ids_repetidos(catalogo):
    with pytest.raises(ErrorCatalogo):
        CatalogoEnMemoria(list(catalogo) + [catalogo[0]])


# ---------------------------------------------------------------- árbol de preguntas
@pytest.fixture
def crudo():
    return json.loads(RUTA_PREGUNTAS.read_text(encoding="utf-8"))


def test_el_arbol_real_es_coherente():
    arbol = PreguntasJSON().arbol()
    assert arbol.preguntas[0].id == "uso"
    assert (arbol.edad_minima, arbol.edad_maxima) == (6, 100)


def test_arbol_con_id_repetido(crudo):
    crudo["preguntas"].append(copy.deepcopy(crudo["preguntas"][0]))
    with pytest.raises(ErrorPreguntas, match="repetido"):
        construir_arbol(crudo)


def test_arbol_con_condicion_sobre_pregunta_posterior(crudo):
    crudo["preguntas"][1]["condicion_activacion"] = [{"campo": "so", "en": ["WINDOWS"]}]
    crudo["preguntas"][1]["valor_por_defecto"] = 1
    with pytest.raises(ErrorPreguntas, match="antes de que esté respondido"):
        construir_arbol(crudo)


def test_arbol_con_pregunta_saltable_sin_defecto(crudo):
    del crudo["preguntas"][2]["valor_por_defecto"]       # 'prioridad' se salta para escolares
    with pytest.raises(ErrorPreguntas, match="valor_por_defecto"):
        construir_arbol(crudo)


def test_arbol_con_exigencia_invalida(crudo):
    crudo["preguntas"][0]["opciones"][0]["exige"] = [["turbo", "alta"]]
    with pytest.raises(ErrorPreguntas, match="exige"):
        construir_arbol(crudo)
