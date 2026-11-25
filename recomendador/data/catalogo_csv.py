"""CAPA DE DATOS — catálogo de laptops leído de un archivo CSV (con caché)."""
from __future__ import annotations

import csv
from dataclasses import fields
from pathlib import Path

from recomendador.data.interfaces import ErrorCatalogo
from recomendador.modelos import Laptop

RUTA_CATALOGO = Path(__file__).resolve().parent / "laptops.csv"
# Tipo de cada columna según el dataclass Laptop (el CSV solo trae texto)
_TIPOS = {"int": int, "float": float, "str": str}
MINIMO_LAPTOPS = 10


def validar_catalogo(registros: list[dict]) -> tuple[Laptop, ...]:
    """Convierte registros crudos en Laptop y aplica las reglas del catálogo.
    La reutiliza cualquier implementación (JSON, SQL...) para validar lo que lee."""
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

    if len(laptops) < MINIMO_LAPTOPS:
        raise ErrorCatalogo(f"La base de conocimiento debe tener al menos {MINIMO_LAPTOPS} laptops")
    return tuple(laptops)


class CatalogoCSV:
    """Implementa RepositorioCatalogo sobre `laptops.csv` (una fila por laptop)."""

    def __init__(self, ruta: Path | str = RUTA_CATALOGO) -> None:
        self._ruta = Path(ruta)
        self._cache: tuple[Laptop, ...] | None = None

    def listar(self) -> tuple[Laptop, ...]:
        if self._cache is None:
            self._cache = self._cargar()
        return self._cache

    def buscar(self, laptop_id: int) -> Laptop | None:
        return next((l for l in self.listar() if l.id == laptop_id), None)

    def recargar(self) -> None:
        self._cache = None

    def _cargar(self) -> tuple[Laptop, ...]:
        try:
            with self._ruta.open(encoding="utf-8", newline="") as archivo:
                filas = list(csv.DictReader(archivo))
        except FileNotFoundError as error:
            raise ErrorCatalogo(f"No se encontró el catálogo en {self._ruta}") from error
        return validar_catalogo([convertir_fila(fila, numero) for numero, fila in enumerate(filas, start=2)])


def convertir_fila(fila: dict[str, str], numero: int = 0) -> dict:
    """Convierte los textos de una fila CSV a los tipos que declara `Laptop`.
    Las columnas desconocidas se conservan para que `validar_catalogo` las reporte."""
    tipos = {c.name: _TIPOS.get(c.type if isinstance(c.type, str) else c.type.__name__, str)
             for c in fields(Laptop)}
    registro: dict = {}
    for columna, texto in fila.items():
        if columna is None:
            raise ErrorCatalogo(f"Línea {numero}: tiene más valores que columnas")
        texto = (texto or "").strip()
        try:
            registro[columna] = tipos.get(columna, str)(texto)
        except ValueError as error:
            raise ErrorCatalogo(f"Línea {numero}: '{columna}' no es un número válido ({texto!r})") from error
    return registro


class CatalogoEnMemoria:
    """Implementa RepositorioCatalogo sobre una lista ya cargada (pruebas, prototipos)."""

    def __init__(self, laptops) -> None:
        self._laptops = validar_catalogo([l if isinstance(l, dict) else _a_dict(l) for l in laptops])

    def listar(self) -> tuple[Laptop, ...]:
        return self._laptops

    def buscar(self, laptop_id: int) -> Laptop | None:
        return next((l for l in self._laptops if l.id == laptop_id), None)


def _a_dict(laptop: Laptop) -> dict:
    return {campo: getattr(laptop, campo) for campo in Laptop.__dataclass_fields__}
