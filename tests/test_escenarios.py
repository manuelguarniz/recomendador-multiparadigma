"""
Escenarios de usuarios completos (pruebas funcionales de punta a punta).
Cada escenario verifica una propiedad que la recomendación DEBE cumplir y el
modo esperado ("estricto": alguna laptop cumple todos los requisitos;
"flexible": ninguna los cumple y el sistema relaja los requisitos).
"""
import pytest

ESCENARIOS = [
    ("Gamer con buen presupuesto", "estricto",
     dict(edad=22, uso="gaming", juegos=2, presupuesto=4, prioridad="rendimiento", so="WINDOWS"),
     "GAMER", lambda l: l.gpu_score >= 80),
    ("Universitario que la lleva a diario", "estricto",
     dict(edad=20, uso="estudios", portabilidad=3, bateria=4, presupuesto=3),
     "ESTUDIANTE", lambda l: l.peso_kg <= 1.5 and l.bateria_horas >= 7),
    ("Adulto mayor con poco presupuesto", "estricto",
     dict(edad=68, uso="multimedia", nivel_tecnico=1, presupuesto=1, prioridad="valor"),
     "HOGAR", lambda l: l.precio <= 2000 and l.so != "LINUX"),
    ("Diseñador que quiere macOS", "estricto",
     dict(edad=30, uso="diseno", so="MACOS", presupuesto=5, almacenamiento=2),
     "CREATIVO", lambda l: l.so == "MACOS" and l.pantalla_score >= 8),
    ("Ingeniero que usa CAD", "estricto",
     dict(edad=35, uso="ingenieria", presupuesto=5, anios_uso=3),
     "INGENIERIA", lambda l: l.cpu_score >= 90 and l.gpu_score >= 25),
    ("Niño de 10 años para el colegio", "estricto",
     dict(nombre="Luis", edad=10, uso="estudios", presupuesto=2, carga="ligera", portabilidad=3,
          almacenamiento=1),
     "ESTUDIANTE", lambda l: l.precio <= 3500 and l.peso_kg <= 1.5 and l.so != "LINUX"),
    ("Programador que evita Apple", "estricto",
     dict(edad=28, uso="programacion", presupuesto=4, marcas_excluidas=["Apple"]),
     "PROGRAMADOR", lambda l: l.marca != "Apple" and l.ram_gb >= 16),
]


# El adulto mayor exige pantalla media o mejor. Con el catálogo ampliado ya hay una
# de menos de S/2000 que la cumple (ASUS Vivobook 16 de Tiendamia), así que es estricto.
# El modo flexible se cubre con el escenario del gamer de bajo presupuesto en evaluacion.py
# y en test_controller.py.

@pytest.mark.parametrize("nombre, modo, respuestas, perfil, condicion", ESCENARIOS, ids=[e[0] for e in ESCENARIOS])
def test_escenario(controlador, formulario, nombre, modo, respuestas, perfil, condicion):
    resultado = controlador.procesar(formulario(**respuestas))
    assert resultado.inferencia.perfil_principal == perfil
    assert resultado.modo == modo
    assert resultado.recomendaciones
    for rec in resultado.recomendaciones:
        assert condicion(rec.laptop), f"{nombre}: {rec.laptop.nombre} no cumple la condición"
