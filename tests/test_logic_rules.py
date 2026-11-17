"""Pruebas del paradigma lógico: cada regla infiere lo esperado."""
import pytest

from recomendador.logic_rules import reglas as lr
from recomendador.processor import extraer_hechos


def base(catalogo, p):
    return lr.construir_base(p, catalogo, extraer_hechos(catalogo))


@pytest.mark.parametrize("uso, perfil", [
    ("estudios", "ESTUDIANTE"), ("programacion", "PROGRAMADOR"), ("diseno", "CREATIVO"),
    ("gaming", "GAMER"), ("ingenieria", "INGENIERIA"), ("multimedia", "HOGAR"),
])
def test_uso_define_perfil_principal(catalogo, prefs, uso, perfil):
    assert lr.consultar_perfil_principal(base(catalogo, prefs(uso=uso))) == perfil


def test_juegos_exigentes_agregan_perfil_gamer(catalogo, prefs):
    perfiles = lr.consultar_perfiles(base(catalogo, prefs(uso="estudios", juegos=2)))
    assert ("GAMER", "juegos") in perfiles
    assert ("ESTUDIANTE", "uso") in perfiles


def test_requisitos_gamer_y_preferencias(catalogo, prefs):
    reqs = lr.consultar_requisitos(base(catalogo, prefs(uso="gaming", almacenamiento=3)))
    pares = {(a, n) for a, n, _ in reqs}
    assert {("gpu", "alta"), ("cpu", "media"), ("almacenamiento", "alta")} <= pares


def test_se_conserva_el_requisito_mas_exigente(catalogo, prefs):
    # ESTUDIANTE exige batería media; bateria=5 exige batería alta -> queda alta
    reqs = lr.consultar_requisitos(base(catalogo, prefs(uso="estudios", bateria=5)))
    assert [n for a, n, _ in reqs if a == "bateria"] == ["alta"]


def test_principiante_sin_preferencia_de_so_no_recibe_linux(catalogo, prefs):
    b = base(catalogo, prefs(nivel_tecnico=1, so="indiferente"))
    sistemas = {l.so for l in catalogo if l.id in lr.consultar_permitidas(b)}
    assert "LINUX" not in sistemas


def test_usuario_avanzado_si_puede_recibir_linux(catalogo, prefs):
    b = base(catalogo, prefs(nivel_tecnico=3, so="indiferente"))
    sistemas = {l.so for l in catalogo if l.id in lr.consultar_permitidas(b)}
    assert "LINUX" in sistemas


def test_so_explicito_restringe(catalogo, prefs):
    b = base(catalogo, prefs(so="MACOS"))
    assert {l.so for l in catalogo if l.id in lr.consultar_permitidas(b)} == {"MACOS"}


def test_marcas_excluidas_se_descartan(catalogo, prefs):
    b = base(catalogo, prefs(marcas_excluidas=("HP", "Lenovo")))
    marcas = {l.marca for l in catalogo if l.id in lr.consultar_permitidas(b)}
    assert marcas and not marcas & {"HP", "Lenovo"}


def test_aptas_e_incumplidas_particionan_las_permitidas(catalogo, prefs):
    p = prefs(uso="gaming", juegos=2, presupuesto=5)
    inf = lr.inferir(p, catalogo, extraer_hechos(catalogo))
    aptas, incumplidas = set(inf.aptas), set(inf.incumplimientos)
    assert aptas and not aptas & incumplidas
    assert aptas | incumplidas == set(inf.permitidas)


def test_toda_apta_cumple_cada_requisito(catalogo, prefs):
    from recomendador.processor.transformaciones import hechos_de_laptop
    orden = ("baja", "media", "alta")
    p = prefs(uso="programacion", portabilidad=3, presupuesto=5)
    inf = lr.inferir(p, catalogo, extraer_hechos(catalogo))
    for laptop in (l for l in catalogo if l.id in inf.aptas):
        niveles = {a: n for _, a, n in hechos_de_laptop(laptop)}
        for atributo, minimo, _ in inf.requisitos:
            assert orden.index(niveles[atributo]) >= orden.index(minimo)


def test_categorias_inferidas(catalogo):
    b = lr.construir_base(None, catalogo, extraer_hechos(catalogo))
    categorias = lr.consultar_categorias(b)
    rog = next(l for l in catalogo if "ROG" in l.modelo)
    air = next(l for l in catalogo if "Air 13" in l.modelo)
    basica = next(l for l in catalogo if "Aspire Go" in l.modelo)
    assert "Gaming" in categorias[rog.id]
    assert "Ultraportátil" in categorias[air.id]
    assert "Básica" in categorias[basica.id]
