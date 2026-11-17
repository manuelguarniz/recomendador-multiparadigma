"""
PARADIGMA IMPERATIVO / ORIENTADO A OBJETOS — controlador principal.

Responsabilidades:
  * Validar la entrada del formulario paso a paso (if/for, acumulando errores).
  * Coordinar el flujo: funcional -> lógico -> decisión -> funcional.
  * Mantener estado de la aplicación (historial de consultas, estadísticas).
  * Medir el tiempo de cada etapa para el análisis de desempeño.

El controlador NO contiene reglas ni fórmulas: delega en `logic_rules`
(qué laptops son aptas y por qué) y en `processor` (cómo se ordenan).
"""
from __future__ import annotations

import time
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from typing import Mapping

from recomendador import logic_rules, processor
from recomendador.controller.repositorio import RepositorioLaptops
from recomendador.modelos import Laptop, Preferencias, Resultado

# Opciones válidas de cada pregunta (también las usa la interfaz para dibujar el formulario)
OPCIONES: dict[str, tuple] = {
    "presupuesto": (1, 2, 3, 4, 5),
    "uso": ("estudios", "programacion", "diseno", "gaming", "ingenieria", "multimedia"),
    "etapa": ("escolar", "universitario", "profesional", "adulto_mayor"),
    "prioridad": ("rendimiento", "valor", "equilibrio"),
    "portabilidad": (1, 2, 3),
    "bateria": (1, 2, 3, 4, 5),
    "juegos": (0, 1, 2),
    "almacenamiento": (1, 2, 3),
    "nivel_tecnico": (1, 2, 3),
    "anios_uso": (1, 2, 3),
    "pantalla": ("indiferente", "13-14", "15-16", "17+"),
    "so": ("indiferente", "WINDOWS", "MACOS", "LINUX"),
}
CAMPOS_ENTEROS = {"presupuesto", "portabilidad", "bateria", "juegos",
                  "almacenamiento", "nivel_tecnico", "anios_uso"}


class ErrorValidacion(Exception):
    def __init__(self, errores: dict[str, str]) -> None:
        super().__init__("Datos del formulario inválidos")
        self.errores = errores


@dataclass
class RegistroConsulta:
    numero: int
    fecha: datetime
    perfil: str
    modo: str
    recomendada: str | None
    tiempo_total_ms: float


class RecomendadorController:
    def __init__(self, repositorio: RepositorioLaptops | None = None, cantidad: int = 3) -> None:
        self._repositorio = repositorio or RepositorioLaptops()
        self._cantidad = cantidad
        self._historial: list[RegistroConsulta] = []

    # ------------------------------------------------------------------ entrada
    def validar(self, datos: Mapping[str, object]) -> Preferencias:
        """Convierte el formulario en Preferencias o lanza ErrorValidacion."""
        errores: dict[str, str] = {}
        valores: dict[str, object] = {}

        for campo, permitidos in OPCIONES.items():
            crudo = datos.get(campo)
            if crudo is None or str(crudo).strip() == "":
                errores[campo] = "Esta pregunta es obligatoria"
                continue
            valor: object = str(crudo).strip()
            if campo in CAMPOS_ENTEROS:
                try:
                    valor = int(valor)
                except ValueError:
                    errores[campo] = "Debe ser un número"
                    continue
            if valor not in permitidos:
                errores[campo] = "Opción no válida"
                continue
            valores[campo] = valor

        marcas_validas = set(self.marcas_disponibles())
        excluidas = self._lista(datos, "marcas_excluidas")
        desconocidas = [m for m in excluidas if m not in marcas_validas]
        if desconocidas:
            errores["marcas_excluidas"] = f"Marcas desconocidas: {', '.join(desconocidas)}"
        elif len(excluidas) == len(marcas_validas):
            errores["marcas_excluidas"] = "No puedes excluir todas las marcas"

        if errores:
            raise ErrorValidacion(errores)
        return Preferencias(**valores, marcas_excluidas=tuple(excluidas))

    # ------------------------------------------------------------------ flujo
    def procesar(self, datos: Mapping[str, object]) -> Resultado:
        tiempos: dict[str, float] = {}
        inicio_total = time.perf_counter()

        preferencias = self.validar(datos)
        catalogo = self._repositorio.listar()

        # 1. FUNCIONAL: filtros numéricos y conversión a hechos lógicos
        t = time.perf_counter()
        candidatas = processor.prefiltrar(catalogo, preferencias)
        hechos = processor.extraer_hechos(candidatas)
        tiempos["funcional_filtrado"] = self._ms(t)

        # 2. LÓGICO: perfil, requisitos, laptops aptas e incumplimientos
        t = time.perf_counter()
        inferencia = logic_rules.inferir(preferencias, candidatas, hechos)
        tiempos["logico_inferencia"] = self._ms(t)

        # 3. IMPERATIVO: decidir qué conjunto se rankea
        if inferencia.aptas:
            modo = "estricto"
            seleccion = processor.seleccionar_por_ids(candidatas, inferencia.aptas)
        elif inferencia.permitidas:
            # Nadie cumple todo: se relajan los requisitos y se penaliza cada incumplimiento
            modo = "flexible"
            seleccion = processor.seleccionar_por_ids(candidatas, inferencia.permitidas)
        else:
            modo = "sin_resultados"
            seleccion = ()

        # 4. FUNCIONAL: pesos y ranking
        t = time.perf_counter()
        pesos = processor.calcular_pesos(inferencia.perfil_principal, inferencia.nombres_perfiles,
                                         preferencias)
        incumplimientos = inferencia.incumplimientos if modo == "flexible" else {}
        ranking = processor.rankear(seleccion, pesos, incumplimientos, self._cantidad)
        tiempos["funcional_ranking"] = self._ms(t)
        tiempos["total"] = self._ms(inicio_total)

        resultado = Resultado(
            preferencias=preferencias, inferencia=inferencia, pesos=pesos,
            recomendaciones=ranking, modo=modo, total_catalogo=len(catalogo),
            total_candidatas=len(candidatas), tiempos_ms=tiempos,
        )
        self._registrar(resultado)
        return resultado

    # ------------------------------------------------------------------ consultas
    def catalogo(self, marca: str = "", so: str = "", orden: str = "precio_asc") -> tuple[Laptop, ...]:
        return processor.consultar_catalogo(self._repositorio.listar(), marca, so, orden)

    def categorias(self) -> dict[int, tuple[str, ...]]:
        """Categoría de cada laptop del catálogo, inferida por el motor lógico."""
        laptops = self._repositorio.listar()
        base = logic_rules.construir_base(None, laptops, processor.extraer_hechos(laptops))
        return logic_rules.consultar_categorias(base)

    def detalle(self, laptop_id: int) -> Laptop | None:
        return self._repositorio.buscar(laptop_id)

    def marcas_disponibles(self) -> tuple[str, ...]:
        return processor.valores_unicos(self._repositorio.listar(), "marca")

    def sistemas_disponibles(self) -> tuple[str, ...]:
        return processor.valores_unicos(self._repositorio.listar(), "so")

    @property
    def historial(self) -> tuple[RegistroConsulta, ...]:
        return tuple(reversed(self._historial))

    def estadisticas(self) -> dict[str, object]:
        if not self._historial:
            return {"consultas": 0}
        tiempos = [r.tiempo_total_ms for r in self._historial]
        return {
            "consultas": len(self._historial),
            "perfiles": Counter(r.perfil for r in self._historial).most_common(),
            "modos": Counter(r.modo for r in self._historial).most_common(),
            "tiempo_promedio_ms": round(sum(tiempos) / len(tiempos), 2),
            "tiempo_maximo_ms": round(max(tiempos), 2),
        }

    # ------------------------------------------------------------------ auxiliares
    def _registrar(self, resultado: Resultado) -> None:
        mejor = resultado.recomendaciones[0].laptop.nombre if resultado.recomendaciones else None
        self._historial.append(RegistroConsulta(
            numero=len(self._historial) + 1, fecha=datetime.now(),
            perfil=resultado.inferencia.perfil_principal, modo=resultado.modo,
            recomendada=mejor, tiempo_total_ms=resultado.tiempos_ms["total"],
        ))

    @staticmethod
    def _lista(datos: Mapping[str, object], campo: str) -> list[str]:
        if hasattr(datos, "getlist"):          # formulario de Flask (MultiDict)
            return [v for v in datos.getlist(campo) if v]
        valor = datos.get(campo) or []
        return [valor] if isinstance(valor, str) else list(valor)

    @staticmethod
    def _ms(inicio: float) -> float:
        return round((time.perf_counter() - inicio) * 1000, 2)
