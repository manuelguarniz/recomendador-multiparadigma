"""
CAPA DE DATOS — contratos (interfaces) de acceso a datos.

El resto del sistema depende SOLO de estos Protocol, nunca de cómo se guardan
los datos. Para pasar de archivos JSON / memoria a una base de datos basta con
escribir clases que cumplan estos métodos y devolverlas en
`recomendador.data.repositorios_por_defecto()`; controller, processor,
logic_rules y ui no cambian.
"""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from recomendador.modelos import ArbolPreguntas, Laptop, RegistroConsulta


class ErrorDatos(Exception):
    """Los datos no existen o no son válidos (archivo, tabla, conexión...)."""


class ErrorCatalogo(ErrorDatos):
    """El catálogo de laptops no existe o tiene datos inválidos."""


class ErrorPreguntas(ErrorDatos):
    """El árbol de preguntas no existe o es incoherente."""


@runtime_checkable
class RepositorioCatalogo(Protocol):
    def listar(self) -> tuple[Laptop, ...]:
        """Todas las laptops (mínimo 10, ids únicos). Lanza ErrorCatalogo si no es posible."""
        ...

    def buscar(self, laptop_id: int) -> Laptop | None:
        ...


@runtime_checkable
class RepositorioHistorial(Protocol):
    def agregar(self, registro: RegistroConsulta) -> RegistroConsulta:
        """Guarda el registro y lo devuelve con su `numero` asignado (correlativo desde 1)."""
        ...

    def listar(self) -> tuple[RegistroConsulta, ...]:
        """Registros del más reciente al más antiguo."""
        ...


@runtime_checkable
class RepositorioPreguntas(Protocol):
    def arbol(self) -> ArbolPreguntas:
        """Árbol de preguntas validado. Lanza ErrorPreguntas si es incoherente."""
        ...
