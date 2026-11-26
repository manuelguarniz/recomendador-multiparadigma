"""
PARADIGMA FUNCIONAL — transformación y filtrado de datos.

Reglas que cumple este módulo:
  * Sólo funciones puras: el resultado depende únicamente de los argumentos
    y no se modifica nada externo (no hay I/O, ni variables globales mutables).
  * Los datos son inmutables (tuplas y dataclasses frozen).
  * Se usan funciones de orden superior: map, filter, reduce, lambda,
    funciones que devuelven funciones (closures) y composición.
"""
from __future__ import annotations

from functools import reduce
from typing import Callable, Iterable

from recomendador.modelos import ArbolPreguntas, Laptop, Preferencias, RangoEdad, Valor

Predicado = Callable[[Laptop], bool]

# Presupuesto (respuesta 1..5) -> precio máximo en soles
PRECIO_MAXIMO: dict[int, float] = {1: 2000, 2: 3500, 3: 5000, 4: 7000, 5: 10000, 6: float("inf")}

RANGOS_PANTALLA: dict[str, tuple[float, float]] = {
    "13-14": (13.0, 14.9),
    "15-16": (15.0, 16.9),
    "17+": (17.0, 20.0),
    "indiferente": (0.0, 99.0),
}

# Umbrales para convertir un valor numérico en nivel: (límite_baja, límite_media)
#   valor < límite_baja -> "baja";  valor < límite_media -> "media";  si no -> "alta"
UMBRALES: dict[str, tuple[str, float, float]] = {
    "cpu": ("cpu_score", 50, 90),
    "gpu": ("gpu_score", 25, 80),
    "ram": ("ram_gb", 16, 32),
    "almacenamiento": ("almacenamiento_gb", 512, 1000),
    "bateria": ("bateria_horas", 7, 11),
    "pantalla": ("pantalla_score", 6, 8),
}


# ---------------------------------------------------------------------------
# Composición y predicados (funciones que construyen funciones)
# ---------------------------------------------------------------------------
def componer(*funciones: Callable) -> Callable:
    """componer(f, g, h)(x) == h(g(f(x))). Se implementa con reduce."""
    return lambda x: reduce(lambda acumulado, f: f(acumulado), funciones, x)


def precio_hasta(maximo: float) -> Predicado:
    return lambda laptop: laptop.precio <= maximo


def pantalla_entre(minimo: float, maximo: float) -> Predicado:
    return lambda laptop: minimo <= laptop.pantalla_pulg <= maximo


def todos(*predicados: Predicado) -> Predicado:
    """Conjunción de predicados: la laptop debe cumplir todos."""
    return lambda laptop: all(map(lambda p: p(laptop), predicados))


def predicado_preferencias(prefs: Preferencias) -> Predicado:
    """Filtros numéricos derivados de las respuestas (presupuesto y pantalla)."""
    return todos(
        precio_hasta(PRECIO_MAXIMO[prefs.presupuesto]),
        pantalla_entre(*RANGOS_PANTALLA[prefs.pantalla]),
    )


def prefiltrar(catalogo: Iterable[Laptop], prefs: Preferencias) -> tuple[Laptop, ...]:
    """Deja sólo las laptops dentro del presupuesto y del tamaño de pantalla."""
    return tuple(filter(predicado_preferencias(prefs), catalogo))


# ---------------------------------------------------------------------------
# Discretización: números -> hechos simbólicos para el motor lógico
# ---------------------------------------------------------------------------
def nivel(valor: float, limite_baja: float, limite_media: float) -> str:
    return "baja" if valor < limite_baja else "media" if valor < limite_media else "alta"


def nivel_portabilidad(peso_kg: float) -> str:
    """Aquí la relación es inversa: menos peso = más portabilidad."""
    return "alta" if peso_kg <= 1.5 else "media" if peso_kg <= 2.0 else "baja"


def hechos_de_laptop(laptop: Laptop) -> tuple[tuple[int, str, str], ...]:
    """Laptop -> tuplas (id, atributo, nivel), p. ej. (13, 'gpu', 'alta')."""
    por_umbral = map(
        lambda item: (laptop.id, item[0], nivel(getattr(laptop, item[1][0]), item[1][1], item[1][2])),
        UMBRALES.items(),
    )
    return (*por_umbral, (laptop.id, "portabilidad", nivel_portabilidad(laptop.peso_kg)))


def extraer_hechos(laptops: Iterable[Laptop]) -> tuple[tuple[int, str, str], ...]:
    """Aplana los hechos de todas las laptops con reduce (concatenación de tuplas)."""
    return reduce(lambda acumulado, laptop: acumulado + hechos_de_laptop(laptop), laptops, ())


def seleccionar_por_ids(laptops: Iterable[Laptop], ids: Iterable[int]) -> tuple[Laptop, ...]:
    conjunto = frozenset(ids)
    return tuple(filter(lambda l: l.id in conjunto, laptops))


# ---------------------------------------------------------------------------
# Wizard: datos derivados y hechos que salen del árbol de preguntas
# ---------------------------------------------------------------------------
def etapa_por_edad(edad: int, rangos: Iterable[RangoEdad]) -> str | None:
    """Discretiza la edad en una etapa (escolar, universitario...)."""
    return next(map(lambda r: r.etapa, filter(lambda r: r.desde <= edad <= r.hasta, rangos)), None)


def hechos_exigencias(arbol: ArbolPreguntas) -> tuple[tuple[str, Valor, str, str], ...]:
    """Árbol -> hechos (pregunta, valor, atributo, nivel) para la relación lógica
    `preferencia_exige`. Incluye lo que exige cada etapa (campo derivado)."""
    por_opcion = (
        (p.id, o.valor, atributo, nivel)
        for p in arbol.preguntas for o in p.opciones for atributo, nivel in o.exige
    )
    por_etapa = map(lambda e: ("etapa", e[0], e[1], e[2]), arbol.exige_por_etapa)
    return (*por_opcion, *por_etapa)


def impactos_en_pesos(arbol: ArbolPreguntas, respuestas: Iterable[tuple[str, Valor]]) -> tuple[tuple[str, float], ...]:
    """Ajustes (criterio, delta) de las opciones elegidas, incluidas las que se
    asignaron por defecto al saltar una pregunta."""
    elegidas = dict(respuestas)
    opciones = filter(None, map(lambda p: p.opcion(elegidas.get(p.id)) if p.tipo != "multiple" else None,
                                arbol.preguntas))
    return reduce(lambda acc, o: acc + o.impacto_en_pesos, opciones, ())


def marcas_permitidas(catalogo: Iterable[Laptop], sistemas: Iterable[str],
                      excluidas: Iterable[str]) -> tuple[str, ...]:
    """Marcas del catálogo que ofrecen alguno de los SO válidos y no fueron excluidas."""
    validos, fuera = frozenset(sistemas), frozenset(excluidas)
    return valores_unicos(filter(lambda l: l.so in validos and l.marca not in fuera, catalogo), "marca")


# ---------------------------------------------------------------------------
# Consultas del catálogo (página "Catálogo")
# ---------------------------------------------------------------------------
ORDENAMIENTOS: dict[str, tuple[Callable[[Laptop], float], bool]] = {
    "precio_asc": (lambda l: l.precio, False),
    "precio_desc": (lambda l: l.precio, True),
    "rendimiento": (lambda l: l.cpu_score + l.gpu_score, True),
    "peso": (lambda l: l.peso_kg, False),
    "bateria": (lambda l: l.bateria_horas, True),
}


def consultar_catalogo(catalogo: Iterable[Laptop], marca: str = "", so: str = "",
                       orden: str = "precio_asc", tienda: str = "") -> tuple[Laptop, ...]:
    filtros = (
        (lambda l: l.marca == marca) if marca else (lambda _: True),
        (lambda l: l.so == so) if so else (lambda _: True),
        (lambda l: l.tienda == tienda) if tienda else (lambda _: True),
    )
    clave, descendente = ORDENAMIENTOS.get(orden, ORDENAMIENTOS["precio_asc"])
    return tuple(sorted(filter(todos(*filtros), catalogo), key=clave, reverse=descendente))


def valores_unicos(laptops: Iterable[Laptop], atributo: str) -> tuple[str, ...]:
    return tuple(sorted(set(map(lambda l: getattr(l, atributo), laptops))))
