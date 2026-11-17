"""
PARADIGMA IMPERATIVO / OO — acceso a la base de conocimiento (archivo JSON).

Aquí sí hay efectos secundarios (lectura de disco) y estado (caché), por eso
vive en el controlador y no en el módulo funcional.
"""
from __future__ import annotations

import json
from pathlib import Path

from recomendador.modelos import Laptop

RUTA_POR_DEFECTO = Path(__file__).resolve().parent.parent / "data" / "laptops.json"


class ErrorCatalogo(Exception):
    """El archivo del catálogo no existe o tiene datos inválidos."""


class RepositorioLaptops:
    def __init__(self, ruta: Path | str = RUTA_POR_DEFECTO) -> None:
        self._ruta = Path(ruta)
        self._cache: tuple[Laptop, ...] | None = None

    def listar(self) -> tuple[Laptop, ...]:
        if self._cache is None:
            self._cache = self._cargar()
        return self._cache

    def buscar(self, laptop_id: int) -> Laptop | None:
        for laptop in self.listar():
            if laptop.id == laptop_id:
                return laptop
        return None

    def recargar(self) -> None:
        self._cache = None

    def _cargar(self) -> tuple[Laptop, ...]:
        try:
            registros = json.loads(self._ruta.read_text(encoding="utf-8"))
        except FileNotFoundError as error:
            raise ErrorCatalogo(f"No se encontró el catálogo en {self._ruta}") from error
        except json.JSONDecodeError as error:
            raise ErrorCatalogo(f"El catálogo no es un JSON válido: {error}") from error

        laptops: list[Laptop] = []
        ids_vistos: set[int] = set()
        for numero, registro in enumerate(registros, start=1):
            try:
                laptop = Laptop(**registro)
            except TypeError as error:
                raise ErrorCatalogo(f"Registro {numero} incompleto o con campos extra: {error}") from error
            if laptop.id in ids_vistos:
                raise ErrorCatalogo(f"Id repetido en el catálogo: {laptop.id}")
            ids_vistos.add(laptop.id)
            laptops.append(laptop)

        if len(laptops) < 10:
            raise ErrorCatalogo("La base de conocimiento debe tener al menos 10 laptops")
        return tuple(laptops)
