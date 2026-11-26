"""Pruebas del paradigma lógico: cada regla infiere lo esperado."""
import pytest

from recomendador.logic_rules import reglas as lr
from recomendador.processor import extraer_hechos


@pytest.fixture
def base(catalogo, exigencias):
    return lambda p: lr.construir_base(p, catalogo, extraer_hechos(catalogo), exigencias)


@pytest.mark.parametrize("uso, perfil", [
    ("estudios", "ESTUDIANTE"), ("programacion", "PROGRAMADOR"), ("diseno", "CREATIVO"),
    ("gaming", "GAMER"), ("ingenieria", "INGENIERIA"), ("multimedia", "HOGAR"),
])
def test_uso_define_perfil_principal(catalogo, prefs, base, uso, perfil):
    assert lr.consultar_perfil_principal(base(prefs(uso=uso))) == perfil


def test_juegos_exigentes_agregan_perfil_gamer(catalogo, prefs, base):
    perfiles = lr.consultar_perfiles(base(prefs(uso="estudios", juegos=2)))
    assert ("GAMER", "juegos") in perfiles
    assert ("ESTUDIANTE", "uso") in perfiles


def test_requisitos_gamer_y_preferencias(catalogo, prefs, base):
    reqs = lr.consultar_requisitos(base(prefs(uso="gaming", almacenamiento=3)))
    pares = {(a, n) for a, n, _ in reqs}
    assert {("gpu", "alta"), ("cpu", "media"), ("almacenamiento", "alta")} <= pares


def test_se_conserva_el_requisito_mas_exigente(catalogo, prefs, base):
    # ESTUDIANTE exige batería media; bateria=5 exige batería alta -> queda alta
    reqs = lr.consultar_requisitos(base(prefs(uso="estudios", bateria=5)))
    assert [n for a, n, _ in reqs if a == "bateria"] == ["alta"]


def test_principiante_sin_preferencia_de_so_no_recibe_linux(catalogo, prefs, base):
    b = base(prefs(nivel_tecnico=1, so="indiferente"))
    permitidas = set(lr.consultar_permitidas(b))
    sistemas = {l.so for l in catalogo if l.id in permitidas}
    assert "LINUX" not in sistemas


def test_usuario_avanzado_si_puede_recibir_linux(catalogo, prefs, base):
    b = base(prefs(nivel_tecnico=3, so="indiferente"))
    permitidas = set(lr.consultar_permitidas(b))
    sistemas = {l.so for l in catalogo if l.id in permitidas}
    assert "LINUX" in sistemas


def test_so_explicito_restringe(catalogo, prefs, base):
    b = base(prefs(so="MACOS"))
    permitidas = set(lr.consultar_permitidas(b))
    assert {l.so for l in catalogo if l.id in permitidas} == {"MACOS"}


def test_marcas_excluidas_se_descartan(catalogo, prefs, base):
    b = base(prefs(marcas_excluidas=("HP", "Lenovo")))
    permitidas = set(lr.consultar_permitidas(b))
    marcas = {l.marca for l in catalogo if l.id in permitidas}
    assert marcas and not marcas & {"HP", "Lenovo"}


def test_aptas_e_incumplidas_particionan_las_permitidas(catalogo, prefs, exigencias):
    p = prefs(uso="gaming", juegos=2, presupuesto=5)
    inf = lr.inferir(p, catalogo, extraer_hechos(catalogo), exigencias)
    aptas, incumplidas = set(inf.aptas), set(inf.incumplimientos)
    assert aptas and not aptas & incumplidas
    assert aptas | incumplidas == set(inf.permitidas)


def test_toda_apta_cumple_cada_requisito(catalogo, prefs, exigencias):
    from recomendador.processor.transformaciones import hechos_de_laptop
    orden = ("baja", "media", "alta")
    p = prefs(uso="programacion", portabilidad=3, presupuesto=5)
    inf = lr.inferir(p, catalogo, extraer_hechos(catalogo), exigencias)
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


def test_requisitos_de_preguntas_tecnicas_vienen_del_arbol(prefs, base):
    reqs = lr.consultar_requisitos(base(prefs(uso="programacion", rama="tecnico", ram_min=32,
                                               cpu_gama="alta", horas_bateria="larga")))
    pares = {(a, n) for a, n, _ in reqs}
    assert {("ram", "alta"), ("cpu", "alta"), ("bateria", "alta")} <= pares


def test_adulto_mayor_exige_pantalla_media_por_su_etapa(prefs, base):
    reqs = lr.consultar_requisitos(base(prefs(edad=70, etapa="adulto_mayor", uso="multimedia")))
    assert ("pantalla", "media", "etapa") in reqs


def test_sin_exigencias_solo_quedan_las_del_perfil(catalogo, prefs):
    b = lr.construir_base(prefs(uso="gaming", almacenamiento=3), catalogo, extraer_hechos(catalogo))
    assert {a for a, _, _ in lr.consultar_requisitos(b)} == {"gpu", "cpu"}
