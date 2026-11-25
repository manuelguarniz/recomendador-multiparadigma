"""Paradigma funcional: procesamiento, filtrado y ranking con funciones puras."""
from recomendador.processor.ranking import (
    calcular_pesos, pesos_agregados, rankear, razones, recomendar_por_rol,
)
from recomendador.processor.transformaciones import (
    PRECIO_MAXIMO, consultar_catalogo, etapa_por_edad, extraer_hechos, hechos_exigencias,
    impactos_en_pesos, marcas_permitidas, prefiltrar, seleccionar_por_ids, valores_unicos,
)

__all__ = ["calcular_pesos", "pesos_agregados", "rankear", "razones", "recomendar_por_rol",
           "PRECIO_MAXIMO", "consultar_catalogo", "etapa_por_edad", "extraer_hechos",
           "hechos_exigencias", "impactos_en_pesos", "marcas_permitidas", "prefiltrar",
           "seleccionar_por_ids", "valores_unicos"]
