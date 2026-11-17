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
    assert len(tf.prefiltrar(catalogo, prefs(presupuesto=5))) == len(catalogo)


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


def test_calcular_pesos_suma_uno_y_aplica_ajustes(prefs):
    base = rk.combinar_perfiles("ESTUDIANTE", ("ESTUDIANTE",))
    ajustados = rk.calcular_pesos("ESTUDIANTE", ("ESTUDIANTE",), prefs(prioridad="valor"))
    assert sum(ajustados.values()) == pytest.approx(1.0)
    assert ajustados["precio"] > base["precio"]


def test_aplicar_ajustes_no_modifica_la_entrada(prefs):
    pesos = dict(rk.PESOS_PERFIL["GAMER"])
    copia = copy.deepcopy(pesos)
    rk.aplicar_ajustes(pesos, prefs(juegos=2, prioridad="rendimiento"))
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
