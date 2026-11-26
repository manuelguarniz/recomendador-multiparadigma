"""
PARADIGMA FUNCIONAL — pesos y ranking (Suma Ponderada Simple, SAW).

puntaje(laptop) = Σ peso_criterio × valor_normalizado_criterio
  * La normalización es min-max sobre las candidatas (0 = peor, 1 = mejor).
  * En criterios de costo (precio, peso) se invierte: el más barato/ligero vale 1.
"""
from __future__ import annotations

from dataclasses import replace
from functools import reduce
from types import MappingProxyType
from typing import Callable, Iterable, Mapping

from recomendador.modelos import (
    CRITERIOS, FRASES_DESTACA, GRUPOS_PESO, ROLES, Laptop, LaptopPuntuada, Recomendacion,
)

Pesos = Mapping[str, float]

# Pesos base por perfil (cada fila suma 1). Inmutables gracias a MappingProxyType.
PESOS_PERFIL: Mapping[str, Pesos] = MappingProxyType({
    #                 cpu   gpu   ram   alm   bat   port  pant  precio
    "ESTUDIANTE":  dict(cpu=.15, gpu=.05, ram=.10, almacenamiento=.05, bateria=.20, portabilidad=.15, pantalla=.05, precio=.25),
    "PROGRAMADOR": dict(cpu=.25, gpu=.05, ram=.25, almacenamiento=.05, bateria=.10, portabilidad=.10, pantalla=.10, precio=.10),
    "CREATIVO":    dict(cpu=.20, gpu=.20, ram=.15, almacenamiento=.10, bateria=.05, portabilidad=.05, pantalla=.20, precio=.05),
    "GAMER":       dict(cpu=.20, gpu=.40, ram=.10, almacenamiento=.05, bateria=.00, portabilidad=.00, pantalla=.10, precio=.15),
    "INGENIERIA":  dict(cpu=.25, gpu=.20, ram=.20, almacenamiento=.05, bateria=.05, portabilidad=.05, pantalla=.05, precio=.15),
    "HOGAR":       dict(cpu=.05, gpu=.05, ram=.10, almacenamiento=.10, bateria=.10, portabilidad=.05, pantalla=.15, precio=.40),
})

# Los ajustes por respuesta ya no están fijos en el código: cada opción del árbol de
# preguntas declara su `impacto_en_pesos` y `processor.impactos_en_pesos` los reúne.
Ajustes = Iterable[tuple[str, float]]

PENALIZACION_POR_INCUMPLIMIENTO = 0.15


# ---------------------------------------------------------------------------
# Pesos
# ---------------------------------------------------------------------------
def normalizar_pesos(pesos: Pesos) -> dict[str, float]:
    total = reduce(lambda acc, v: acc + v, pesos.values(), 0.0)
    return {c: (v / total if total else 0.0) for c, v in pesos.items()}


def combinar_perfiles(principal: str, perfiles: Iterable[str]) -> dict[str, float]:
    """Promedio ponderado de los pesos de todos los perfiles inferidos.
    El perfil principal cuenta doble; los secundarios, simple."""
    ponderados = tuple(map(lambda p: (PESOS_PERFIL[p], 2.0 if p == principal else 1.0),
                           dict.fromkeys((principal, *perfiles))))
    suma = reduce(
        lambda acc, par: {c: acc.get(c, 0.0) + par[0][c] * par[1] for c in CRITERIOS},
        ponderados, {},
    )
    return normalizar_pesos(suma)


def aplicar_ajustes(pesos: Pesos, ajustes: Ajustes) -> dict[str, float]:
    """Suma (con reduce) cada delta a su criterio, sin bajar de 0, y renormaliza.
    No modifica `pesos`."""
    ajustados = reduce(
        lambda acc, aj: {**acc, aj[0]: max(0.0, acc[aj[0]] + aj[1])},
        ajustes, dict(pesos),
    )
    return normalizar_pesos(ajustados)


def calcular_pesos(principal: str, perfiles: Iterable[str], ajustes: Ajustes = ()) -> dict[str, float]:
    return aplicar_ajustes(combinar_perfiles(principal, perfiles), ajustes)


def pesos_agregados(pesos: Pesos) -> dict[str, float]:
    """Resume los 8 criterios en los 3 pesos blandos del wizard: costo, jornada y especificaciones."""
    return {grupo: round(reduce(lambda acc, c: acc + pesos.get(c, 0.0), criterios, 0.0), 4)
            for grupo, criterios in GRUPOS_PESO.items()}


# ---------------------------------------------------------------------------
# Normalización y puntaje
# ---------------------------------------------------------------------------
def rango(laptops: tuple[Laptop, ...], atributo: str) -> tuple[float, float]:
    valores = tuple(map(lambda l: float(getattr(l, atributo)), laptops))
    return min(valores), max(valores)


def normalizador(laptops: tuple[Laptop, ...]) -> Callable[[Laptop, str], float]:
    """Devuelve una función que normaliza un criterio de una laptop a [0, 1]."""
    rangos = {c: rango(laptops, attr) for c, (attr, _) in CRITERIOS.items()}

    def normalizar(laptop: Laptop, criterio: str) -> float:
        atributo, beneficio = CRITERIOS[criterio]
        minimo, maximo = rangos[criterio]
        if maximo == minimo:
            return 1.0
        escala = (float(getattr(laptop, atributo)) - minimo) / (maximo - minimo)
        return escala if beneficio else 1.0 - escala

    return normalizar


def criterios_que_varian(laptops: tuple[Laptop, ...]) -> frozenset[str]:
    """Criterios en los que las candidatas no son todas iguales (sólo esos sirven para explicar)."""
    return frozenset(filter(lambda c: len(set(map(lambda l: getattr(l, CRITERIOS[c][0]), laptops))) > 1,
                            CRITERIOS))


def puntuar(pesos: Pesos, normalizar: Callable[[Laptop, str], float],
            incumplimientos: Mapping[int, tuple[tuple[str, str], ...]],
            variables: frozenset[str] = frozenset()) -> Callable[[Laptop], LaptopPuntuada]:
    def puntuar_laptop(laptop: Laptop) -> LaptopPuntuada:
        contribuciones = tuple(map(lambda c: (c, pesos[c] * normalizar(laptop, c)), pesos))
        base = reduce(lambda acc, par: acc + par[1], contribuciones, 0.0)
        faltas = incumplimientos.get(laptop.id, ())
        factor = max(0.0, 1.0 - PENALIZACION_POR_INCUMPLIMIENTO * len(faltas))
        destacados = tuple(map(lambda par: par[0], sorted(
            filter(lambda par: par[0] in variables and pesos[par[0]] >= 0.05
                   and normalizar(laptop, par[0]) >= 0.75, contribuciones),
            key=lambda par: par[1], reverse=True)))
        return LaptopPuntuada(laptop, round(base * factor, 4), contribuciones, faltas, destacados)

    return puntuar_laptop


def rankear(laptops: Iterable[Laptop], pesos: Pesos,
            incumplimientos: Mapping[int, tuple[tuple[str, str], ...]] | None = None,
            n: int = 3) -> tuple[LaptopPuntuada, ...]:
    candidatas = tuple(laptops)
    if not candidatas:
        return ()
    puntuadas = map(puntuar(pesos, normalizador(candidatas), incumplimientos or {},
                            criterios_que_varian(candidatas)), candidatas)
    # Desempate: ante igual puntaje, la más barata primero
    return tuple(sorted(puntuadas, key=lambda r: (-r.puntaje, r.laptop.precio)))[:n]


# ---------------------------------------------------------------------------
# Las 4 recomendaciones por rol
# ---------------------------------------------------------------------------
def claves_por_rol(normalizar: Callable[[Laptop, str], float]) -> dict[str, Callable[[LaptopPuntuada], tuple]]:
    """Cómo se ordena cada rol (menor clave = mejor). El desempate siempre es el puntaje global."""
    suma = lambda r, criterios: reduce(lambda acc, c: acc + normalizar(r.laptop, c), criterios, 0.0)
    return {
        "global": lambda r: (-r.puntaje, r.laptop.precio),
        "costo": lambda r: (r.laptop.precio, -r.puntaje),
        "jornada": lambda r: (-suma(r, GRUPOS_PESO["jornada"]), -r.puntaje),
        "especificaciones": lambda r: (-suma(r, ("cpu", "gpu", "ram", "almacenamiento")), -r.puntaje),
    }


def recomendar_por_rol(laptops: Iterable[Laptop], pesos: Pesos,
                       incumplimientos: Mapping[int, tuple[tuple[str, str], ...]] | None = None
                       ) -> tuple[Recomendacion, ...]:
    """Elige, en orden, la mejor laptop para cada rol (global, costo, jornada,
    especificaciones) sin repetir. Si la mejor para un rol ya fue elegida y ninguna
    otra la iguala en ese criterio (p. ej. la ganadora global ya es la más barata),
    el rol se suma a la que ya lo gana: así una «opción económica» nunca cuesta más
    que otra recomendación. Devuelve de 0 a 4 recomendaciones que cubren los 4 roles."""
    candidatas = tuple(laptops)
    if not candidatas:
        return ()
    puntuadas = rankear(candidatas, pesos, incumplimientos, n=len(candidatas))
    claves = claves_por_rol(normalizador(candidatas))

    def elegir(acumulado: tuple[Recomendacion, ...], rol: str) -> tuple[Recomendacion, ...]:
        usados = frozenset(map(lambda r: r.laptop.id, acumulado))
        orden = sorted(puntuadas, key=claves[rol])
        mejor_criterio = claves[rol](orden[0])[0]          # criterio propio del rol, sin desempate
        nueva = next(filter(lambda p: p.laptop.id not in usados, orden), None)
        if nueva is not None and (rol == "global" or claves[rol](nueva)[0] <= mejor_criterio):
            return acumulado + (Recomendacion((rol,), nueva),)
        ganadora = orden[0].laptop.id
        return tuple(map(lambda r: replace(r, roles=r.roles + (rol,)) if r.laptop.id == ganadora else r,
                         acumulado))

    return reduce(elegir, ROLES, ())


# ---------------------------------------------------------------------------
# Explicación
# ---------------------------------------------------------------------------
def razones(puntuada: LaptopPuntuada | Recomendacion, cuantas: int = 3) -> tuple[str, ...]:
    """Los criterios en que destaca frente a las otras candidatas, en lenguaje natural."""
    puntuada = getattr(puntuada, "item", puntuada)
    aportes = dict(puntuada.contribuciones)
    return tuple(map(lambda c: f"{FRASES_DESTACA[c]} (aporta {round(aportes[c] * 100)} pts)",
                     puntuada.destacados[:cuantas]))
