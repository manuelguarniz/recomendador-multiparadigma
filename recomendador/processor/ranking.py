"""
PARADIGMA FUNCIONAL — pesos y ranking (Suma Ponderada Simple, SAW).

puntaje(laptop) = Σ peso_criterio × valor_normalizado_criterio
  * La normalización es min-max sobre las candidatas (0 = peor, 1 = mejor).
  * En criterios de costo (precio, peso) se invierte: el más barato/ligero vale 1.
"""
from __future__ import annotations

from functools import reduce
from types import MappingProxyType
from typing import Callable, Iterable, Mapping

from recomendador.modelos import CRITERIOS, FRASES_DESTACA, Laptop, LaptopPuntuada, Preferencias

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

# Ajustes por respuesta: (condición sobre las preferencias, criterio, delta)
AJUSTES: tuple[tuple[Callable[[Preferencias], bool], str, float], ...] = (
    (lambda p: p.prioridad == "valor", "precio", +0.10),
    (lambda p: p.prioridad == "rendimiento", "cpu", +0.05),
    (lambda p: p.prioridad == "rendimiento", "gpu", +0.05),
    (lambda p: p.prioridad == "rendimiento", "precio", -0.05),
    (lambda p: p.portabilidad == 3, "portabilidad", +0.08),
    (lambda p: p.portabilidad == 3, "bateria", +0.05),
    (lambda p: p.bateria >= 4, "bateria", +0.05),
    (lambda p: p.juegos == 2, "gpu", +0.10),
    (lambda p: p.almacenamiento == 3, "almacenamiento", +0.05),
    (lambda p: p.anios_uso == 3, "ram", +0.05),
)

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


def aplicar_ajustes(pesos: Pesos, prefs: Preferencias) -> dict[str, float]:
    """Aplica (con reduce) sólo los ajustes cuya condición se cumple. No modifica `pesos`."""
    aplicables = filter(lambda ajuste: ajuste[0](prefs), AJUSTES)
    ajustados = reduce(
        lambda acc, aj: {**acc, aj[1]: max(0.0, acc[aj[1]] + aj[2])},
        aplicables, dict(pesos),
    )
    return normalizar_pesos(ajustados)


def calcular_pesos(principal: str, perfiles: Iterable[str], prefs: Preferencias) -> dict[str, float]:
    return aplicar_ajustes(combinar_perfiles(principal, perfiles), prefs)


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
# Explicación
# ---------------------------------------------------------------------------
def razones(puntuada: LaptopPuntuada, cuantas: int = 3) -> tuple[str, ...]:
    """Los criterios en que destaca frente a las otras candidatas, en lenguaje natural."""
    aportes = dict(puntuada.contribuciones)
    return tuple(map(lambda c: f"{FRASES_DESTACA[c]} (aporta {round(aportes[c] * 100)} pts)",
                     puntuada.destacados[:cuantas]))
