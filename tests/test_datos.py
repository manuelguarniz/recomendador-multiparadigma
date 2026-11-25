"""Pruebas de la capa de datos: implementaciones intercambiables y validación al cargar."""
import copy
import csv

import pytest

from recomendador.controller import RecomendadorController
from recomendador.data import (
    CatalogoEnMemoria, CatalogoCSV, ErrorCatalogo, ErrorPreguntas, HistorialEnMemoria, PreguntasCSV,
    RepositorioCatalogo, RepositorioHistorial, RepositorioPreguntas, construir_arbol,
)
from recomendador.data.preguntas_csv import leer_crudo
from recomendador.modelos import RegistroConsulta


def test_implementaciones_cumplen_los_contratos():
    assert isinstance(CatalogoCSV(), RepositorioCatalogo)
    assert isinstance(HistorialEnMemoria(), RepositorioHistorial)
    assert isinstance(PreguntasCSV(), RepositorioPreguntas)


def test_el_controlador_funciona_con_otro_catalogo(catalogo, formulario):
    # Simula "otra base de datos": el resto del sistema no cambia
    solo_lenovo_y_asus = CatalogoEnMemoria([l for l in catalogo if l.marca in ("Lenovo", "ASUS")])
    ctrl = RecomendadorController(solo_lenovo_y_asus, HistorialEnMemoria(), PreguntasCSV())
    r = ctrl.procesar(formulario())
    assert r.total_catalogo == len(solo_lenovo_y_asus.listar())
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
        CatalogoCSV(tmp_path / "no_existe.csv").listar()


def _copiar_catalogo(tmp_path, transformar):
    with CatalogoCSV()._ruta.open(encoding="utf-8", newline="") as f:
        filas = list(csv.reader(f))
    ruta = tmp_path / "catalogo.csv"
    with ruta.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(transformar(filas))
    return ruta


def test_catalogo_exige_diez_items(tmp_path):
    ruta = _copiar_catalogo(tmp_path, lambda filas: filas[:6])     # encabezado + 5 laptops
    with pytest.raises(ErrorCatalogo):
        CatalogoCSV(ruta).listar()


def test_catalogo_detecta_numero_invalido(tmp_path):
    def romper(filas):
        filas[1][filas[0].index("precio")] = "mil"
        return filas
    with pytest.raises(ErrorCatalogo, match="precio"):
        CatalogoCSV(_copiar_catalogo(tmp_path, romper)).listar()


def test_catalogo_csv_tipa_columnas_y_trae_links(catalogo):
    laptop = catalogo[-1]
    assert isinstance(laptop.precio, float) and isinstance(laptop.ram_gb, int)
    con_link = [l for l in catalogo if l.link_compra]
    assert len(con_link) >= 80
    assert all(l.link_compra.startswith("https://") for l in con_link)


def test_catalogo_detecta_ids_repetidos(catalogo):
    with pytest.raises(ErrorCatalogo):
        CatalogoEnMemoria(list(catalogo) + [catalogo[0]])


# ---------------------------------------------------------------- árbol de preguntas
@pytest.fixture
def crudo():
    return leer_crudo()


def test_el_arbol_real_es_coherente():
    arbol = PreguntasCSV().arbol()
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


def test_arbol_csv_condicion_mal_escrita(tmp_path):
    import shutil
    from recomendador.data.preguntas_csv import RUTA_PREGUNTAS
    carpeta = tmp_path / "preguntas"
    shutil.copytree(RUTA_PREGUNTAS, carpeta)
    ruta = carpeta / "preguntas.csv"
    ruta.write_text(ruta.read_text(encoding="utf-8").replace("etapa!=escolar", "etapa<>escolar", 1), encoding="utf-8")
    with pytest.raises(ErrorPreguntas, match="condición mal escrita"):
        PreguntasCSV(carpeta).arbol()


def test_respuesta_de_pregunta_inexistente(tmp_path):
    import shutil
    from recomendador.data.preguntas_csv import RUTA_PREGUNTAS
    carpeta = tmp_path / "preguntas"
    shutil.copytree(RUTA_PREGUNTAS, carpeta)
    with (carpeta / "respuestas.csv").open("a", encoding="utf-8") as f:
        f.write("no_existe,1,Uno,,,\n")
    with pytest.raises(ErrorPreguntas, match="no existe"):
        PreguntasCSV(carpeta).arbol()
