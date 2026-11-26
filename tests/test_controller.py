"""Pruebas del paradigma imperativo/OO: validación, flujo, estado y errores."""
import pytest

from recomendador.controller import ErrorValidacion, RecomendadorController
from recomendador.data import CatalogoEnMemoria, HistorialEnMemoria, PreguntasCSV


def test_validacion_convierte_tipos(controlador, formulario):
    p = controlador.validar(formulario(presupuesto=4))
    assert p.presupuesto == 4 and p.valor("juegos") == 0 and p.etapa == "universitario"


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
    datos = formulario(marcas_excluidas=list(controlador.marcas_disponibles()))
    with pytest.raises(ErrorValidacion) as error:
        controlador.validar(datos)
    assert "marcas_excluidas" in error.value.errores


def test_modo_estricto(controlador, formulario):
    r = controlador.procesar(formulario(uso="estudios", presupuesto=3))
    assert r.modo == "estricto"
    assert all(rec.laptop.id in r.inferencia.aptas for rec in r.recomendaciones)
    assert all(not rec.incumplidos for rec in r.recomendaciones)


def test_cuatro_roles_cubiertos(controlador, formulario):
    r = controlador.procesar(formulario(presupuesto=5))
    roles = [rol for rec in r.recomendaciones for rol in rec.roles]
    assert sorted(roles) == sorted(("global", "costo", "jornada", "especificaciones"))
    assert r.recomendaciones[0].roles[0] == "global"


def test_modo_flexible_cuando_nadie_cumple_todo(controlador, formulario):
    # Gamer con presupuesto bajo: no hay RTX por menos de S/2000
    r = controlador.procesar(formulario(uso="gaming", juegos=2, presupuesto=1, so="WINDOWS"))
    assert r.modo == "flexible"
    assert r.recomendaciones and all(rec.incumplidos for rec in r.recomendaciones)
    assert r.alertas                          # presupuesto bajo + uso exigente


def test_alternativas_respetan_so_y_marcas(controlador, formulario):
    # No hay Mac por menos de S/2000: se relaja el presupuesto, no el sistema
    r = controlador.procesar(formulario(presupuesto=1, so="MACOS"))
    assert r.modo == "alternativas"
    assert r.recomendaciones and all(rec.laptop.so == "MACOS" for rec in r.recomendaciones)


def test_alternativas_no_incluyen_marcas_excluidas(controlador, formulario):
    # Las únicas 17" de menos de S/2000 son HP y ASUS: al excluirlas hay que ampliar filtros
    r = controlador.procesar(formulario(presupuesto=1, pantalla="17+", marcas_excluidas=["HP", "ASUS"]))
    assert r.modo == "alternativas"
    assert r.recomendaciones and all(rec.laptop.marca not in ("HP", "ASUS") for rec in r.recomendaciones)


def test_sin_resultados_si_el_catalogo_no_tiene_ese_so(catalogo, formulario):
    # Catálogo sin Linux: con SO=Linux no hay laptops ni dentro ni fuera del presupuesto
    sin_linux = CatalogoEnMemoria([l for l in catalogo if l.so != "LINUX"])
    ctrl = RecomendadorController(sin_linux, HistorialEnMemoria(), PreguntasCSV())
    r = ctrl.procesar(formulario(nivel_tecnico=3, so="LINUX"))
    assert r.modo == "sin_resultados" and r.recomendaciones == ()
    assert ctrl.historial[0].recomendada is None


def test_perfil_busqueda(controlador, formulario):
    r = controlador.procesar(formulario(so="WINDOWS", presupuesto=2, marcas_excluidas=["HP"]))
    pb = r.perfil_busqueda
    assert pb.sistemas_permitidos == ("WINDOWS",)
    assert "Apple" not in pb.marcas_permitidas and "HP" not in pb.marcas_permitidas
    assert pb.presupuesto_maximo == 3500
    assert sum(pb.pesos.values()) == pytest.approx(1.0, abs=1e-3)


def test_historial_y_estadisticas(controlador, formulario):
    assert controlador.estadisticas() == {"consultas": 0}
    controlador.procesar(formulario(uso="gaming", juegos=1))
    controlador.procesar(formulario(uso="estudios"))
    assert [h.numero for h in controlador.historial] == [2, 1]
    stats = controlador.estadisticas()
    assert stats["consultas"] == 2 and stats["tiempo_promedio_ms"] > 0


def test_el_historial_no_guarda_datos_personales(controlador, formulario):
    controlador.procesar(formulario(nombre="Ana"))
    registro = controlador.historial[0]
    assert "Ana" not in repr(registro)


def test_tiempos_por_etapa(controlador, formulario):
    r = controlador.procesar(formulario())
    assert set(r.tiempos_ms) == {"wizard_validacion", "funcional_filtrado", "logico_inferencia",
                                 "funcional_ranking", "total"}
