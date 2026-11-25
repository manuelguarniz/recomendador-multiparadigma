"""CAPA DE DATOS — árbol de preguntas del wizard leído de archivos CSV.

El banco de preguntas vive en la carpeta `data/preguntas/`, una tabla por concepto:

  preguntas.csv     una fila por pregunta (el orden de las filas es el orden del wizard)
  respuestas.csv    una fila por opción de respuesta (pregunta_id, valor, textos, exige, impacto)
  reglas_poda.csv   opciones que se ocultan según respuestas anteriores
  derivados.csv     campos deducidos: `etapa` (rangos de edad) y `rama` (básica/técnica)
  alertas.csv       mensajes que aparecen tras una pregunta si se cumple una condición

Mini-sintaxis usada dentro de las celdas:
  condición   `campo=v1|v2; otro!=v3`   (cláusulas unidas por AND; `=` es "en", `!=` es "no en")
  exige       `cpu:media; ram:alta`     (atributo:nivel mínimo)
  impacto     `cpu:0.05; precio:-0.05`  (criterio:delta de peso)
  defecto     `etapa=escolar => valor || equilibrio`  (alternativas en orden; la última sin condición)
              `[]` es la lista vacía de una pregunta de tipo `multiple`.

Los CSV se traducen a un diccionario intermedio (`leer_crudo`) y de ahí a dataclasses
inmutables (`construir_arbol`), que además valida la coherencia del árbol al cargarlo,
para que un error en el banco de preguntas se detecte al iniciar y no en medio de una consulta.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

from recomendador.data.interfaces import ErrorPreguntas
from recomendador.modelos import (
    ATRIBUTOS_LOGICOS, CRITERIOS, NIVELES, Alerta, ArbolPreguntas, Clausula, Defecto, Opcion,
    Pregunta, RangoEdad, ReglaPoda, Texto,
)

RUTA_PREGUNTAS = Path(__file__).resolve().parent / "preguntas"
TIPOS = {"unica", "escala", "multiple"}
NIVELES_PERFIL = {"todos", "basico", "tecnico"}
TIPOS_VALOR = {"entero", "texto"}
ORIGENES_OPCIONES = {"catalogo.marcas"}
ENTERO = re.compile(r"^-?\d+$")


class PreguntasCSV:
    """Implementa RepositorioPreguntas sobre la carpeta de CSV del banco de preguntas (con caché)."""

    def __init__(self, ruta: Path | str = RUTA_PREGUNTAS) -> None:
        self._ruta = Path(ruta)
        self._cache: ArbolPreguntas | None = None

    def arbol(self) -> ArbolPreguntas:
        if self._cache is None:
            self._cache = construir_arbol(leer_crudo(self._ruta))
        return self._cache


# ---------------------------------------------------------------------------
# CSV -> diccionario intermedio
# ---------------------------------------------------------------------------
def leer_crudo(carpeta: Path | str = RUTA_PREGUNTAS) -> dict:
    """Lee los CSV de `carpeta` y devuelve el árbol como diccionario (aún sin validar)."""
    carpeta = Path(carpeta)
    filas_preguntas = _leer_tabla(carpeta / "preguntas.csv")
    tipos_campo = {"edad": "entero", "etapa": "texto", "rama": "texto"}
    tipos_campo.update({f["id"]: f.get("tipo_valor") or "texto" for f in filas_preguntas})

    def valor(texto: str, tipo: str):
        texto = texto.strip()
        return int(texto) if tipo == "entero" and ENTERO.match(texto) else texto

    def condicion(texto: str, donde: str) -> list[dict]:
        clausulas = []
        for parte in filter(None, (p.strip() for p in (texto or "").split(";"))):
            m = re.match(r"^([\w]+)\s*(!=|=)\s*(.+)$", parte)
            if not m:
                raise ErrorPreguntas(f"{donde}: condición mal escrita '{parte}' (se espera campo=a|b o campo!=a|b)")
            campo, operador, valores = m.groups()
            tipo = tipos_campo.get(campo, "texto")
            lista = [valor(v, tipo) for v in valores.split("|")]
            clausulas.append({"campo": campo, ("en" if operador == "=" else "no_en"): lista})
        return clausulas

    def pares(texto: str, donde: str, convertir=str) -> list[tuple]:
        resultado = []
        for parte in filter(None, (p.strip() for p in (texto or "").split(";"))):
            if ":" not in parte:
                raise ErrorPreguntas(f"{donde}: se esperaba 'clave:valor' y llegó '{parte}'")
            clave, dato = (x.strip() for x in parte.split(":", 1))
            try:
                resultado.append((clave, convertir(dato)))
            except ValueError as error:
                raise ErrorPreguntas(f"{donde}: valor no numérico en '{parte}'") from error
        return resultado

    def texto_doble(fila: dict, prefijo: str):
        basico, tecnico = fila.get(f"{prefijo}_basico", "").strip(), fila.get(f"{prefijo}_tecnico", "").strip()
        return {"basico": basico, "tecnico": tecnico} if tecnico and tecnico != basico else basico

    def defectos(texto: str, pregunta: dict, donde: str):
        texto = (texto or "").strip()
        if not texto:
            return None

        def uno(v: str):
            v = v.strip()
            if pregunta["tipo"] == "multiple":
                return [] if v == "[]" else [x.strip() for x in v.split("|")]
            return valor(v, pregunta["tipo_valor"])

        alternativas = [a.strip() for a in texto.split("||")]
        if len(alternativas) == 1 and "=>" not in texto:
            return uno(texto)
        resultado = []
        for alt in alternativas:
            si, _, v = alt.rpartition("=>")
            resultado.append({"si": condicion(si, donde), "valor": uno(v)} if si else {"valor": uno(v)})
        return resultado

    preguntas: dict[str, dict] = {}
    for n, fila in enumerate(filas_preguntas, start=2):
        donde = f"preguntas.csv línea {n}"
        if not fila.get("id"):
            raise ErrorPreguntas(f"{donde}: falta el id")
        p = {
            "id": fila["id"].strip(), "etiqueta": fila.get("etiqueta", "").strip(),
            "nivel_perfil": fila.get("nivel_perfil") or "todos", "tipo": fila.get("tipo") or "unica",
            "tipo_valor": fila.get("tipo_valor") or "texto", "texto": texto_doble(fila, "texto"),
            "opciones": [], "reglas_poda": [],
        }
        if fila.get("condicion_activacion"):
            p["condicion_activacion"] = condicion(fila["condicion_activacion"], donde)
        defecto = defectos(fila.get("valor_por_defecto", ""), p, donde)
        if defecto is not None:
            p["valor_por_defecto"] = defecto
        if fila.get("opciones_desde"):
            p["opciones_desde"] = fila["opciones_desde"].strip()
        if fila.get("omitir_si_menos_de"):
            p["omitir_si_menos_de"] = int(fila["omitir_si_menos_de"])
        if fila.get("obligatoria"):
            p["obligatoria"] = fila["obligatoria"].strip().lower() in ("si", "sí", "true", "1")
        if fila.get("extremo_min") or fila.get("extremo_max"):
            p["extremos"] = [fila.get("extremo_min", "").strip(), fila.get("extremo_max", "").strip()]
        preguntas[p["id"]] = p

    def pregunta_de(fila: dict, donde: str) -> dict:
        pid = (fila.get("pregunta_id") or "").strip()
        if pid not in preguntas:
            raise ErrorPreguntas(f"{donde}: la pregunta '{pid}' no existe en preguntas.csv")
        return preguntas[pid]

    for n, fila in enumerate(_leer_tabla(carpeta / "respuestas.csv"), start=2):
        donde = f"respuestas.csv línea {n}"
        p = pregunta_de(fila, donde)
        opcion = {"valor": valor(fila["valor"], p["tipo_valor"]), "texto": texto_doble(fila, "texto")}
        if fila.get("exige"):
            opcion["exige"] = [list(par) for par in pares(fila["exige"], donde)]
        if fila.get("impacto_en_pesos"):
            opcion["impacto_en_pesos"] = dict(pares(fila["impacto_en_pesos"], donde, float))
        p["opciones"].append(opcion)

    for n, fila in enumerate(_leer_tabla(carpeta / "reglas_poda.csv"), start=2):
        donde = f"reglas_poda.csv línea {n}"
        p = pregunta_de(fila, donde)
        p["reglas_poda"].append({
            "si": condicion(fila.get("si", ""), donde),
            "quitar": [valor(v, p["tipo_valor"]) for v in fila.get("quitar", "").split("|") if v.strip()],
            "motivo": fila.get("motivo", "").strip(),
        })

    etapa: dict = {"desde": "edad", "rangos": [], "exige": {}}
    rama: dict = {"tecnico_si": []}
    for n, fila in enumerate(_leer_tabla(carpeta / "derivados.csv"), start=2):
        donde = f"derivados.csv línea {n}"
        derivado, nombre = fila.get("derivado", "").strip(), fila.get("valor", "").strip()
        if derivado == "etapa":
            etapa["rangos"].append({"desde": int(fila["desde"]), "hasta": int(fila["hasta"]), "etapa": nombre})
            if fila.get("exige"):
                etapa["exige"][nombre] = [list(par) for par in pares(fila["exige"], donde)]
        elif derivado == "rama" and fila.get("si"):
            rama["tecnico_si"] = condicion(fila["si"], donde)
        elif derivado == "rama":
            rama["si_no"] = nombre
        else:
            raise ErrorPreguntas(f"{donde}: derivado desconocido '{derivado}' (se espera etapa o rama)")

    alertas = [
        {"id": f["id"].strip(), "despues_de": f["despues_de"].strip(),
         "si": condicion(f.get("si", ""), f"alertas.csv línea {n}"), "mensaje": f["mensaje"].strip()}
        for n, f in enumerate(_leer_tabla(carpeta / "alertas.csv"), start=2)
    ]
    return {"derivados": {"etapa": etapa, "rama": rama}, "preguntas": list(preguntas.values()), "alertas": alertas}


def _leer_tabla(ruta: Path) -> list[dict[str, str]]:
    try:
        with ruta.open(encoding="utf-8", newline="") as archivo:
            return [{k: (v or "") for k, v in fila.items() if k} for fila in csv.DictReader(archivo)]
    except FileNotFoundError as error:
        raise ErrorPreguntas(f"No se encontró {ruta.name} del banco de preguntas en {ruta.parent}") from error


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
