"""
CAPA DE DATOS — único lugar que sabe dónde y cómo se guardan los datos.

Para integrar una base de datos:
  1. Escribir clases que cumplan los Protocol de `interfaces.py`
     (p. ej. `CatalogoSQL`, `HistorialSQL`, `PreguntasSQL`).
  2. Devolverlas en `repositorios_por_defecto()`.
Nada fuera de este paquete necesita cambiar.
"""
from __future__ import annotations

from dataclasses import dataclass

from recomendador.data.catalogo_json import CatalogoEnMemoria, CatalogoJSON, validar_catalogo
from recomendador.data.historial_memoria import HistorialEnMemoria
from recomendador.data.interfaces import (
    ErrorCatalogo, ErrorDatos, ErrorPreguntas, RepositorioCatalogo, RepositorioHistorial,
    RepositorioPreguntas,
)
from recomendador.data.preguntas_json import PreguntasJSON, construir_arbol


@dataclass(frozen=True)
class Repositorios:
    catalogo: RepositorioCatalogo
    historial: RepositorioHistorial
    preguntas: RepositorioPreguntas


def repositorios_por_defecto() -> Repositorios:
    """Implementaciones actuales: catálogo y preguntas en JSON, historial en memoria."""
    return Repositorios(catalogo=CatalogoJSON(), historial=HistorialEnMemoria(), preguntas=PreguntasJSON())


__all__ = [
    "Repositorios", "repositorios_por_defecto",
    "RepositorioCatalogo", "RepositorioHistorial", "RepositorioPreguntas",
    "CatalogoJSON", "CatalogoEnMemoria", "HistorialEnMemoria", "PreguntasJSON",
    "ErrorDatos", "ErrorCatalogo", "ErrorPreguntas", "construir_arbol", "validar_catalogo",
]
