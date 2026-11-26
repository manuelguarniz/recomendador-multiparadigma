"""Paradigma lógico: hechos, reglas e inferencias con kanren (miniKanren)."""
from recomendador.logic_rules.reglas import (
    BaseConocimiento, categorias_del_catalogo, construir_base, consultar_categorias, inferir, permitidas_en,
)
from recomendador.logic_rules.wizard import EstadoWizard, mapa_marcas_por_so

__all__ = ["BaseConocimiento", "categorias_del_catalogo", "construir_base", "consultar_categorias", "inferir", "permitidas_en",
           "EstadoWizard", "mapa_marcas_por_so"]
