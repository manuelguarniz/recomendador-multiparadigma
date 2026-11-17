import pytest

from recomendador import create_app
from recomendador.controller import RecomendadorController, RepositorioLaptops
from recomendador.modelos import Preferencias

RESPUESTAS_BASE = {
    "presupuesto": 3, "uso": "estudios", "etapa": "universitario", "prioridad": "equilibrio",
    "portabilidad": 2, "bateria": 3, "juegos": 0, "almacenamiento": 2, "nivel_tecnico": 2,
    "anios_uso": 2, "pantalla": "indiferente", "so": "indiferente",
}


@pytest.fixture
def catalogo():
    return RepositorioLaptops().listar()


@pytest.fixture
def prefs():
    """Fábrica: prefs(uso='gaming', juegos=2) -> Preferencias con el resto por defecto."""
    def crear(**cambios) -> Preferencias:
        excluidas = tuple(cambios.pop("marcas_excluidas", ()))
        return Preferencias(**{**RESPUESTAS_BASE, **cambios}, marcas_excluidas=excluidas)
    return crear


@pytest.fixture
def formulario():
    """Fábrica de formularios como los envía el navegador (todo en texto)."""
    def crear(**cambios) -> dict:
        return {k: str(v) for k, v in {**RESPUESTAS_BASE, **cambios}.items()}
    return crear


@pytest.fixture
def controlador():
    return RecomendadorController(RepositorioLaptops())


@pytest.fixture
def cliente(controlador):
    app = create_app(controlador)
    app.config["TESTING"] = True
    return app.test_client()
