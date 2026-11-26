"""Textos de la interfaz: nombres legibles de perfiles, atributos, motivos, modos y roles.
Las preguntas y sus opciones viven en la capa de datos (`data/preguntas/*.csv`)."""

PERFILES = {
    "ESTUDIANTE": ("Estudiante", "Batería, ligereza y buen precio pesan más que la potencia."),
    "PROGRAMADOR": ("Programador", "Procesador y memoria RAM para compilar y tener muchas ventanas abiertas."),
    "CREATIVO": ("Creativo", "Pantalla fiel y potencia para editar fotos y video."),
    "GAMER": ("Gamer", "La tarjeta gráfica manda; la batería casi no importa."),
    "INGENIERIA": ("Ingeniería y datos", "Procesador fuerte, RAM y una gráfica capaz para CAD o modelos."),
    "HOGAR": ("Hogar", "Lo esencial bien resuelto, al menor precio posible."),
}

ATRIBUTOS = {
    "cpu": "Procesador", "gpu": "Tarjeta gráfica", "ram": "Memoria RAM",
    "almacenamiento": "Almacenamiento", "bateria": "Batería", "portabilidad": "Portabilidad",
    "pantalla": "Pantalla", "precio": "Precio",
}

NIVELES = {"baja": "básica", "media": "media", "alta": "alta"}

MOTIVOS = {
    "uso": "por el uso que declaraste", "juegos": "porque juegas títulos exigentes",
    "etapa": "por tu etapa", "nivel_tecnico": "por tu nivel técnico",
    "portabilidad": "porque la llevarás contigo", "bateria": "por la importancia que das a la batería",
    "almacenamiento": "por lo que vas a guardar", "anios_uso": "para que te dure más años",
    "carga": "por los programas que usarás", "virtualizacion": "porque usarás VMs o contenedores",
    "cpu_gama": "por la gama de procesador que pediste", "ram_min": "por la RAM mínima que pediste",
    "peso_max": "por el peso máximo que toleras", "horas_bateria": "por las horas que la usarás sin enchufe",
    "gpu": "por la tarjeta gráfica que necesitas",
    "fluidez": "por la fluidez que buscas en los juegos", "streaming": "porque transmitirás o grabarás partidas",
    "multitarea": "por la cantidad de cosas que abres a la vez", "desarrollo": "por el tipo de desarrollo que harás",
    "software_ingenieria": "por el software de ingeniería que usarás", "edicion": "por el contenido que editarás",
    "ia_local": "porque ejecutarás modelos de IA en la laptop",
    "calidad_pantalla": "por la calidad de imagen que pediste",
    "clases_virtuales": "por tus clases o reuniones virtuales", "uso_compartido": "porque la compartirán varias personas",
}

SISTEMAS = {"WINDOWS": "Windows", "MACOS": "macOS", "LINUX": "Linux"}

MODOS = {
    "estricto": "Cumple todo lo que necesitas",
    "flexible": "Ninguna laptop cumplía todo; estas son las más cercanas",
    "alternativas": "Ampliamos presupuesto y pantalla, respetando tu sistema y marcas",
    "sin_resultados": "Sin coincidencias exactas",
}

ROLES = {
    "global": ("Mejor match global", "El mayor puntaje combinado según tus intereses."),
    "costo": ("Opción económica", "La más barata entre las que mejor encajan contigo."),
    "jornada": ("Para tu jornada", "La mejor combinación de batería y poco peso."),
    "especificaciones": ("Más potente", "La mayor potencia de procesador, gráfica y memoria."),
}

GRUPOS_PESO = {"costo": "Costo", "jornada": "Jornada (batería y peso)", "especificaciones": "Especificaciones"}

ETAPAS = {"escolar": "escolar", "universitario": "universitaria", "profesional": "profesional",
          "adulto_mayor": "adulta mayor"}

RAMAS = {"basico": "lenguaje sencillo", "tecnico": "lenguaje técnico"}


def motivo_legible(motivo: str) -> str:
    """El motivo puede ser una pregunta ('juegos') o un perfil ('GAMER')."""
    if motivo in PERFILES:
        return f"porque tu perfil es {PERFILES[motivo][0].lower()}"
    return MOTIVOS.get(motivo, motivo)


# ---------------------------------------------------------------------------
# Reacción animada del resultado (GIF de Tenor, enlazados desde su CDN)
# ---------------------------------------------------------------------------
# emoción -> (url del GIF, texto alternativo, frase, página en Tenor)
EMOCIONES = {
    "celebracion": ("https://media1.tenor.com/m/cbvieHoVQYoAAAAC/cat-kedi.gif",
                    "Gato bailando de felicidad", "¡Encontramos tu laptop ideal!",
                    "https://tenor.com/view/cat-kedi-cat-dance-kedi-dans-dans-eden-kedi-gif-8195392954002915722"),
    "contento": ("https://media1.tenor.com/m/WsWej1C3ePYAAAAC/yippee-cat-kitty.gif",
                 "Gato saltando de alegría", "¡Hay laptops que cumplen todo lo que pediste!",
                 "https://tenor.com/view/yippee-cat-kitty-gif-6540808372197226742"),
    "pensativo": ("https://media1.tenor.com/m/sF-65FzDeFIAAAAC/cat-pondering-cat.gif",
                  "Gato pensativo con la pata en la barbilla", "Casi… estas son las que más se acercan.",
                  "https://tenor.com/view/cat-pondering-cat-thinking-cat-kitten-thinking-gif-12709082163434453074"),
    "triste": ("https://media1.tenor.com/m/tuzl1hVGlIQAAAAC/sad-cat-sad-cat-meme.gif",
               "Gato triste mirando hacia arriba", "Nada entró en tu presupuesto o tamaño de pantalla.",
               "https://tenor.com/view/sad-cat-sad-cat-meme-cute-sad-cat-cry-cat-cat-cry-gif-13181162917049308292"),
    "llorando": ("https://media1.tenor.com/m/14b3oQe1uw0AAAAC/cat-crying-cat.gif",
                 "Gato llorando", "No encontramos ninguna laptop con esos filtros.",
                 "https://tenor.com/view/cat-crying-cat-cat-meme-cat-crying-meme-crying-cat-meme-gif-15530372636024879885"),
}

PUNTAJE_CELEBRACION = 0.8   # mejor match con 80/100 o más en modo estricto


def emocion(modo: str, puntaje: float | None) -> str:
    """Elige la reacción según qué tan bien salió la búsqueda."""
    if modo == "sin_resultados" or puntaje is None:
        return "llorando"
    if modo == "alternativas":
        return "triste"
    if modo == "flexible":
        return "pensativo"
    return "celebracion" if puntaje >= PUNTAJE_CELEBRACION else "contento"
