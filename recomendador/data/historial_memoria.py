"""CAPA DE DATOS — historial de consultas en memoria del proceso.

Es compartido por todos los visitantes y se pierde al reiniciar el servidor.
Una versión persistente (SQLite, PostgreSQL...) solo debe cumplir
`RepositorioHistorial`: asignar `numero` al guardar y listar del más reciente al más antiguo.
"""
from __future__ import annotations

from dataclasses import replace

from recomendador.modelos import RegistroConsulta


class HistorialEnMemoria:
    def __init__(self) -> None:
        self._registros: list[RegistroConsulta] = []

    def agregar(self, registro: RegistroConsulta) -> RegistroConsulta:
        guardado = replace(registro, numero=len(self._registros) + 1)
        self._registros.append(guardado)
        return guardado

    def listar(self) -> tuple[RegistroConsulta, ...]:
        return tuple(reversed(self._registros))
