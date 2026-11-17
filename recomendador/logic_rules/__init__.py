"""Paradigma lógico: hechos, reglas e inferencias con kanren (miniKanren)."""
from recomendador.logic_rules.reglas import (
    BaseConocimiento, construir_base, consultar_categorias, inferir,
)

__all__ = ["BaseConocimiento", "construir_base", "consultar_categorias", "inferir"]
