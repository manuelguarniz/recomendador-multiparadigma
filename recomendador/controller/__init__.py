"""Paradigma imperativo / OO: coordinación del flujo, validación y estado."""
from recomendador.controller.recomendador_controller import (
    OPCIONES, ErrorValidacion, RecomendadorController,
)
from recomendador.controller.repositorio import ErrorCatalogo, RepositorioLaptops

__all__ = ["OPCIONES", "ErrorValidacion", "RecomendadorController", "ErrorCatalogo", "RepositorioLaptops"]
