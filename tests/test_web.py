"""Pruebas de la interfaz web (Flask test client)."""


def test_paginas_principales(cliente):
    for ruta in ("/", "/catalogo", "/catalogo?marca=Apple&orden=precio_desc", "/laptop/1", "/historial"):
        assert cliente.get(ruta).status_code == 200, ruta


def test_laptop_inexistente_da_404(cliente):
    respuesta = cliente.get("/laptop/9999")
    assert respuesta.status_code == 404
    assert "No encontramos esa página" in respuesta.get_data(as_text=True)


def test_recomendacion_se_muestra(cliente, formulario):
    html = cliente.post("/recomendar", data=formulario(uso="gaming", juegos=2, presupuesto=4)).get_data(as_text=True)
    assert "Cómo se decidió" in html
    assert "RTX" in html                       # la ganadora para un gamer tiene GPU dedicada
    assert "Gamer" in html


def test_formulario_invalido_vuelve_con_errores(cliente, formulario):
    respuesta = cliente.post("/recomendar", data=formulario(uso="nada"))
    assert respuesta.status_code == 400
    assert "Revisa las preguntas marcadas" in respuesta.get_data(as_text=True)


def test_historial_registra_consultas(cliente, formulario):
    cliente.post("/recomendar", data=formulario())
    html = cliente.get("/historial").get_data(as_text=True)
    assert "Tiempo promedio" in html
