"""
Modelos del dominio compartidos por todos los módulos.

Se usan dataclasses *inmutables* (frozen=True): el módulo funcional nunca
modifica un objeto, siempre crea uno nuevo.
"""
from __future__ import annotations

from dataclasses import dataclass, field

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

    @property
    def nombre(self) -> str:
        return f"{self.marca} {self.modelo}"


@dataclass(frozen=True, slots=True)
class Preferencias:
    """Respuestas del cuestionario, ya validadas y tipadas."""
    presupuesto: int          # 1: < S/2000 ... 5: > S/7000
    uso: str                  # estudios | programacion | diseno | gaming | ingenieria | multimedia
    etapa: str                # escolar | universitario | profesional | adulto_mayor
    prioridad: str            # rendimiento | valor | equilibrio
    portabilidad: int         # 1 casi nunca sale ... 3 a diario
    bateria: int              # 1..5
    juegos: int               # 0 no, 1 ligeros, 2 exigentes
    almacenamiento: int       # 1 poco, 2 moderado, 3 mucho
    nivel_tecnico: int        # 1 básico ... 3 avanzado
    anios_uso: int            # 1: 2-3 años, 2: 4-5, 3: más de 5
    pantalla: str             # indiferente | 13-14 | 15-16 | 17+
    so: str                   # indiferente | WINDOWS | MACOS | LINUX
    marcas_excluidas: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class LaptopPuntuada:
    """Resultado del ranking funcional para una laptop."""
    laptop: Laptop
    puntaje: float                              # 0..1
    contribuciones: tuple[tuple[str, float], ...]  # (criterio, aporte al puntaje)
    incumplidos: tuple[tuple[str, str], ...] = ()  # (atributo, nivel requerido) que no cumple
    destacados: tuple[str, ...] = ()               # criterios donde está entre las mejores


@dataclass(frozen=True, slots=True)
class Inferencia:
    """Todo lo que concluyó el motor lógico."""
    perfil_principal: str
    perfiles: tuple[tuple[str, str], ...]            # (perfil, pregunta que lo originó)
    requisitos: tuple[tuple[str, str, str], ...]     # (atributo, nivel mínimo, motivo)
    aptas: tuple[int, ...]                           # ids que cumplen todos los requisitos
    permitidas: tuple[int, ...]                      # ids con SO y marca válidos
    incumplimientos: dict[int, tuple[tuple[str, str], ...]] = field(default_factory=dict)
    categorias: dict[int, tuple[str, ...]] = field(default_factory=dict)

    @property
    def nombres_perfiles(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(p for p, _ in self.perfiles))


@dataclass(frozen=True, slots=True)
class Resultado:
    preferencias: Preferencias
    inferencia: Inferencia
    pesos: dict[str, float]
    recomendaciones: tuple[LaptopPuntuada, ...]
    modo: str                     # "estricto" (todas cumplen) | "flexible" (se relajaron requisitos) | "sin_resultados"
    total_catalogo: int
    total_candidatas: int
    tiempos_ms: dict[str, float]
