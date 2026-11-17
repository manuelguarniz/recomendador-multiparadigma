"""
PARADIGMA LÓGICO — base de conocimiento estática (hechos).

En programación lógica el conocimiento se expresa como HECHOS (relaciones que
son verdaderas) y REGLAS (relaciones que se deducen de otras). Aquí están los
hechos fijos del dominio; las reglas están en `reglas.py`.

Se usa kanren (miniKanren para Python): `Relation` define una relación y
`facts` agrega tuplas que la hacen verdadera, igual que los hechos de Prolog:

    uso_define_perfil(gaming, GAMER).
"""
from kanren import Relation, facts

NIVELES = ("baja", "media", "alta")

# cumple(NivelLaptop, NivelRequerido): un nivel satisface a otro igual o menor.
cumple = Relation("cumple")
facts(cumple,
      ("alta", "alta"), ("alta", "media"), ("alta", "baja"),
      ("media", "media"), ("media", "baja"),
      ("baja", "baja"))

# no_cumple(NivelLaptop, NivelRequerido): el complemento explícito de `cumple`.
no_cumple = Relation("no_cumple")
facts(no_cumple, ("media", "alta"), ("baja", "alta"), ("baja", "media"))

# uso_define_perfil(Uso, Perfil): el uso declarado define el perfil principal.
uso_define_perfil = Relation("uso_define_perfil")
facts(uso_define_perfil,
      ("estudios", "ESTUDIANTE"),
      ("programacion", "PROGRAMADOR"),
      ("diseno", "CREATIVO"),
      ("gaming", "GAMER"),
      ("ingenieria", "INGENIERIA"),
      ("multimedia", "HOGAR"))

# respuesta_sugiere_perfil(Pregunta, Valor, Perfil): perfiles secundarios.
respuesta_sugiere_perfil = Relation("respuesta_sugiere_perfil")
facts(respuesta_sugiere_perfil,
      ("juegos", 2, "GAMER"),
      ("etapa", "escolar", "ESTUDIANTE"),
      ("etapa", "universitario", "ESTUDIANTE"),
      ("etapa", "adulto_mayor", "HOGAR"),
      ("nivel_tecnico", 3, "PROGRAMADOR"))

# requiere(Perfil, Atributo, NivelMinimo): lo mínimo que necesita cada perfil.
requiere = Relation("requiere")
facts(requiere,
      ("ESTUDIANTE", "bateria", "media"),
      ("PROGRAMADOR", "ram", "media"),
      ("PROGRAMADOR", "cpu", "media"),
      ("CREATIVO", "pantalla", "alta"),
      ("CREATIVO", "ram", "media"),
      ("CREATIVO", "cpu", "media"),
      ("GAMER", "gpu", "alta"),
      ("GAMER", "cpu", "media"),
      ("INGENIERIA", "cpu", "alta"),
      ("INGENIERIA", "ram", "media"),
      ("INGENIERIA", "gpu", "media"))

# preferencia_exige(Pregunta, Valor, Atributo, NivelMinimo): requisitos que
# nacen de respuestas individuales, sin importar el perfil.
preferencia_exige = Relation("preferencia_exige")
facts(preferencia_exige,
      ("portabilidad", 3, "portabilidad", "alta"),
      ("portabilidad", 3, "bateria", "media"),
      ("portabilidad", 2, "portabilidad", "media"),
      ("bateria", 4, "bateria", "media"),
      ("bateria", 5, "bateria", "alta"),
      ("almacenamiento", 2, "almacenamiento", "media"),
      ("almacenamiento", 3, "almacenamiento", "alta"),
      ("anios_uso", 3, "ram", "media"),
      ("juegos", 2, "gpu", "alta"),
      ("etapa", "adulto_mayor", "pantalla", "media"))

# so_elegido(Preferencia, SO): qué sistemas acepta cada preferencia explícita.
so_elegido = Relation("so_elegido")
facts(so_elegido, ("WINDOWS", "WINDOWS"), ("MACOS", "MACOS"), ("LINUX", "LINUX"))

# so_sugerido(NivelTecnico, SO): si el SO es "indiferente", se infiere según la
# experiencia del usuario (a un principiante no se le sugiere Linux).
so_sugerido = Relation("so_sugerido")
facts(so_sugerido,
      (1, "WINDOWS"), (1, "MACOS"),
      (2, "WINDOWS"), (2, "MACOS"), (2, "LINUX"),
      (3, "WINDOWS"), (3, "MACOS"), (3, "LINUX"))

# regla_categoria(Categoria, Atributo1, Nivel1, Atributo2, Nivel2):
# una laptop pertenece a la categoría si tiene ambos atributos en ese nivel.
regla_categoria = Relation("regla_categoria")
facts(regla_categoria,
      ("Gaming", "gpu", "alta", "cpu", "alta"),
      ("Ultraportátil", "portabilidad", "alta", "bateria", "alta"),
      ("Estación de trabajo", "cpu", "alta", "ram", "alta"),
      ("Pantalla premium", "pantalla", "alta", "pantalla", "alta"),
      ("Gran almacenamiento", "almacenamiento", "alta", "almacenamiento", "alta"),
      ("Básica", "cpu", "baja", "gpu", "baja"))
