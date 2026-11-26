"""Pruebas del paradigma funcional: resultados correctos y funciones puras."""
import copy

import pytest

from recomendador.processor import ranking as rk
from recomendador.processor import transformaciones as tf


def test_prefiltrar_respeta_presupuesto_y_pantalla(catalogo, prefs):
    p = prefs(presupuesto=1, pantalla="15-16")
    resultado = tf.prefiltrar(catalogo, p)
    assert resultado
    assert all(l.precio <= 2000 and 15 <= l.pantalla_pulg <= 16.9 for l in resultado)


def test_presupuesto_maximo_no_filtra_por_precio(catalogo, prefs):
    assert len(tf.prefiltrar(catalogo, prefs(presupuesto=6))) == len(catalogo)
    assert all(l.precio <= 10000 for l in tf.prefiltrar(catalogo, prefs(presupuesto=5)))


@pytest.mark.parametrize("valor, esperado", [(10, "baja"), (60, "media"), (90, "alta")])
def test_nivel_por_umbrales(valor, esperado):
    assert tf.nivel(valor, 50, 90) == esperado


def test_portabilidad_es_inversa_al_peso():
    assert tf.nivel_portabilidad(1.2) == "alta"
    assert tf.nivel_portabilidad(1.9) == "media"
    assert tf.nivel_portabilidad(2.5) == "baja"


def test_extraer_hechos_genera_siete_por_laptop(catalogo):
    hechos = tf.extraer_hechos(catalogo)
    assert len(hechos) == 7 * len(catalogo)
    assert all(nivel in ("baja", "media", "alta") for _, _, nivel in hechos)


def test_componer_aplica_de_izquierda_a_derecha():
    assert tf.componer(lambda x: x + 1, lambda x: x * 10)(2) == 30


def test_consultar_catalogo_filtra_y_ordena(catalogo):
    apple = tf.consultar_catalogo(catalogo, marca="Apple", orden="precio_desc")
    precios = [l.precio for l in apple]
    assert {l.marca for l in apple} == {"Apple"}
    assert precios == sorted(precios, reverse=True)


@pytest.mark.parametrize("perfil", list(rk.PESOS_PERFIL))
def test_pesos_base_suman_uno(perfil):
    assert sum(rk.PESOS_PERFIL[perfil].values()) == pytest.approx(1.0)


def test_calcular_pesos_suma_uno_y_aplica_ajustes(arbol, prefs):
    base = rk.combinar_perfiles("ESTUDIANTE", ("ESTUDIANTE",))
    ajustes = tf.impactos_en_pesos(arbol, prefs(prioridad="valor").respuestas)
    ajustados = rk.calcular_pesos("ESTUDIANTE", ("ESTUDIANTE",), ajustes)
    assert sum(ajustados.values()) == pytest.approx(1.0)
    assert ajustados["precio"] > base["precio"]


def test_aplicar_ajustes_no_modifica_la_entrada(arbol, prefs):
    pesos = dict(rk.PESOS_PERFIL["GAMER"])
    copia = copy.deepcopy(pesos)
    rk.aplicar_ajustes(pesos, tf.impactos_en_pesos(arbol, prefs(juegos=2, prioridad="rendimiento").respuestas))
    assert pesos == copia


def test_rankear_es_determinista_y_ordenado(catalogo):
    pesos = rk.PESOS_PERFIL["GAMER"]
    primero = rk.rankear(catalogo, pesos, n=5)
    segundo = rk.rankear(catalogo, pesos, n=5)
    assert primero == segundo
    puntajes = [r.puntaje for r in primero]
    assert puntajes == sorted(puntajes, reverse=True)
    assert all(0 <= p <= 1 for p in puntajes)


def test_rankear_sin_candidatas_devuelve_vacio():
    assert rk.rankear((), rk.PESOS_PERFIL["HOGAR"]) == ()


def test_cada_incumplimiento_penaliza_el_puntaje(catalogo):
    pesos = rk.PESOS_PERFIL["HOGAR"]
    laptop = catalogo[0]
    sin = rk.rankear(catalogo, pesos, {}, n=len(catalogo))
    con = rk.rankear(catalogo, pesos, {laptop.id: (("gpu", "alta"), ("ram", "media"))}, n=len(catalogo))
    antes = next(r for r in sin if r.laptop.id == laptop.id).puntaje
    despues = next(r for r in con if r.laptop.id == laptop.id).puntaje
    assert despues == pytest.approx(antes * (1 - 2 * rk.PENALIZACION_POR_INCUMPLIMIENTO), abs=1e-3)


def test_razones_no_menciona_criterios_sin_variacion(catalogo):
    iguales = tuple(l for l in catalogo if l.ram_gb == 16)
    for r in rk.rankear(iguales, rk.PESOS_PERFIL["PROGRAMADOR"], n=len(iguales)):
        assert "ram" not in r.destacados


@pytest.mark.parametrize("edad, etapa", [(6, "escolar"), (14, "escolar"), (15, "universitario"),
                                         (40, "profesional"), (75, "adulto_mayor"), (120, None)])
def test_etapa_por_edad(arbol, edad, etapa):
    assert tf.etapa_por_edad(edad, arbol.rangos_edad) == etapa


def test_impactos_incluyen_respuestas_por_defecto(arbol, prefs):
    # escolar: 'prioridad' se salta y vale 'valor' por defecto -> precio +0.10
    assert ("precio", 0.10) in tf.impactos_en_pesos(arbol, prefs(prioridad="valor").respuestas)
    assert tf.impactos_en_pesos(arbol, prefs().respuestas) == ()


def test_pesos_agregados_suman_uno():
    agregados = rk.pesos_agregados(rk.PESOS_PERFIL["ESTUDIANTE"])
    assert set(agregados) == {"costo", "jornada", "especificaciones"}
    assert sum(agregados.values()) == pytest.approx(1.0)
    assert agregados["jornada"] == pytest.approx(0.35)


def test_recomendar_por_rol_cubre_los_4_roles_sin_repetir(catalogo):
    recs = rk.recomendar_por_rol(catalogo, rk.PESOS_PERFIL["PROGRAMADOR"])
    assert [r.roles for r in recs] == [("global",), ("costo",), ("jornada",), ("especificaciones",)]
    assert len({r.laptop.id for r in recs}) == 4


def test_cada_rol_elige_segun_su_criterio(catalogo):
    pesos = rk.PESOS_PERFIL["HOGAR"]
    recs = {r.roles[0]: r.laptop for r in rk.recomendar_por_rol(catalogo, pesos)}
    global_ = recs["global"]
    resto = [l for l in catalogo if l.id != global_.id]
    assert recs["costo"].precio == min(l.precio for l in resto)
    especificaciones = rk.recomendar_por_rol(catalogo, pesos)[3].laptop
    assert especificaciones.gpu_score >= 80


def test_la_opcion_economica_nunca_es_mas_cara_que_otra_recomendacion(catalogo):
    # Caso real: la ganadora global (Swift 14 AI, S/6199) ya era la más barata de las aptas
    trio = [l for l in catalogo if l.modelo in ("Swift 14 AI", "ThinkPad T14s Gen 6", "ThinkPad P14s Gen 6")]
    recs = rk.recomendar_por_rol(trio, rk.PESOS_PERFIL["PROGRAMADOR"])
    economica = next(r for r in recs if "costo" in r.roles)
    assert economica.laptop.precio == min(l.precio for l in trio)
    assert "global" in economica.roles


@pytest.mark.parametrize("perfil", ["HOGAR", "PROGRAMADOR", "GAMER", "CREATIVO"])
@pytest.mark.parametrize("desde, hasta", [(0, 10), (20, 40), (60, 90), (90, 108)])
def test_cada_rol_es_el_mejor_en_su_criterio_entre_las_recomendadas(catalogo, perfil, desde, hasta):
    candidatas = catalogo[desde:hasta]
    recs = rk.recomendar_por_rol(candidatas, rk.PESOS_PERFIL[perfil])
    economica = next(r for r in recs if "costo" in r.roles)
    assert economica.laptop.precio == min(l.precio for l in candidatas)


def test_con_pocas_laptops_los_roles_se_comparten(catalogo):
    dos = catalogo[:2]
    recs = rk.recomendar_por_rol(dos, rk.PESOS_PERFIL["HOGAR"])
    assert len(recs) == 2
    assert sorted(rol for r in recs for rol in r.roles) == sorted(("global", "costo", "jornada", "especificaciones"))


def test_recomendar_por_rol_sin_candidatas():
    assert rk.recomendar_por_rol((), rk.PESOS_PERFIL["HOGAR"]) == ()
