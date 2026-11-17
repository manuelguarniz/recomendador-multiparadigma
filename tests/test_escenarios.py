"""
Escenarios de usuarios completos (pruebas funcionales de punta a punta).
Cada escenario verifica una propiedad que la recomendación DEBE cumplir y el
modo esperado ("estricto": alguna laptop cumple todos los requisitos;
"flexible": ninguna los cumple y el sistema relaja los requisitos).
"""
import pytest

ESCENARIOS = [
    ("Gamer con buen presupuesto", "estricto",
     dict(uso="gaming", juegos=2, presupuesto=4, prioridad="rendimiento", portabilidad=1),
     "GAMER", lambda l: l.gpu_score >= 80),
    ("Universitario que la lleva a diario", "estricto",
     dict(uso="estudios", portabilidad=3, bateria=4, presupuesto=3),
     "ESTUDIANTE", lambda l: l.peso_kg <= 1.5 and l.bateria_horas >= 7),
    ("Adulto mayor con poco presupuesto", "flexible",
     dict(uso="multimedia", etapa="adulto_mayor", nivel_tecnico=1, presupuesto=1, prioridad="valor"),
     "HOGAR", lambda l: l.precio <= 2000 and l.so != "LINUX"),
    ("Diseñador que quiere macOS", "estricto",
     dict(uso="diseno", so="MACOS", presupuesto=5, almacenamiento=2),
     "CREATIVO", lambda l: l.so == "MACOS" and l.pantalla_score >= 8),
    ("Ingeniero que usa CAD", "estricto",
     dict(uso="ingenieria", presupuesto=5, anios_uso=3, etapa="profesional"),
     "INGENIERIA", lambda l: l.cpu_score >= 90 and l.gpu_score >= 25),
    ("Programador que evita Apple", "estricto",
     dict(uso="programacion", nivel_tecnico=3, presupuesto=4, marcas_excluidas="Apple"),
     "PROGRAMADOR", lambda l: l.marca != "Apple" and l.ram_gb >= 16),
]


# El adulto mayor exige pantalla media o mejor, pero ninguna laptop de menos de
# S/2000 la tiene: el sistema debe pasar a modo flexible sin romper el presupuesto.

@pytest.mark.parametrize("nombre, modo, respuestas, perfil, condicion", ESCENARIOS, ids=[e[0] for e in ESCENARIOS])
def test_escenario(controlador, formulario, nombre, modo, respuestas, perfil, condicion):
    resultado = controlador.procesar(formulario(**respuestas))
    assert resultado.inferencia.perfil_principal == perfil
    assert resultado.modo == modo
    assert resultado.recomendaciones
    for rec in resultado.recomendaciones:
        assert condicion(rec.laptop), f"{nombre}: {rec.laptop.nombre} no cumple la condición"
