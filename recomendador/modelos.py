"""
Modelos del dominio compartidos por todos los módulos.

Se usan dataclasses *inmutables* (frozen=True): el módulo funcional nunca
modifica un objeto, siempre crea uno nuevo.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Union

# Criterios del ranking: nombre -> (atributo de Laptop, True si "más es mejor")
CRITERIOS: dict[str, tuple[str, bool]] = {
    "cpu": ("cpu_score", True),
    "gpu": ("gpu_score", True),
    "ram": ("ram_gb", True),
    "almacenamiento": ("almacenamiento_gb", True),
    "bateria": ("bateria_horas", True),
    "portabilidad": ("peso_kg", False),   # menos peso = más portable
    "pantalla": ("pantalla_score", True),
    "precio": ("precio", False),          # menos precio = mejor
}

# Grupos de criterios que resumen el "payload" del wizard (pesos blandos 0..1)
GRUPOS_PESO: dict[str, tuple[str, ...]] = {
    "costo": ("precio",),
    "jornada": ("bateria", "portabilidad"),
    "especificaciones": ("cpu", "gpu", "ram", "almacenamiento", "pantalla"),
}

# Roles de las 4 recomendaciones, en el orden en que se eligen
ROLES: tuple[str, ...] = ("global", "costo", "jornada", "especificaciones")

ATRIBUTOS_LOGICOS: tuple[str, ...] = ("cpu", "gpu", "ram", "almacenamiento", "bateria", "portabilidad", "pantalla")
NIVELES: tuple[str, ...] = ("baja", "media", "alta")

ETIQUETAS_CRITERIO: dict[str, str] = {
    "cpu": "procesador",
    "gpu": "tarjeta gráfica",
    "ram": "memoria RAM",
    "almacenamiento": "almacenamiento",
    "bateria": "batería",
    "portabilidad": "portabilidad",
    "pantalla": "pantalla",
    "precio": "precio",
}

FRASES_DESTACA: dict[str, str] = {
    "cpu": "Procesador potente",
    "gpu": "Tarjeta gráfica superior",
    "ram": "Más memoria RAM",
    "almacenamiento": "Mayor almacenamiento",
    "bateria": "Batería de larga duración",
    "portabilidad": "Ligera y fácil de llevar",
    "pantalla": "Pantalla de mejor calidad",
    "precio": "Precio más conveniente",
}

Valor = Union[int, str]


# ---------------------------------------------------------------------------
# Catálogo
# ---------------------------------------------------------------------------
@dataclass(frozen=True, slots=True)
class Laptop:
    id: int
    marca: str
    modelo: str
    precio: float
    cpu: str
    cpu_score: int
    gpu: str
    gpu_score: int
    ram_gb: int
    almacenamiento_gb: int
    pantalla_pulg: float
    pantalla_score: int
    peso_kg: float
    bateria_horas: float
    so: str
    link_compra: str = ""            # URL de la ficha en la tienda (vacío si no hay)
    tienda: str = ""                 # tienda donde se consultó el precio (Falabella, Plaza Vea…)

    @property
    def nombre(self) -> str:
        return f"{self.marca} {self.modelo}"


# ---------------------------------------------------------------------------
# Árbol de preguntas del wizard adaptativo
# ---------------------------------------------------------------------------
@dataclass(frozen=True, slots=True)
class Clausula:
    """Condición atómica sobre una respuesta: `campo ∈ en` o `campo ∉ no_en`.
    Una condición completa es una tupla de cláusulas que deben cumplirse todas (AND)."""
    campo: str
    en: tuple[Valor, ...] = ()
    no_en: tuple[Valor, ...] = ()


Condicion = tuple[Clausula, ...]


@dataclass(frozen=True, slots=True)
class Texto:
    """Un texto en dos tonos: sin jerga (básico) y preciso (técnico)."""
    basico: str
    tecnico: str

    def para(self, tono: str) -> str:
        return self.tecnico if tono == "tecnico" else self.basico


@dataclass(frozen=True, slots=True)
class Opcion:
    valor: Valor
    texto: Texto
    exige: tuple[tuple[str, str], ...] = ()                 # (atributo, nivel mínimo) -> hechos kanren
    impacto_en_pesos: tuple[tuple[str, float], ...] = ()    # (criterio, delta) -> ajuste del ranking


@dataclass(frozen=True, slots=True)
class ReglaPoda:
    si: Condicion
    quitar: tuple[Valor, ...]
    motivo: str


@dataclass(frozen=True, slots=True)
class Defecto:
    si: Condicion
    valor: Valor | tuple


@dataclass(frozen=True, slots=True)
class Pregunta:
    id: str
    etiqueta: str                       # nombre corto para el timeline
    nivel_perfil: str                   # todos | basico | tecnico
    tipo: str                           # unica | escala | multiple
    tipo_valor: str                     # entero | texto
    texto: Texto
    opciones: tuple[Opcion, ...] = ()
    condicion_activacion: Condicion = ()
    reglas_poda: tuple[ReglaPoda, ...] = ()
    valor_por_defecto: tuple[Defecto, ...] = ()
    opciones_desde: str | None = None   # "catalogo.marcas": las opciones salen del catálogo
    omitir_si_menos_de: int = 0         # se salta si quedan menos opciones que esto
    obligatoria: bool = True
    extremos: tuple[str, str] | None = None

    @property
    def condicion_completa(self) -> Condicion:
        """Condición de activación + la rama del perfil (si la pregunta no es para todos)."""
        rama = () if self.nivel_perfil == "todos" else (Clausula("rama", en=(self.nivel_perfil,)),)
        return self.condicion_activacion + rama

    def opcion(self, valor: Valor) -> Opcion | None:
        return next((o for o in self.opciones if o.valor == valor), None)


@dataclass(frozen=True, slots=True)
class Alerta:
    id: str
    despues_de: str
    si: Condicion
    mensaje: str


@dataclass(frozen=True, slots=True)
class RangoEdad:
    desde: int
    hasta: int
    etapa: str


@dataclass(frozen=True, slots=True)
class ArbolPreguntas:
    rangos_edad: tuple[RangoEdad, ...]
    exige_por_etapa: tuple[tuple[str, str, str], ...]   # (etapa, atributo, nivel)
    rama_tecnica_si: Condicion
    preguntas: tuple[Pregunta, ...]
    alertas: tuple[Alerta, ...] = ()

    @property
    def edad_minima(self) -> int:
        return min(r.desde for r in self.rangos_edad)

    @property
    def edad_maxima(self) -> int:
        return max(r.hasta for r in self.rangos_edad)

    @property
    def campos_rama(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(c.campo for c in self.rama_tecnica_si))

    def pregunta(self, pregunta_id: str) -> Pregunta | None:
        return next((p for p in self.preguntas if p.id == pregunta_id), None)


# ---------------------------------------------------------------------------
# Consulta y resultado
# ---------------------------------------------------------------------------
@dataclass(frozen=True, slots=True)
class Preferencias:
    """Respuestas ya validadas y resueltas por el wizard (incluye valores por defecto
    de las preguntas que se saltaron y los campos derivados `etapa` y `rama`)."""
    nombre: str
    edad: int
    respuestas: tuple[tuple[str, Valor], ...]
    marcas_excluidas: tuple[str, ...] = ()
    respondidas: tuple[str, ...] = ()          # preguntas que la persona vio y respondió

    def valor(self, campo: str, defecto: Valor | None = None) -> Valor | None:
        return dict(self.respuestas).get(campo, defecto)

    @property
    def presupuesto(self) -> int:
        return self.valor("presupuesto")

    @property
    def pantalla(self) -> str:
        return self.valor("pantalla", "indiferente")

    @property
    def so(self) -> str:
        return self.valor("so", "indiferente")

    @property
    def uso(self) -> str:
        return self.valor("uso")

    @property
    def etapa(self) -> str:
        return self.valor("etapa")

    @property
    def rama(self) -> str:
        return self.valor("rama", "basico")


@dataclass(frozen=True, slots=True)
class LaptopPuntuada:
    """Resultado del ranking funcional para una laptop."""
    laptop: Laptop
    puntaje: float                              # 0..1
    contribuciones: tuple[tuple[str, float], ...]  # (criterio, aporte al puntaje)
    incumplidos: tuple[tuple[str, str], ...] = ()  # (atributo, nivel requerido) que no cumple
    destacados: tuple[str, ...] = ()               # criterios donde está entre las mejores


@dataclass(frozen=True, slots=True)
class Recomendacion:
    """Una laptop recomendada y el rol (o roles) que cumple."""
    roles: tuple[str, ...]
    item: LaptopPuntuada

    @property
    def laptop(self) -> Laptop:
        return self.item.laptop

    @property
    def puntaje(self) -> float:
        return self.item.puntaje

    @property
    def incumplidos(self) -> tuple[tuple[str, str], ...]:
        return self.item.incumplidos


@dataclass(frozen=True, slots=True)
class Inferencia:
    """Todo lo que concluyó el motor lógico."""
    perfil_principal: str
    perfiles: tuple[tuple[str, str], ...]            # (perfil, pregunta que lo originó)
    requisitos: tuple[tuple[str, str, str], ...]     # (atributo, nivel mínimo, motivo)
    aptas: tuple[int, ...]                           # ids que cumplen todos los requisitos
    permitidas: tuple[int, ...]                      # ids con SO y marca válidos
    sistemas_validos: tuple[str, ...] = ()           # SO aceptados (explícito o sugerido)
    incumplimientos: dict[int, tuple[tuple[str, str], ...]] = field(default_factory=dict)
    categorias: dict[int, tuple[str, ...]] = field(default_factory=dict)

    @property
    def nombres_perfiles(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(p for p, _ in self.perfiles))


@dataclass(frozen=True, slots=True)
class PerfilBusqueda:
    """Payload que el wizard entrega al motor: filtros duros + pesos blandos."""
    sistemas_permitidos: tuple[str, ...]
    marcas_permitidas: tuple[str, ...]
    presupuesto_maximo: float | None                 # None = sin tope
    pesos: dict[str, float]                          # costo | jornada | especificaciones (suman 1)


@dataclass(frozen=True, slots=True)
class Resultado:
    preferencias: Preferencias
    inferencia: Inferencia
    pesos: dict[str, float]
    recomendaciones: tuple[Recomendacion, ...]
    modo: str        # "estricto" | "flexible" | "alternativas" (se relajó presupuesto/pantalla) | "sin_resultados"
    total_catalogo: int
    total_candidatas: int
    tiempos_ms: dict[str, float]
    perfil_busqueda: PerfilBusqueda
    alertas: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class RegistroConsulta:
    """Una fila del historial. `numero` lo asigna el repositorio al guardarla."""
    numero: int
    fecha: datetime
    perfil: str
    modo: str
    recomendada: str | None
    tiempo_total_ms: float
