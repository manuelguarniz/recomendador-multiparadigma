import pytest

from recomendador import create_app
from recomendador.controller import RecomendadorController
from recomendador.data import CatalogoJSON, HistorialEnMemoria, PreguntasJSON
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
}

# Respuestas ya resueltas (todas las preguntas + derivados), para probar processor y lógica.
RESPUESTAS_BASE = {
    "edad": 20, "etapa": "universitario", "uso": "estudios", "rama": "basico",
    "presupuesto": 3, "prioridad": "equilibrio", "nivel_tecnico": 2, "juegos": 0, "carga": "ligera",
    "virtualizacion": "no", "cpu_gama": "indiferente", "ram_min": 8, "portabilidad": 2,
    "peso_max": "indiferente", "bateria": 3, "horas_bateria": "corta", "gpu": "integrada",
    "almacenamiento": 2, "anios_uso": 2, "pantalla": "indiferente", "so": "indiferente",
}


@pytest.fixture(scope="session")
def arbol():
    return PreguntasJSON().arbol()


@pytest.fixture(scope="session")
def exigencias(arbol):
    return hechos_exigencias(arbol)


@pytest.fixture
def catalogo():
    return CatalogoJSON().listar()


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
    return RecomendadorController(CatalogoJSON(), HistorialEnMemoria(), PreguntasJSON())


@pytest.fixture
def cliente(controlador):
    app = create_app(controlador)
    app.config["TESTING"] = True
    return app.test_client()
