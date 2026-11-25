"""Pruebas del wizard adaptativo: datos personales, rama, activación, poda y defectos.
El servidor debe aplicar las mismas reglas que el navegador, aunque el formulario se manipule."""
import pytest

from recomendador.controller import ErrorValidacion

ESCOLAR = {"nombre": "Luis", "edad": 10, "uso": "estudios", "presupuesto": 1, "carga": "ligera",
           "portabilidad": 3, "bateria": 3, "almacenamiento": 1, "clases_virtuales": "no", "so": "indiferente"}

INGENIERO = {"nombre": "Rosa", "edad": 21, "uso": "programacion", "presupuesto": 4, "prioridad": "rendimiento",
             "virtualizacion": "ocasional", "cpu_gama": "media", "ram_min": 16, "peso_max": "hasta_2",
             "horas_bateria": "media", "gpu": "integrada", "almacenamiento": 2, "anios_uso": 2,
             "pantalla": "indiferente", "desarrollo": "web", "ia_local": "no", "calidad_pantalla": "normal",
             "clases_virtuales": "no"}


def enviar(controlador, base, **cambios):
    datos = {k: (v if isinstance(v, list) else str(v)) for k, v in {**base, **cambios}.items()}
    return controlador.validar(datos)


# ---------------------------------------------------------------- datos personales
@pytest.mark.parametrize("cambio, campo", [
    ({"nombre": ""}, "nombre"), ({"nombre": "R2D2"}, "nombre"), ({"nombre": "A"}, "nombre"),
    ({"edad": ""}, "edad"), ({"edad": "diez"}, "edad"), ({"edad": "4"}, "edad"), ({"edad": "130"}, "edad"),
])
def test_datos_personales_invalidos(controlador, cambio, campo):
    with pytest.raises(ErrorValidacion) as error:
        controlador.datos_personales({"nombre": "Ana", "edad": "20", **cambio})
    assert campo in error.value.errores


def test_datos_personales_definen_etapa_y_tono(controlador):
    assert controlador.datos_personales({"nombre": "  Luis   Ángel ", "edad": "10"}) == {
        "nombre": "Luis Ángel", "edad": 10, "etapa": "escolar", "tono": "basico"}
    assert controlador.datos_personales({"nombre": "Rosa", "edad": "30"})["tono"] == "tecnico"


# ---------------------------------------------------------------- rama y recorridos
def test_escolar_recorre_la_rama_basica_corta(controlador):
    p = enviar(controlador, ESCOLAR)
    assert p.rama == "basico"
    assert p.respondidas == ("uso", "presupuesto", "carga", "portabilidad", "bateria",
                             "almacenamiento", "clases_virtuales", "so", "marcas_excluidas")
    # preguntas saltadas con su valor por defecto
    assert p.valor("prioridad") == "valor" and p.valor("nivel_tecnico") == 1
    assert p.valor("pantalla") == "indiferente"


def test_escolar_que_programa_sigue_en_rama_basica(controlador):
    assert enviar(controlador, ESCOLAR, uso="programacion").rama == "basico"


def test_ingeniero_de_sistemas_recorre_la_rama_tecnica(controlador):
    p = enviar(controlador, INGENIERO, so="WINDOWS")
    assert p.rama == "tecnico"
    assert {"virtualizacion", "desarrollo", "cpu_gama", "ram_min", "peso_max", "horas_bateria", "gpu",
            "ia_local", "calidad_pantalla", "clases_virtuales"} <= set(p.respondidas)
    assert not {"carga", "portabilidad", "bateria", "nivel_tecnico", "multitarea", "uso_compartido",
                "software_ingenieria", "edicion", "fluidez", "streaming"} & set(p.respondidas)
    assert p.valor("nivel_tecnico") == 2


def test_respuestas_de_preguntas_inactivas_se_ignoran(controlador, formulario):
    # uso=estudios: "juegos" no se muestra; aunque llegue juegos=2, vale 0
    p = controlador.validar(formulario(juegos=2, ram_min=32))
    assert p.valor("juegos") == 0 and p.valor("ram_min") == 8


# ---------------------------------------------------------------- poda
@pytest.mark.parametrize("cambio, campo", [
    ({"presupuesto": 5}, "presupuesto"),       # escolar: sin montos altos
    ({"presupuesto": 6}, "presupuesto"),
    ({"uso": "ingenieria"}, "uso"),            # escolar: sin ingeniería
    ({"so": "LINUX"}, "so"),                   # principiante: sin Linux
])
def test_poda_en_rama_escolar(controlador, cambio, campo):
    with pytest.raises(ErrorValidacion) as error:
        enviar(controlador, ESCOLAR, **cambio)
    assert error.value.errores[campo] == "Esa opción no aplica según tus respuestas anteriores"


def test_gaming_no_ofrece_macos(controlador, formulario):
    with pytest.raises(ErrorValidacion) as error:
        controlador.validar(formulario(uso="gaming", juegos=2, so="MACOS"))
    assert "so" in error.value.errores


def test_macos_salta_la_pregunta_de_marcas(controlador):
    p = enviar(controlador, INGENIERO, so="MACOS", marcas_excluidas=["Apple"])
    assert "marcas_excluidas" not in p.respondidas
    assert p.marcas_excluidas == ()


def test_windows_quita_apple_de_las_marcas(controlador):
    with pytest.raises(ErrorValidacion) as error:
        enviar(controlador, INGENIERO, so="WINDOWS", marcas_excluidas=["Apple"])
    assert "marcas_excluidas" in error.value.errores


def test_linux_con_una_sola_marca_salta_la_pregunta(catalogo):
    from recomendador.controller import RecomendadorController
    from recomendador.data import CatalogoEnMemoria, HistorialEnMemoria, PreguntasCSV
    solo_lenovo_linux = CatalogoEnMemoria([l for l in catalogo if l.so != "LINUX" or l.marca == "Lenovo"])
    ctrl = RecomendadorController(solo_lenovo_linux, HistorialEnMemoria(), PreguntasCSV())
    p = enviar(ctrl, INGENIERO, so="LINUX")
    assert "marcas_excluidas" not in p.respondidas


def test_linux_con_varias_marcas_pregunta_cual_evitar(controlador):
    p = enviar(controlador, INGENIERO, so="LINUX", marcas_excluidas=["MSI"])
    assert "marcas_excluidas" in p.respondidas and p.marcas_excluidas == ("MSI",)


# ---------------------------------------------------------------- preguntas por perfil
@pytest.mark.parametrize("uso, pregunta, valor, exigencia", [
    ("gaming", "fluidez", "alto", ("gpu", "alta")),
    ("gaming", "streaming", "frecuente", ("cpu", "alta")),
    ("diseno", "edicion", "video_4k", ("ram", "alta")),
    ("ingenieria", "software_ingenieria", "cad_3d", ("cpu", "alta")),
])
def test_preguntas_por_uso_agregan_requisitos(controlador, formulario, uso, pregunta, valor, exigencia):
    extra = {"juegos": 2, "so": "WINDOWS"} if uso == "gaming" else {}
    r = controlador.procesar(formulario(edad=30, uso=uso, presupuesto=5, **extra, **{pregunta: valor}))
    assert exigencia in {(a, n) for a, n, _ in r.inferencia.requisitos}


def test_preguntas_de_otro_uso_quedan_en_su_defecto(controlador, formulario):
    p = controlador.validar(formulario(uso="estudios", fluidez="alto", edicion="video_4k"))
    assert p.valor("fluidez") == "estandar" and p.valor("edicion") == "fotos"


def test_presupuesto_bajo_poda_fluidez_competitiva(controlador, formulario):
    with pytest.raises(ErrorValidacion) as error:
        controlador.validar(formulario(uso="gaming", juegos=1, presupuesto=1, so="WINDOWS", fluidez="alto"))
    assert "fluidez" in error.value.errores


def test_ligera_y_con_mucha_bateria_poda_la_gpu_potente(controlador):
    with pytest.raises(ErrorValidacion) as error:
        enviar(controlador, INGENIERO, so="WINDOWS", peso_max="ligera", horas_bateria="larga", gpu="potente")
    assert "gpu" in error.value.errores
    assert enviar(controlador, INGENIERO, so="WINDOWS", peso_max="ligera", horas_bateria="larga",
                  gpu="dedicada").valor("gpu") == "dedicada"


# ---------------------------------------------------------------- alertas y mapa de marcas
def test_alerta_de_viabilidad(controlador, formulario):
    _, alertas = controlador._resolver(formulario(uso="gaming", juegos=2, presupuesto=1, so="WINDOWS"))
    assert any("presupuesto" in a for a in alertas)


def test_alerta_jornada_vs_potencia(controlador):
    datos = {k: str(v) for k, v in {**INGENIERO, "so": "WINDOWS", "peso_max": "ligera",
                                    "horas_bateria": "larga"}.items()}
    _, alertas = controlador._resolver(datos)
    assert any("ultrabooks" in a for a in alertas)


def test_mapa_de_marcas_por_so(controlador):
    mapa = controlador.mapa_marcas()
    assert mapa["MACOS|2"] == ("Apple",)
    assert mapa["LINUX|3"] == ("Lenovo", "MSI")
    assert "Apple" not in mapa["WINDOWS|1"]
