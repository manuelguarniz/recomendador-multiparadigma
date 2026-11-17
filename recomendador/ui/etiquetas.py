"""Textos de la interfaz: preguntas, opciones y nombres legibles."""

PASOS = (
    {
        "titulo": "Presupuesto y uso",
        "preguntas": (
            {"campo": "presupuesto", "texto": "¿Cuánto quieres gastar?", "tipo": "teclas", "opciones": (
                (1, "Menos de S/2000"), (2, "S/2000 – 3500"), (3, "S/3500 – 5000"),
                (4, "S/5000 – 7000"), (5, "Más de S/7000"))},
            {"campo": "uso", "texto": "¿Para qué la usarás principalmente?", "tipo": "teclas", "opciones": (
                ("estudios", "Estudios y ofimática"), ("programacion", "Programación"),
                ("diseno", "Diseño o edición de video"), ("gaming", "Videojuegos"),
                ("ingenieria", "Ingeniería, CAD o datos"), ("multimedia", "Navegar y ver series"))},
            {"campo": "prioridad", "texto": "¿Qué pesa más para ti?", "tipo": "teclas", "opciones": (
                ("rendimiento", "Máximo rendimiento"), ("valor", "Mejor precio por lo que ofrece"),
                ("equilibrio", "Un equilibrio"))},
        ),
    },
    {
        "titulo": "Quién la usará",
        "preguntas": (
            {"campo": "etapa", "texto": "¿En qué etapa estás?", "tipo": "teclas", "opciones": (
                ("escolar", "Escolar"), ("universitario", "Universitario"),
                ("profesional", "Profesional"), ("adulto_mayor", "Adulto mayor"))},
            {"campo": "nivel_tecnico", "texto": "¿Cuánto sabes de computadoras?", "tipo": "teclas", "opciones": (
                (1, "Lo básico"), (2, "Me defiendo"), (3, "Bastante"))},
            {"campo": "juegos", "texto": "¿Juegas en la computadora?", "tipo": "teclas", "opciones": (
                (0, "No"), (1, "Juegos ligeros"), (2, "Juegos exigentes"))},
            {"campo": "anios_uso", "texto": "¿Cuántos años quieres que te dure?", "tipo": "teclas", "opciones": (
                (1, "2 a 3 años"), (2, "4 a 5 años"), (3, "Más de 5 años"))},
        ),
    },
    {
        "titulo": "Lo que necesitas",
        "preguntas": (
            {"campo": "portabilidad", "texto": "¿La llevarás contigo?", "tipo": "teclas", "opciones": (
                (3, "Todos los días"), (2, "A veces"), (1, "Casi nunca sale de casa"))},
            {"campo": "bateria", "texto": "¿Qué tan importante es la batería?", "tipo": "escala",
             "extremos": ("Me da igual", "Imprescindible"), "opciones": (
                (1, "1"), (2, "2"), (3, "3"), (4, "4"), (5, "5"))},
            {"campo": "almacenamiento", "texto": "¿Cuánto vas a guardar?", "tipo": "teclas", "opciones": (
                (1, "Poco, uso la nube"), (2, "Lo normal"), (3, "Mucho: fotos, videos, juegos"))},
        ),
    },
    {
        "titulo": "Filtros",
        "preguntas": (
            {"campo": "pantalla", "texto": "Tamaño de pantalla", "tipo": "teclas", "opciones": (
                ("indiferente", "Cualquiera"), ("13-14", "13 a 14 pulgadas"),
                ("15-16", "15 a 16 pulgadas"), ("17+", "17 o más"))},
            {"campo": "so", "texto": "Sistema operativo", "tipo": "teclas", "opciones": (
                ("indiferente", "Cualquiera"), ("WINDOWS", "Windows"),
                ("MACOS", "macOS"), ("LINUX", "Linux"))},
        ),
    },
)

VALORES_INICIALES = {
    "presupuesto": 2, "uso": "estudios", "prioridad": "equilibrio", "etapa": "universitario",
    "nivel_tecnico": 2, "juegos": 0, "anios_uso": 2, "portabilidad": 2, "bateria": 3,
    "almacenamiento": 2, "pantalla": "indiferente", "so": "indiferente",
}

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
}

SISTEMAS = {"WINDOWS": "Windows", "MACOS": "macOS", "LINUX": "Linux"}

MODOS = {
    "estricto": "Cumple todo lo que necesitas",
    "flexible": "Ninguna laptop cumplía todo; estas son las más cercanas",
    "sin_resultados": "Sin resultados",
}


def motivo_legible(motivo: str) -> str:
    """El motivo puede ser una pregunta ('juegos') o un perfil ('GAMER')."""
    if motivo in PERFILES:
        return f"porque tu perfil es {PERFILES[motivo][0].lower()}"
    return MOTIVOS.get(motivo, motivo)
