"""Paradigma funcional: procesamiento, filtrado y ranking con funciones puras."""
from recomendador.processor.ranking import calcular_pesos, rankear, razones
from recomendador.processor.transformaciones import (
    consultar_catalogo, extraer_hechos, prefiltrar, seleccionar_por_ids, valores_unicos,
)

__all__ = ["calcular_pesos", "rankear", "razones", "consultar_catalogo", "extraer_hechos",
           "prefiltrar", "seleccionar_por_ids", "valores_unicos"]
