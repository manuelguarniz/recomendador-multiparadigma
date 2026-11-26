"""
PARADIGMA LÓGICO — reglas de inferencia y consultas con kanren.

Cada regla es una función que devuelve una *meta* (goal) de kanren. Una meta
no "calcula" nada por sí sola: describe una relación, y `run` busca todos los
valores de las variables lógicas que la hacen verdadera (unificación +
búsqueda, como en Prolog).

Equivalencia aproximada en Prolog de las reglas principales:

    perfil_principal(P)   :- responde(uso, U), uso_define_perfil(U, P).
    perfil(P, Motivo)     :- perfil_principal(P), Motivo = uso.
    perfil(P, Motivo)     :- responde(Q, V), respuesta_sugiere_perfil(Q, V, P), Motivo = Q.
    requisito(A, N, M)    :- perfil_principal(P), requiere(P, A, N), M = P.
    requisito(A, N, M)    :- responde(Q, V), preferencia_exige(Q, V, A, N), M = Q.   % hechos del árbol
    so_valido(S)          :- responde(so, P), P \\= indiferente, so_elegido(P, S).
    so_valido(S)          :- responde(so, indiferente), responde(nivel_tecnico, T), so_sugerido(T, S).
    permitida(L)          :- laptop(L, Marca, S), so_valido(S), Marca \\= excluidas...
    cumple_todos(L, [])   .
    cumple_todos(L, [(A,N)|R]) :- atributo(L, A, X), cumple(X, N), cumple_todos(L, R).
    apta(L)               :- permitida(L), requisitos(Rs), cumple_todos(L, Rs).
    incumple(L, A, N)     :- permitida(L), member((A,N), Rs), atributo(L, A, X), no_cumple(X, N).
    categoria(L, C)       :- regla_categoria(C, A1, N1, A2, N2), atributo(L, A1, N1), atributo(L, A2, N2).
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Iterable

from kanren import Relation, conde, eq, facts, lall, membero, run, var
from kanren.constraints import neq

from recomendador.logic_rules import base_conocimiento as bc
from recomendador.modelos import Inferencia, Laptop, Preferencias


@dataclass(frozen=True)
class BaseConocimiento:
    """Hechos dinámicos de una consulta: respuestas del usuario y laptops candidatas.
    Se crea una base nueva por consulta para que los hechos no se mezclen."""
    responde: Relation           # responde(Pregunta, Valor)
    laptop: Relation             # laptop(Id, Marca, SO)
    atributo: Relation           # atributo(Id, Atributo, Nivel)
    preferencia_exige: Relation  # preferencia_exige(Pregunta, Valor, Atributo, Nivel), del árbol
    marcas_excluidas: tuple[str, ...]


def construir_base(preferencias: Preferencias | None,
                   laptops: Iterable[Laptop],
                   hechos_atributos: Iterable[tuple[int, str, str]],
                   exigencias: Iterable[tuple] = (),
                   respuestas: Iterable[tuple[str, object]] | None = None) -> BaseConocimiento:
    """Crea una base nueva con los hechos de una consulta. Las respuestas salen de
    `preferencias` o, si aún no existen (durante el wizard), de `respuestas`."""
    responde, laptop, atributo = Relation("responde"), Relation("laptop"), Relation("atributo")
    exige = Relation("preferencia_exige")
    pares = list(preferencias.respuestas if preferencias is not None else (respuestas or ()))
    if pares:
        facts(responde, *pares)
    lista_laptops = [(l.id, l.marca, l.so) for l in laptops]
    lista_hechos = list(hechos_atributos)
    lista_exigencias = list(exigencias)
    if lista_laptops:
        facts(laptop, *lista_laptops)
    if lista_hechos:
        facts(atributo, *lista_hechos)
    if lista_exigencias:
        facts(exige, *lista_exigencias)
    excluidas = tuple(preferencias.marcas_excluidas) if preferencias else ()
    return BaseConocimiento(responde, laptop, atributo, exige, excluidas)


# ---------------------------------------------------------------------------
# Reglas
# ---------------------------------------------------------------------------
def perfil_principal(b: BaseConocimiento, p):
    u = var()
    return lall(b.responde("uso", u), bc.uso_define_perfil(u, p))


def perfil(b: BaseConocimiento, p, motivo):
    q, v = var(), var()
    return conde(
        [perfil_principal(b, p), eq(motivo, "uso")],
        [b.responde(q, v), bc.respuesta_sugiere_perfil(q, v, p), eq(motivo, q)],
    )


def requisito(b: BaseConocimiento, a, n, motivo):
    p, q, v = var(), var(), var()
    return conde(
        [perfil_principal(b, p), bc.requiere(p, a, n), eq(motivo, p)],
        [b.responde(q, v), b.preferencia_exige(q, v, a, n), eq(motivo, q)],
    )


def so_valido(b: BaseConocimiento, so):
    preferido, nivel_tecnico = var(), var()
    return conde(
        [b.responde("so", preferido), neq(preferido, "indiferente"), bc.so_elegido(preferido, so)],
        [b.responde("so", "indiferente"), b.responde("nivel_tecnico", nivel_tecnico),
         bc.so_sugerido(nivel_tecnico, so)],
    )


def permitida(b: BaseConocimiento, l):
    marca, so = var(), var()
    return lall(b.laptop(l, marca, so), so_valido(b, so),
                *(neq(marca, excluida) for excluida in b.marcas_excluidas))


def cumple_todos(b: BaseConocimiento, l, requisitos: tuple[tuple[str, str], ...]):
    """Regla recursiva sobre la lista de requisitos (como en Prolog con [Cabeza|Cola])."""
    if not requisitos:
        return lall()                       # lista vacía: siempre verdadero
    (atrib, nivel), *resto = requisitos
    x = var()
    return lall(b.atributo(l, atrib, x), bc.cumple(x, nivel), cumple_todos(b, l, tuple(resto)))


def incumple(b: BaseConocimiento, l, a, n, requisitos: tuple[tuple[str, str], ...], es_permitida=None):
    """Las metas van de la más selectiva a la menos: primero el requisito y los niveles que
    no lo cumplen; así `atributo` solo devuelve las laptops que fallan (evita recorrer todo).
    `es_permitida` reemplaza a la regla `permitida` cuando sus resultados ya se dedujeron."""
    x = var()
    filtro = es_permitida(l) if es_permitida is not None else permitida(b, l)
    return lall(membero((a, n), requisitos), bc.no_cumple(x, n), b.atributo(l, a, x), filtro)


def _hechos_permitida(ids: tuple[int, ...]) -> Relation:
    """permitida_id(L): las permitidas ya deducidas, cargadas como hechos."""
    permitida_id = Relation("permitida_id")
    if ids:
        facts(permitida_id, *((i,) for i in ids))
    return permitida_id


def categoria(b: BaseConocimiento, l, c):
    a1, n1, a2, n2 = var(), var(), var(), var()
    return lall(bc.regla_categoria(c, a1, n1, a2, n2), b.atributo(l, a1, n1), b.atributo(l, a2, n2))


# ---------------------------------------------------------------------------
# Consultas (lo que usa el controlador)
# ---------------------------------------------------------------------------
def consultar_perfil_principal(b: BaseConocimiento) -> str:
    p = var()
    resultado = run(1, p, perfil_principal(b, p))
    return resultado[0] if resultado else "ESTUDIANTE"


def consultar_perfiles(b: BaseConocimiento) -> tuple[tuple[str, str], ...]:
    """Todos los perfiles inferidos, con la pregunta que los originó."""
    p, motivo = var(), var()
    return tuple(dict.fromkeys(run(0, (p, motivo), perfil(b, p, motivo))))


def consultar_requisitos(b: BaseConocimiento) -> tuple[tuple[str, str, str], ...]:
    """(atributo, nivel, motivo). Si un atributo aparece con varios niveles,
    se conserva el más exigente (el resto queda implicado por `cumple`)."""
    a, n, motivo = var(), var(), var()
    encontrados = run(0, (a, n, motivo), requisito(b, a, n, motivo))
    mas_exigente: dict[str, tuple[str, str, str]] = {}
    for atrib, nivel, origen in encontrados:
        actual = mas_exigente.get(atrib)
        if actual is None or bc.NIVELES.index(nivel) > bc.NIVELES.index(actual[1]):
            mas_exigente[atrib] = (atrib, nivel, origen)
    return tuple(mas_exigente.values())


def consultar_sistemas_validos(b: BaseConocimiento) -> tuple[str, ...]:
    so = var()
    return tuple(sorted(set(run(0, so, so_valido(b, so)))))


def consultar_marcas_compatibles(b: BaseConocimiento) -> tuple[str, ...]:
    """Marcas que tienen al menos una laptop con un SO válido (sin mirar exclusiones)."""
    l, marca, so = var(), var(), var()
    return tuple(sorted(set(run(0, marca, lall(b.laptop(l, marca, so), so_valido(b, so))))))


def consultar_permitidas(b: BaseConocimiento) -> tuple[int, ...]:
    l = var()
    return tuple(sorted(set(run(0, l, permitida(b, l)))))


def consultar_aptas(b: BaseConocimiento, requisitos: tuple[tuple[str, str], ...],
                    permitidas: Iterable[int] | None = None) -> tuple[int, ...]:
    """apta(L) :- permitida(L), cumple_todos(L, Requisitos).
    Si ya se dedujeron las permitidas, se cargan como hechos `permitida_id(L)` para no
    repetir la regla; y los requisitos más exigentes van primero porque descartan antes."""
    l = var()
    mas_exigentes = tuple(sorted(requisitos, key=lambda r: -bc.NIVELES.index(r[1])))
    if permitidas is None:
        return tuple(sorted(set(run(0, l, permitida(b, l), cumple_todos(b, l, mas_exigentes)))))
    ids = tuple(permitidas)
    if not ids:
        return ()
    return tuple(sorted(set(run(0, l, _hechos_permitida(ids)(l), cumple_todos(b, l, mas_exigentes)))))


def consultar_incumplimientos(b: BaseConocimiento, requisitos: tuple[tuple[str, str], ...],
                              permitidas: Iterable[int] | None = None
                              ) -> dict[int, tuple[tuple[str, str], ...]]:
    l, a, n = var(), var(), var()
    if permitidas is not None and not tuple(permitidas):
        return {}
    es_permitida = _hechos_permitida(tuple(permitidas)) if permitidas is not None else None
    agrupado: dict[int, list[tuple[str, str]]] = {}
    for laptop_id, atrib, nivel in set(run(0, (l, a, n), incumple(b, l, a, n, requisitos, es_permitida))):
        agrupado.setdefault(laptop_id, []).append((atrib, nivel))
    return {k: tuple(sorted(v)) for k, v in agrupado.items()}


def consultar_categorias(b: BaseConocimiento) -> dict[int, tuple[str, ...]]:
    l, c = var(), var()
    agrupado: dict[int, set[str]] = {}
    for laptop_id, cat in run(0, (l, c), categoria(b, l, c)):
        agrupado.setdefault(laptop_id, set()).add(cat)
    return {k: tuple(sorted(v)) for k, v in agrupado.items()}


@lru_cache(maxsize=8)
def _categorias_del_catalogo(hechos_atributos: tuple[tuple[int, str, str], ...]
                             ) -> tuple[tuple[int, tuple[str, ...]], ...]:
    """Las categorías dependen solo del catálogo, no de las respuestas: se deducen una vez
    por catálogo y se reutilizan en cada consulta."""
    return tuple(consultar_categorias(construir_base(None, (), hechos_atributos)).items())


def categorias_del_catalogo(hechos_atributos: Iterable[tuple[int, str, str]]) -> dict[int, tuple[str, ...]]:
    """Categorías de todo el catálogo (memorizadas mientras el catálogo no cambie)."""
    return dict(_categorias_del_catalogo(tuple(hechos_atributos)))


def permitidas_en(preferencias: Preferencias, laptops: Iterable[Laptop]) -> tuple[int, ...]:
    """Ids de `laptops` con SO válido y marca no excluida, sin mirar requisitos.
    Lo usa el controlador para buscar alternativas fuera del presupuesto o la pantalla."""
    return consultar_permitidas(construir_base(preferencias, tuple(laptops), ()))


def inferir(preferencias: Preferencias, laptops: Iterable[Laptop],
            hechos_atributos: Iterable[tuple[int, str, str]],
            exigencias: Iterable[tuple] = ()) -> Inferencia:
    """Ejecuta todas las consultas lógicas y empaqueta lo inferido."""
    hechos_atributos = tuple(hechos_atributos)
    b = construir_base(preferencias, tuple(laptops), hechos_atributos, exigencias)
    requisitos_con_motivo = consultar_requisitos(b)
    requisitos = tuple((a, n) for a, n, _ in requisitos_con_motivo)
    permitidas = consultar_permitidas(b)
    return Inferencia(
        perfil_principal=consultar_perfil_principal(b),
        perfiles=consultar_perfiles(b),
        requisitos=requisitos_con_motivo,
        aptas=consultar_aptas(b, requisitos, permitidas),
        permitidas=permitidas,
        sistemas_validos=consultar_sistemas_validos(b),
        incumplimientos=consultar_incumplimientos(b, requisitos, permitidas),
        categorias=dict(_categorias_del_catalogo(hechos_atributos)),
    )
