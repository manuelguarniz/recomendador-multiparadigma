import pytest

from recomendador import create_app
from recomendador.controller import RecomendadorController
from recomendador.data import CatalogoCSV, HistorialEnMemoria, PreguntasCSV
from recomendador.modelos import Preferencias
from recomendador.processor import hechos_exigencias

# Formulario de una persona universitaria (rama básica) tal como lo envía el navegador.
FORMULARIO_BASE = {
    "nombre": "Ana", "edad": 20,
    "uso": "estudios", "presupuesto": 3, "prioridad": "equilibrio", "nivel_tecnico": 2,
    "carga": "ligera", "portabilidad": 2, "bateria": 3, "almacenamiento": 2, "anios_uso": 2,
    "pantalla": "indiferente", "so": "indiferente",
    # rama técnica (se ignoran si la persona cae en la rama básica)
    "virtualizacion": "no", "cpu_gama": "indiferente", "ram_min": 8, "peso_max": "indiferente",
    "horas_bateria": "corta", "gpu": "integrada",
    # preguntas que solo se activan en ciertos usos/etapas (valores neutros)
    "fluidez": "estandar", "streaming": "no", "multitarea": "pocas", "desarrollo": "web",
    "software_ingenieria": "calculo", "edicion": "fotos", "ia_local": "no", "calidad_pantalla": "normal",
    "clases_virtuales": "no", "uso_compartido": "no",
}

# Respuestas ya resueltas (todas las preguntas + derivados), para probar processor y lógica.
RESPUESTAS_BASE = {
    "edad": 20, "etapa": "universitario", "uso": "estudios", "rama": "basico",
    "presupuesto": 3, "prioridad": "equilibrio", "nivel_tecnico": 2, "juegos": 0, "carga": "ligera",
    "virtualizacion": "no", "cpu_gama": "indiferente", "ram_min": 8, "portabilidad": 2,
    "peso_max": "indiferente", "bateria": 3, "horas_bateria": "corta", "gpu": "integrada",
    "almacenamiento": 2, "anios_uso": 2, "pantalla": "indiferente", "so": "indiferente",
    "fluidez": "estandar", "streaming": "no", "multitarea": "pocas", "desarrollo": "web",
    "software_ingenieria": "calculo", "edicion": "fotos", "ia_local": "no", "calidad_pantalla": "normal",
    "clases_virtuales": "no", "uso_compartido": "no",
}


@pytest.fixture(scope="session")
def arbol():
    return PreguntasCSV().arbol()


@pytest.fixture(scope="session")
def exigencias(arbol):
    return hechos_exigencias(arbol)


@pytest.fixture
def catalogo():
    return CatalogoCSV().listar()


@pytest.fixture
def prefs():
    """Fábrica: prefs(uso='gaming', juegos=2) -> Preferencias con el resto por defecto."""
    def crear(**cambios) -> Preferencias:
        excluidas = tuple(cambios.pop("marcas_excluidas", ()))
        respuestas = {**RESPUESTAS_BASE, **cambios}
        return Preferencias(nombre="Ana", edad=respuestas["edad"], respuestas=tuple(respuestas.items()),
                            marcas_excluidas=excluidas)
    return crear


@pytest.fixture
def formulario():
    """Fábrica de formularios como los envía el navegador (todo en texto)."""
    def crear(**cambios) -> dict:
        return {k: (v if isinstance(v, list) else str(v)) for k, v in {**FORMULARIO_BASE, **cambios}.items()}
    return crear


@pytest.fixture
def controlador():
    return RecomendadorController(CatalogoCSV(), HistorialEnMemoria(), PreguntasCSV())


@pytest.fixture
def cliente(controlador):
    app = create_app(controlador)
    app.config["TESTING"] = True
    return app.test_client()
