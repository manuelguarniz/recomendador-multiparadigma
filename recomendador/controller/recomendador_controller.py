"""
PARADIGMA IMPERATIVO / ORIENTADO A OBJETOS — controlador principal.

Responsabilidades:
  * Validar los datos personales y recorrer el árbol de preguntas EN ORDEN,
    pregunta por pregunta (bucle for, acumulando errores). En cada paso le pide
    al motor lógico si la pregunta está activa, qué opciones se podaron y cuál
    es el valor por defecto si se saltó.
  * Coordinar el flujo: funcional -> lógico -> decisión -> funcional.
  * Registrar cada consulta en el historial (a través de su repositorio).
  * Medir el tiempo de cada etapa para el análisis de desempeño.

El controlador NO sabe cómo se guardan los datos: recibe repositorios que
cumplen los Protocol de `recomendador.data.interfaces`.
"""
from __future__ import annotations

import re
import time
from collections import Counter
from datetime import datetime
from typing import Mapping

from recomendador import logic_rules, processor
from recomendador.data import Repositorios, repositorios_por_defecto
from recomendador.data.interfaces import RepositorioCatalogo, RepositorioHistorial, RepositorioPreguntas
from recomendador.modelos import (
    ArbolPreguntas, Laptop, PerfilBusqueda, Preferencias, Pregunta, RegistroConsulta, Resultado,
)

PATRON_NOMBRE = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ' -]{2,40}$")


class ErrorValidacion(Exception):
    def __init__(self, errores: dict[str, str]) -> None:
        super().__init__("Datos del formulario inválidos")
        self.errores = errores


class RecomendadorController:
    def __init__(self, catalogo: RepositorioCatalogo | None = None,
                 historial: RepositorioHistorial | None = None,
                 preguntas: RepositorioPreguntas | None = None) -> None:
        defecto: Repositorios | None = None
        if catalogo is None or historial is None or preguntas is None:
            defecto = repositorios_por_defecto()
        self._catalogo = catalogo or defecto.catalogo
        self._historial = historial or defecto.historial
        self._preguntas = preguntas or defecto.preguntas
        self._mapa_marcas: dict[str, tuple[str, ...]] | None = None

    # ------------------------------------------------------------------ datos personales
    def datos_personales(self, datos: Mapping[str, object]) -> dict[str, object]:
        """Valida nombre y edad. Devuelve {nombre, edad, etapa, tono} o lanza ErrorValidacion."""
        arbol = self.arbol()
        errores: dict[str, str] = {}
        nombre = " ".join(str(datos.get("nombre") or "").split())
        if not nombre:
            errores["nombre"] = "Cuéntanos tu nombre"
        elif not PATRON_NOMBRE.match(nombre):
            errores["nombre"] = "Usa solo letras y espacios (de 2 a 40 caracteres)"

        edad_cruda = str(datos.get("edad") or "").strip()
        edad = 0
        if not edad_cruda:
            errores["edad"] = "Cuéntanos tu edad"
        else:
            try:
                edad = int(edad_cruda)
            except ValueError:
                errores["edad"] = "La edad debe ser un número entero"
            else:
                if not arbol.edad_minima <= edad <= arbol.edad_maxima:
                    errores["edad"] = f"La edad debe estar entre {arbol.edad_minima} y {arbol.edad_maxima} años"
        if errores:
            raise ErrorValidacion(errores)

        etapa = processor.etapa_por_edad(edad, arbol.rangos_edad)
        tono = "basico" if etapa in ("escolar", "adulto_mayor") else "tecnico"
        return {"nombre": nombre, "edad": edad, "etapa": etapa, "tono": tono}

    # ------------------------------------------------------------------ wizard
    def validar(self, datos: Mapping[str, object]) -> Preferencias:
        """Convierte el formulario completo en Preferencias o lanza ErrorValidacion."""
        preferencias, _ = self._resolver(datos)
        return preferencias

    def _resolver(self, datos: Mapping[str, object]) -> tuple[Preferencias, tuple[str, ...]]:
        personales = self.datos_personales(datos)
        arbol = self.arbol()
        estado = logic_rules.EstadoWizard(self._catalogo.listar())
        estado.agregar("edad", personales["edad"])
        estado.agregar("etapa", personales["etapa"])

        errores: dict[str, str] = {}
        respondidas: list[str] = []
        marcas_excluidas: tuple[str, ...] = ()

        for pregunta in arbol.preguntas:
            # 'rama' se deduce en cuanto se conocen los campos de los que depende
            if "rama" not in estado.conocidos and set(arbol.campos_rama) <= set(estado.conocidos):
                estado.agregar("rama", estado.rama(arbol))

            valor, error, respondida = self._resolver_pregunta(pregunta, estado, datos)
            if error:
                errores[pregunta.id] = error
            if respondida:
                respondidas.append(pregunta.id)

            if pregunta.tipo == "multiple":
                marcas_excluidas = tuple(valor or ())
            elif valor is not None:
                estado.agregar(pregunta.id, valor)

        if errores:
            raise ErrorValidacion(errores)

        alertas = tuple(a.mensaje for a in estado.alertas(arbol.alertas, respondidas))
        respuestas = tuple((c, v) for c, v in estado.conocidos.items())
        preferencias = Preferencias(
            nombre=personales["nombre"], edad=personales["edad"], respuestas=respuestas,
            marcas_excluidas=marcas_excluidas, respondidas=tuple(respondidas),
        )
        return preferencias, alertas

    def _resolver_pregunta(self, pregunta: Pregunta, estado: logic_rules.EstadoWizard,
                           datos: Mapping[str, object]) -> tuple[object, str | None, bool]:
        """Un paso del árbol. Devuelve (valor efectivo, error, ¿la respondió la persona?).
        Si la pregunta está inactiva (o queda con muy pocas opciones) se usa su valor por defecto."""
        opciones = self._opciones_validas(pregunta, estado)
        activa = estado.activa(pregunta)
        if activa and pregunta.omitir_si_menos_de and len(opciones) < pregunta.omitir_si_menos_de:
            activa = False
        if not activa:
            return estado.defecto(pregunta), None, False
        valor, error = self._leer(pregunta, datos, opciones)
        if error:
            return estado.defecto(pregunta), error, False
        return valor, None, True

    def _opciones_validas(self, pregunta: Pregunta, estado: logic_rules.EstadoWizard) -> tuple:
        if pregunta.opciones_desde == "catalogo.marcas":
            base = estado.marcas_compatibles() if {"so", "nivel_tecnico"} <= set(estado.conocidos) else ()
        else:
            base = tuple(o.valor for o in pregunta.opciones)
        podadas = estado.podadas(pregunta)
        return tuple(v for v in base if v not in podadas)

    @staticmethod
    def _leer(pregunta: Pregunta, datos: Mapping[str, object], opciones: tuple):
        """Lee y valida la respuesta de una pregunta activa. Devuelve (valor, error)."""
        if pregunta.tipo == "multiple":
            elegidas = RecomendadorController._lista(datos, pregunta.id)
            fuera = [v for v in elegidas if v not in opciones]
            if fuera:
                return None, f"Opciones que no aplican: {', '.join(fuera)}"
            if pregunta.opciones_desde == "catalogo.marcas" and opciones and len(set(elegidas)) >= len(opciones):
                return None, "No puedes excluir todas las marcas disponibles para tu sistema"
            return tuple(dict.fromkeys(elegidas)), None

        crudo = datos.get(pregunta.id)
        if crudo is None or str(crudo).strip() == "":
            return None, "Esta pregunta es obligatoria"
        valor: object = str(crudo).strip()
        if pregunta.tipo_valor == "entero":
            try:
                valor = int(valor)
            except ValueError:
                return None, "Debe ser un número"
        if pregunta.opcion(valor) is None:
            return None, "Opción no válida"
        if valor not in opciones:
            return None, "Esa opción no aplica según tus respuestas anteriores"
        return valor, None

    # ------------------------------------------------------------------ flujo
    def procesar(self, datos: Mapping[str, object]) -> Resultado:
        tiempos: dict[str, float] = {}
        inicio_total = time.perf_counter()

        # 0. IMPERATIVO + LÓGICO: recorrer el árbol, validar y aplicar la poda
        t = time.perf_counter()
        preferencias, alertas = self._resolver(datos)
        tiempos["wizard_validacion"] = self._ms(t)
        arbol = self.arbol()
        catalogo = self._catalogo.listar()

        # 1. FUNCIONAL: filtros numéricos y conversión a hechos lógicos
        t = time.perf_counter()
        candidatas = processor.prefiltrar(catalogo, preferencias)
        hechos = processor.extraer_hechos(candidatas)
        exigencias = processor.hechos_exigencias(arbol)
        tiempos["funcional_filtrado"] = self._ms(t)

        # 2. LÓGICO: perfil, requisitos, laptops aptas e incumplimientos
        t = time.perf_counter()
        inferencia = logic_rules.inferir(preferencias, candidatas, hechos, exigencias)
        tiempos["logico_inferencia"] = self._ms(t)

        # 3. IMPERATIVO: decidir qué conjunto se rankea
        if inferencia.aptas:
            modo = "estricto"
            seleccion = processor.seleccionar_por_ids(candidatas, inferencia.aptas)
        elif inferencia.permitidas:
            modo = "flexible"
            seleccion = processor.seleccionar_por_ids(candidatas, inferencia.permitidas)
        else:
            # Nadie en presupuesto/pantalla con SO y marca válidos: se relajan presupuesto
            # y pantalla, pero nunca el SO elegido ni las marcas excluidas.
            alternativas = logic_rules.permitidas_en(preferencias, catalogo)
            modo = "alternativas" if alternativas else "sin_resultados"
            seleccion = processor.seleccionar_por_ids(catalogo, alternativas)

        # 4. FUNCIONAL: pesos (perfil + impacto de cada respuesta) y 4 recomendaciones por rol
        t = time.perf_counter()
        ajustes = processor.impactos_en_pesos(arbol, preferencias.respuestas)
        pesos = processor.calcular_pesos(inferencia.perfil_principal, inferencia.nombres_perfiles, ajustes)
        incumplimientos = inferencia.incumplimientos if modo == "flexible" else {}
        recomendaciones = processor.recomendar_por_rol(seleccion, pesos, incumplimientos)
        perfil_busqueda = PerfilBusqueda(
            sistemas_permitidos=inferencia.sistemas_validos,
            marcas_permitidas=processor.marcas_permitidas(catalogo, inferencia.sistemas_validos,
                                                          preferencias.marcas_excluidas),
            presupuesto_maximo=self._tope(preferencias.presupuesto),
            pesos=processor.pesos_agregados(pesos),
        )
        tiempos["funcional_ranking"] = self._ms(t)
        tiempos["total"] = self._ms(inicio_total)

        resultado = Resultado(
            preferencias=preferencias, inferencia=inferencia, pesos=pesos,
            recomendaciones=recomendaciones, modo=modo, total_catalogo=len(catalogo),
            total_candidatas=len(candidatas), tiempos_ms=tiempos,
            perfil_busqueda=perfil_busqueda, alertas=alertas,
        )
        self._registrar(resultado)
        return resultado

    # ------------------------------------------------------------------ consultas
    def arbol(self) -> ArbolPreguntas:
        return self._preguntas.arbol()

    def mapa_marcas(self) -> dict[str, tuple[str, ...]]:
        """Marcas compatibles por (SO, nivel técnico), para podar la pregunta en el navegador."""
        if self._mapa_marcas is None:
            so = self.arbol().pregunta("so")
            nivel = self.arbol().pregunta("nivel_tecnico")
            self._mapa_marcas = logic_rules.mapa_marcas_por_so(
                self._catalogo.listar(),
                [o.valor for o in so.opciones] if so else [],
                [o.valor for o in nivel.opciones] if nivel else [],
            )
        return self._mapa_marcas

    def catalogo(self, marca: str = "", so: str = "", orden: str = "precio_asc",
                 tienda: str = "") -> tuple[Laptop, ...]:
        return processor.consultar_catalogo(self._catalogo.listar(), marca, so, orden, tienda)

    def categorias(self) -> dict[int, tuple[str, ...]]:
        """Categoría de cada laptop del catálogo, inferida por el motor lógico."""
        laptops = self._catalogo.listar()
        return logic_rules.categorias_del_catalogo(processor.extraer_hechos(laptops))

    def detalle(self, laptop_id: int) -> Laptop | None:
        return self._catalogo.buscar(laptop_id)

    def marcas_disponibles(self) -> tuple[str, ...]:
        return processor.valores_unicos(self._catalogo.listar(), "marca")

    def sistemas_disponibles(self) -> tuple[str, ...]:
        return processor.valores_unicos(self._catalogo.listar(), "so")

    def tiendas_disponibles(self) -> tuple[str, ...]:
        return tuple(t for t in processor.valores_unicos(self._catalogo.listar(), "tienda") if t)

    @property
    def historial(self) -> tuple[RegistroConsulta, ...]:
        return self._historial.listar()

    def estadisticas(self) -> dict[str, object]:
        registros = self._historial.listar()
        if not registros:
            return {"consultas": 0}
        tiempos = [r.tiempo_total_ms for r in registros]
        return {
            "consultas": len(registros),
            "perfiles": Counter(r.perfil for r in registros).most_common(),
            "modos": Counter(r.modo for r in registros).most_common(),
            "tiempo_promedio_ms": round(sum(tiempos) / len(tiempos), 2),
            "tiempo_maximo_ms": round(max(tiempos), 2),
        }

    # ------------------------------------------------------------------ auxiliares
    def _registrar(self, resultado: Resultado) -> None:
        # El nombre y la edad NO se guardan: el historial es compartido entre visitantes.
        mejor = resultado.recomendaciones[0].laptop.nombre if resultado.recomendaciones else None
        self._historial.agregar(RegistroConsulta(
            numero=0, fecha=datetime.now(),
            perfil=resultado.inferencia.perfil_principal, modo=resultado.modo,
            recomendada=mejor, tiempo_total_ms=resultado.tiempos_ms["total"],
        ))

    @staticmethod
    def _tope(presupuesto: int) -> float | None:
        tope = processor.PRECIO_MAXIMO.get(presupuesto)
        return None if tope is None or tope == float("inf") else tope

    @staticmethod
    def _lista(datos: Mapping[str, object], campo: str) -> list[str]:
        if hasattr(datos, "getlist"):          # formulario de Flask (MultiDict)
            return [v for v in datos.getlist(campo) if v]
        valor = datos.get(campo) or []
        return [valor] if isinstance(valor, str) else list(valor)

    @staticmethod
    def _ms(inicio: float) -> float:
        return round((time.perf_counter() - inicio) * 1000, 2)
