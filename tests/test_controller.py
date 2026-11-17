"""Pruebas del paradigma imperativo/OO: validación, flujo, estado y errores."""
import json

import pytest

from recomendador.controller import ErrorCatalogo, ErrorValidacion, RecomendadorController, RepositorioLaptops


def test_validacion_convierte_tipos(controlador, formulario):
    p = controlador.validar(formulario(presupuesto=4, juegos=2))
    assert p.presupuesto == 4 and p.juegos == 2


@pytest.mark.parametrize("cambio, campo", [
    ({"uso": "cocinar"}, "uso"),
    ({"presupuesto": "abc"}, "presupuesto"),
    ({"bateria": "9"}, "bateria"),
    ({"so": ""}, "so"),
])
def test_validacion_detecta_errores(controlador, formulario, cambio, campo):
    with pytest.raises(ErrorValidacion) as error:
        controlador.validar(formulario(**cambio))
    assert campo in error.value.errores


def test_no_se_pueden_excluir_todas_las_marcas(controlador, formulario):
    datos = {**formulario(), "marcas_excluidas": list(controlador.marcas_disponibles())}
    with pytest.raises(ErrorValidacion) as error:
        controlador.validar(datos)
    assert "marcas_excluidas" in error.value.errores


def test_modo_estricto(controlador, formulario):
    r = controlador.procesar(formulario(uso="estudios", presupuesto=3))
    assert r.modo == "estricto"
    assert all(rec.laptop.id in r.inferencia.aptas for rec in r.recomendaciones)
    assert all(not rec.incumplidos for rec in r.recomendaciones)


def test_modo_flexible_cuando_nadie_cumple_todo(controlador, formulario):
    # Gamer con presupuesto bajo: no hay RTX por menos de S/2000
    r = controlador.procesar(formulario(uso="gaming", juegos=2, presupuesto=1))
    assert r.modo == "flexible"
    assert r.recomendaciones and all(rec.incumplidos for rec in r.recomendaciones)


def test_sin_resultados(controlador, formulario):
    r = controlador.procesar(formulario(presupuesto=1, so="MACOS"))
    assert r.modo == "sin_resultados" and r.recomendaciones == ()


def test_historial_y_estadisticas(controlador, formulario):
    assert controlador.estadisticas() == {"consultas": 0}
    controlador.procesar(formulario(uso="gaming"))
    controlador.procesar(formulario(uso="estudios"))
    assert [h.numero for h in controlador.historial] == [2, 1]
    stats = controlador.estadisticas()
    assert stats["consultas"] == 2 and stats["tiempo_promedio_ms"] > 0


def test_tiempos_por_etapa(controlador, formulario):
    tiempos = controlador.procesar(formulario()).tiempos_ms
    assert set(tiempos) == {"funcional_filtrado", "logico_inferencia", "funcional_ranking", "total"}


def test_repositorio_archivo_inexistente(tmp_path):
    with pytest.raises(ErrorCatalogo):
        RepositorioLaptops(tmp_path / "no_existe.json").listar()


def test_repositorio_exige_diez_items(tmp_path, catalogo):
    from dataclasses import asdict
    ruta = tmp_path / "pocos.json"
    ruta.write_text(json.dumps([asdict(l) for l in catalogo[:5]]), encoding="utf-8")
    with pytest.raises(ErrorCatalogo):
        RepositorioLaptops(ruta).listar()


def test_repositorio_detecta_ids_repetidos(tmp_path, catalogo):
    from dataclasses import asdict
    registros = [asdict(l) for l in catalogo[:10]]
    registros[1]["id"] = registros[0]["id"]
    ruta = tmp_path / "repetidos.json"
    ruta.write_text(json.dumps(registros), encoding="utf-8")
    with pytest.raises(ErrorCatalogo):
        RecomendadorController(RepositorioLaptops(ruta)).catalogo()
