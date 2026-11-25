"""CAPA DE DATOS — árbol de preguntas del wizard leído de `preguntas.json`.

Convierte el JSON en dataclasses inmutables (`ArbolPreguntas`) y valida su
coherencia al cargarlo, para que un error en el banco de preguntas se detecte
al iniciar y no en medio de una consulta.
"""
from __future__ import annotations

import json
from pathlib import Path

from recomendador.data.interfaces import ErrorPreguntas
from recomendador.modelos import (
    ATRIBUTOS_LOGICOS, CRITERIOS, NIVELES, Alerta, ArbolPreguntas, Clausula, Defecto, Opcion,
    Pregunta, RangoEdad, ReglaPoda, Texto,
)

RUTA_PREGUNTAS = Path(__file__).resolve().parent / "preguntas.json"
TIPOS = {"unica", "escala", "multiple"}
NIVELES_PERFIL = {"todos", "basico", "tecnico"}
TIPOS_VALOR = {"entero", "texto"}
ORIGENES_OPCIONES = {"catalogo.marcas"}


class PreguntasJSON:
    """Implementa RepositorioPreguntas sobre un archivo JSON (con caché)."""

    def __init__(self, ruta: Path | str = RUTA_PREGUNTAS) -> None:
        self._ruta = Path(ruta)
        self._cache: ArbolPreguntas | None = None

    def arbol(self) -> ArbolPreguntas:
        if self._cache is None:
            try:
                crudo = json.loads(self._ruta.read_text(encoding="utf-8"))
            except FileNotFoundError as error:
                raise ErrorPreguntas(f"No se encontró el árbol de preguntas en {self._ruta}") from error
            except json.JSONDecodeError as error:
                raise ErrorPreguntas(f"El árbol de preguntas no es un JSON válido: {error}") from error
            self._cache = construir_arbol(crudo)
        return self._cache


# ---------------------------------------------------------------------------
# Conversión dict -> dataclasses
# ---------------------------------------------------------------------------
def _texto(crudo) -> Texto:
    if isinstance(crudo, str):
        return Texto(crudo, crudo)
    return Texto(crudo["basico"], crudo.get("tecnico", crudo["basico"]))


def _condicion(crudo) -> tuple[Clausula, ...]:
    clausulas = []
    for c in crudo or ():
        en, no_en = tuple(c.get("en", ())), tuple(c.get("no_en", ()))
        if bool(en) == bool(no_en):
            raise ErrorPreguntas(f"La cláusula sobre '{c.get('campo')}' debe tener 'en' o 'no_en' (solo uno)")
        clausulas.append(Clausula(c["campo"], en, no_en))
    return tuple(clausulas)


def _defectos(crudo) -> tuple[Defecto, ...]:
    if crudo is None:
        return ()
    if isinstance(crudo, list) and crudo and isinstance(crudo[0], dict) and "valor" in crudo[0]:
        return tuple(Defecto(_condicion(d.get("si")), _valor_defecto(d["valor"])) for d in crudo)
    return (Defecto((), _valor_defecto(crudo)),)


def _valor_defecto(valor):
    return tuple(valor) if isinstance(valor, list) else valor


def _opcion(crudo) -> Opcion:
    return Opcion(
        valor=crudo["valor"],
        texto=_texto(crudo["texto"]),
        exige=tuple(tuple(par) for par in crudo.get("exige", ())),
        impacto_en_pesos=tuple((c, float(d)) for c, d in crudo.get("impacto_en_pesos", {}).items()),
    )


def _pregunta(crudo) -> Pregunta:
    try:
        return Pregunta(
            id=crudo["id"],
            etiqueta=crudo["etiqueta"],
            nivel_perfil=crudo.get("nivel_perfil", "todos"),
            tipo=crudo.get("tipo", "unica"),
            tipo_valor=crudo.get("tipo_valor", "texto"),
            texto=_texto(crudo["texto"]),
            opciones=tuple(_opcion(o) for o in crudo.get("opciones", ())),
            condicion_activacion=_condicion(crudo.get("condicion_activacion")),
            reglas_poda=tuple(ReglaPoda(_condicion(r["si"]), tuple(r["quitar"]), r.get("motivo", ""))
                              for r in crudo.get("reglas_poda", ())),
            valor_por_defecto=_defectos(crudo.get("valor_por_defecto")),
            opciones_desde=crudo.get("opciones_desde"),
            omitir_si_menos_de=int(crudo.get("omitir_si_menos_de", 0)),
            obligatoria=bool(crudo.get("obligatoria", True)),
            extremos=tuple(crudo["extremos"]) if crudo.get("extremos") else None,
        )
    except KeyError as error:
        raise ErrorPreguntas(f"A la pregunta '{crudo.get('id', '?')}' le falta el campo {error}") from error


def construir_arbol(crudo: dict) -> ArbolPreguntas:
    derivados = crudo.get("derivados", {})
    etapa = derivados.get("etapa", {})
    arbol = ArbolPreguntas(
        rangos_edad=tuple(RangoEdad(r["desde"], r["hasta"], r["etapa"]) for r in etapa.get("rangos", ())),
        exige_por_etapa=tuple((e, a, n) for e, pares in etapa.get("exige", {}).items() for a, n in pares),
        rama_tecnica_si=_condicion(derivados.get("rama", {}).get("tecnico_si")),
        preguntas=tuple(_pregunta(p) for p in crudo.get("preguntas", ())),
        alertas=tuple(Alerta(a["id"], a["despues_de"], _condicion(a["si"]), a["mensaje"])
                      for a in crudo.get("alertas", ())),
    )
    validar_arbol(arbol)
    return arbol


# ---------------------------------------------------------------------------
# Validación de coherencia
# ---------------------------------------------------------------------------
def validar_arbol(arbol: ArbolPreguntas) -> None:
    errores: list[str] = []
    if not arbol.rangos_edad:
        errores.append("Faltan los rangos de edad (derivados.etapa.rangos)")
    if not arbol.preguntas:
        errores.append("El árbol no tiene preguntas")

    # Campos disponibles en orden: primero los derivados de la edad; 'rama' aparece
    # cuando ya se respondieron todos los campos de los que depende.
    disponibles = {"edad", "etapa"}
    rama_lista = False
    ids_vistos: set[str] = set()

    for p in arbol.preguntas:
        if not rama_lista and set(arbol.campos_rama) <= disponibles:
            disponibles.add("rama")
            rama_lista = True
        if p.id in ids_vistos:
            errores.append(f"Id de pregunta repetido: {p.id}")
        ids_vistos.add(p.id)
        if p.tipo not in TIPOS:
            errores.append(f"{p.id}: tipo '{p.tipo}' no válido")
        if p.nivel_perfil not in NIVELES_PERFIL:
            errores.append(f"{p.id}: nivel_perfil '{p.nivel_perfil}' no válido")
        if p.tipo_valor not in TIPOS_VALOR:
            errores.append(f"{p.id}: tipo_valor '{p.tipo_valor}' no válido")
        if p.opciones_desde and p.opciones_desde not in ORIGENES_OPCIONES:
            errores.append(f"{p.id}: opciones_desde '{p.opciones_desde}' no soportado")
        if not p.opciones and not p.opciones_desde:
            errores.append(f"{p.id}: no tiene opciones")

        condiciones = [p.condicion_completa, *(r.si for r in p.reglas_poda), *(d.si for d in p.valor_por_defecto)]
        for clausula in (c for cond in condiciones for c in cond):
            if clausula.campo not in disponibles:
                errores.append(f"{p.id}: usa '{clausula.campo}' antes de que esté respondido o derivado")

        puede_saltarse = bool(p.condicion_completa) or p.omitir_si_menos_de > 0 or not p.obligatoria
        if puede_saltarse and not p.valor_por_defecto:
            errores.append(f"{p.id}: puede saltarse, así que necesita valor_por_defecto")

        valores = {o.valor for o in p.opciones}
        if p.opciones and not p.opciones_desde:
            for regla in p.reglas_poda:
                if not set(regla.quitar) <= valores:
                    errores.append(f"{p.id}: una regla de poda quita valores que no son opciones")
            for d in p.valor_por_defecto:
                if p.tipo != "multiple" and d.valor not in valores and not _valor_neutro(p, d.valor):
                    errores.append(f"{p.id}: el valor por defecto {d.valor!r} no es una opción")
        for o in p.opciones:
            if p.tipo_valor == "entero" and not isinstance(o.valor, int):
                errores.append(f"{p.id}: la opción {o.valor!r} debe ser entera")
            for atributo, nivel in o.exige:
                if atributo not in ATRIBUTOS_LOGICOS or nivel not in NIVELES:
                    errores.append(f"{p.id}: exige ({atributo}, {nivel}) no válido")
            for criterio, _ in o.impacto_en_pesos:
                if criterio not in CRITERIOS:
                    errores.append(f"{p.id}: impacto_en_pesos sobre criterio desconocido '{criterio}'")
        disponibles.add(p.id)

    if not rama_lista and any(p.nivel_perfil != "todos" for p in arbol.preguntas):
        errores.append("Hay preguntas por rama, pero los campos de la rama nunca se responden")
    ids = {p.id for p in arbol.preguntas}
    for alerta in arbol.alertas:
        if alerta.despues_de not in ids:
            errores.append(f"Alerta {alerta.id}: 'despues_de' apunta a una pregunta inexistente")
    if errores:
        raise ErrorPreguntas("Árbol de preguntas incoherente:\n- " + "\n- ".join(errores))


def _valor_neutro(pregunta: Pregunta, valor) -> bool:
    """Valores por defecto que no son una opción visible pero sí válidos (p. ej. juegos=0: 'no juega')."""
    return pregunta.tipo_valor == "entero" and isinstance(valor, int)
