"""Pruebas de la interfaz web (Flask test client)."""
import pytest



def test_paginas_principales(cliente):
    for ruta in ("/", "/cuestionario", "/catalogo", "/catalogo?marca=Apple&orden=precio_desc", "/laptop/1", "/historial"):
        assert cliente.get(ruta).status_code == 200, ruta


def test_laptop_inexistente_da_404(cliente):
    respuesta = cliente.get("/laptop/9999")
    assert respuesta.status_code == 404
    assert "No encontramos esa página" in respuesta.get_data(as_text=True)


def test_pantalla_inicial_abre_el_wizard(cliente):
    html = cliente.post("/cuestionario", data={"nombre": "Ana", "edad": "20"}).get_data(as_text=True)
    assert "Hola, Ana" in html
    assert 'id="wizard-datos"' in html and 'data-pregunta="uso"' in html


def test_pantalla_inicial_valida_la_edad(cliente):
    respuesta = cliente.post("/cuestionario", data={"nombre": "Ana", "edad": "3"})
    assert respuesta.status_code == 400
    assert "La edad debe estar entre" in respuesta.get_data(as_text=True)


def test_recomendacion_se_muestra(cliente, formulario):
    datos = formulario(edad=22, uso="gaming", juegos=2, presupuesto=4, so="WINDOWS")
    html = cliente.post("/recomendar", data=datos).get_data(as_text=True)
    assert "Cómo se decidió" in html
    assert "RTX" in html                       # la ganadora para un gamer tiene GPU dedicada
    assert "Ana, para tu perfil gamer" in html
    for rol in ("Mejor match global", "Opción económica", "Para tu jornada", "Más potente"):
        assert rol in html
    assert "Perfil de búsqueda" in html


def test_formulario_invalido_vuelve_con_errores(cliente, formulario):
    respuesta = cliente.post("/recomendar", data=formulario(uso="nada"))
    assert respuesta.status_code == 400
    assert "Revisa las preguntas marcadas" in respuesta.get_data(as_text=True)


def test_sin_resultados_muestra_aviso(catalogo, formulario):
    from recomendador import create_app
    from recomendador.controller import RecomendadorController
    from recomendador.data import CatalogoEnMemoria, HistorialEnMemoria, PreguntasCSV
    sin_linux = CatalogoEnMemoria([l for l in catalogo if l.so != "LINUX"])
    app = create_app(RecomendadorController(sin_linux, HistorialEnMemoria(), PreguntasCSV()))
    respuesta = app.test_client().post("/recomendar", data=formulario(nivel_tecnico=3, so="LINUX"))
    assert respuesta.status_code == 200
    assert "No hay laptops con esos filtros" in respuesta.get_data(as_text=True)


def test_datos_personales_manipulados_vuelven_a_la_pantalla_inicial(cliente, formulario):
    respuesta = cliente.post("/recomendar", data=formulario(edad="abc"))
    assert respuesta.status_code == 400
    assert "Antes de empezar" in respuesta.get_data(as_text=True)


def test_historial_registra_consultas(cliente, formulario):
    cliente.post("/recomendar", data=formulario())
    html = cliente.get("/historial").get_data(as_text=True)
    assert "Tiempo promedio" in html


# ---------------------------------------------------------------- reacción animada
@pytest.mark.parametrize("modo, puntaje, esperada", [
    ("estricto", 0.95, "celebracion"), ("estricto", 0.6, "contento"), ("flexible", 0.7, "pensativo"),
    ("alternativas", 0.68, "triste"), ("sin_resultados", None, "llorando"),
])
def test_emocion_segun_el_resultado(modo, puntaje, esperada):
    from recomendador.ui import etiquetas
    assert etiquetas.emocion(modo, puntaje) == esperada
    gif, alt, frase, fuente = etiquetas.EMOCIONES[esperada]
    assert gif.endswith(".gif") and fuente.startswith("https://tenor.com/") and alt and frase


def test_resultado_muestra_la_reaccion(cliente, formulario):
    html = cliente.post("/recomendar", data=formulario()).get_data(as_text=True)
    assert 'class="reaccion reaccion-' in html and "media1.tenor.com" in html


def test_catalogo_filtra_por_tienda_y_enlaza(cliente):
    html = cliente.get("/catalogo?tienda=Plaza+Vea").get_data(as_text=True)
    assert "plazavea.com.pe" in html and "falabella.com.pe" not in html
    assert '<option value="Tiendamia"' in html
