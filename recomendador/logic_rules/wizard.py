"""
PARADIGMA LÓGICO — reglas del wizard adaptativo (activación, poda y rama).

Las condiciones del árbol de preguntas (`Clausula`: campo ∈ valores, o campo ∉
valores) se traducen a METAS de kanren y se resuelven por unificación sobre los
hechos `responde(Campo, Valor)` que se van acumulando. En Prolog sería:

    satisface([]).
    satisface([en(C, Vs) | R])    :- responde(C, V), member(V, Vs), satisface(R).
    satisface([no_en(C, Vs) | R]) :- responde(C, V), \\+ member(V, Vs), satisface(R).

    rama(tecnico) :- rama_tecnica(Cond), satisface(Cond).
    rama(basico)  :- \\+ rama(tecnico).
    activa(P)     :- condicion(P, Cond), satisface(Cond).
    podada(P, O)  :- regla_poda(P, Si, Quitar), satisface(Si), member(O, Quitar).
    defecto(P, V) :- primer valor_por_defecto(P, Si, V) tal que satisface(Si).
    marca_compatible(M) :- laptop(_, M, S), so_valido(S).        % reutiliza reglas.so_valido

El navegador (wizard.js) evalúa las mismas condiciones para mostrar una pregunta
por pantalla; el servidor las vuelve a evaluar aquí, así un formulario
manipulado no puede saltarse la poda.
"""
from __future__ import annotations

from typing import Iterable

from kanren import Relation, eq, facts, lall, membero, run, var
from kanren.constraints import neq

from recomendador.logic_rules import reglas
from recomendador.modelos import Alerta, ArbolPreguntas, Clausula, Laptop, Pregunta, Valor


def satisface(responde: Relation, clausulas: Iterable[Clausula]):
    """Meta kanren: todas las cláusulas se cumplen con las respuestas conocidas."""
    metas = []
    for clausula in clausulas:
        v = var()
        if clausula.en:
            metas.append(lall(responde(clausula.campo, v), membero(v, clausula.en)))
        else:
            metas.append(lall(responde(clausula.campo, v), *(neq(v, x) for x in clausula.no_en)))
    return lall(*metas)


def es_verdad(meta) -> bool:
    q = var()
    return bool(run(1, q, lall(meta, eq(q, True))))


class EstadoWizard:
    """Hechos que se van conociendo mientras se resuelve el árbol en orden.
    Cada consulta crea su propio estado (las relaciones no se comparten)."""

    def __init__(self, laptops: Iterable[Laptop] = ()) -> None:
        self._base = reglas.construir_base(None, tuple(laptops), ())
        self._conocidos: dict[str, Valor] = {}

    @property
    def responde(self) -> Relation:
        return self._base.responde

    @property
    def conocidos(self) -> dict[str, Valor]:
        return dict(self._conocidos)

    def agregar(self, campo: str, valor: Valor) -> None:
        if campo in self._conocidos:
            raise ValueError(f"'{campo}' ya tiene valor")
        facts(self._base.responde, (campo, valor))
        self._conocidos[campo] = valor

    # ------------------------------------------------------------------ reglas
    def cumple(self, condicion: Iterable[Clausula]) -> bool:
        return es_verdad(satisface(self.responde, condicion))

    def rama(self, arbol: ArbolPreguntas) -> str:
        return "tecnico" if self.cumple(arbol.rama_tecnica_si) else "basico"

    def activa(self, pregunta: Pregunta) -> bool:
        return self.cumple(pregunta.condicion_completa)

    def podadas(self, pregunta: Pregunta) -> frozenset[Valor]:
        """Opciones que alguna regla de poda quita, dadas las respuestas conocidas."""
        if not pregunta.reglas_poda:
            return frozenset()
        opcion = var()
        metas = [lall(satisface(self.responde, r.si), membero(opcion, r.quitar)) for r in pregunta.reglas_poda]
        return frozenset(v for meta in metas for v in run(0, opcion, meta))

    def defecto(self, pregunta: Pregunta) -> Valor | tuple | None:
        return next((d.valor for d in pregunta.valor_por_defecto if self.cumple(d.si)), None)

    def marcas_compatibles(self) -> tuple[str, ...]:
        """Marcas con al menos una laptop de SO válido (requiere `so` y `nivel_tecnico`)."""
        return reglas.consultar_marcas_compatibles(self._base)

    def alertas(self, alertas: Iterable[Alerta], respondidas: Iterable[str]) -> tuple[Alerta, ...]:
        vistas = frozenset(respondidas)
        return tuple(a for a in alertas if a.despues_de in vistas and self.cumple(a.si))


def mapa_marcas_por_so(laptops: Iterable[Laptop], sistemas: Iterable[str],
                       niveles: Iterable[int]) -> dict[str, tuple[str, ...]]:
    """Marcas compatibles para cada combinación (so, nivel_tecnico). La usa el
    navegador para podar la pregunta de marcas sin pedirle nada al servidor."""
    laptops = tuple(laptops)
    mapa = {}
    for so in sistemas:
        for nivel in niveles:
            estado = EstadoWizard(laptops)
            estado.agregar("so", so)
            estado.agregar("nivel_tecnico", nivel)
            mapa[f"{so}|{nivel}"] = estado.marcas_compatibles()
    return mapa
