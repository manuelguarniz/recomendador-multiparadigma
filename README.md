# JM Laptops: recomendador multiparadigma de laptops

Aplicación web en Python que recomienda qué laptop comprar. Primero pide el nombre y la edad. Después hace entre 7 y 14 preguntas, **una por pantalla**, que se adaptan a la persona: un escolar recibe preguntas sin jerga y un ingeniero, preguntas técnicas, y se saltan las que no aplican. Al final muestra **4 recomendaciones**: la mejor en general, la más económica, la mejor para la jornada y la más potente.

Combina tres paradigmas de programación, cada uno en un módulo separado, y una capa de datos intercambiable:

| Paradigma / capa | Módulo                                                   | Qué hace                                                                                                                                                                                                         |
| ---------------- | --------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Imperativo / OO  | [`recomendador/controller/`](recomendador/controller/)   | Recorre el árbol de preguntas en orden y valida cada respuesta, coordina el flujo, decide el modo de recomendación, registra el historial y mide los tiempos                                                    |
| Funcional        | [`recomendador/processor/`](recomendador/processor/)     | Filtra por presupuesto y pantalla, convierte especificaciones y respuestas en hechos, calcula los pesos y elige las 4 recomendaciones con funciones puras (`map`, `filter`, `reduce`, `lambda`, closures) |
| Lógico          | [`recomendador/logic_rules/`](recomendador/logic_rules/) | Con **kanren** deduce la rama del cuestionario, qué preguntas y opciones aplican, el perfil, los requisitos mínimos, qué laptops son aptas, qué les falta y su categoría                               |
| Datos            | [`recomendador/data/`](recomendador/data/)               | Repositorios detrás de interfaces (`Protocol`): catálogo, árbol de preguntas e historial. Integrar una base de datos solo cambia este paquete                                                                |
| Interfaz         | [`recomendador/ui/`](recomendador/ui/)                   | Flask + Jinja2: portada, datos personales, wizard con timeline, resultado explicado, catálogo, ficha e historial                                                                                                 |

> Proyecto académico del curso *Lenguajes de Programación 2026-1*. Los precios y puntajes de rendimiento del catálogo son referenciales.
>
> El diseño detallado del wizard (esquema del árbol, reglas de poda, payload y recorridos comparados) está en [docs/wizard-adaptativo.md](docs/wizard-adaptativo.md).

## Índice

1. [Inicio rápido](#1-inicio-rápido)
2. [Stack técnico](#2-stack-técnico)
3. [Arquitectura](#3-arquitectura)
4. [Diagramas de secuencia y de estados](#4-diagramas-de-secuencia-y-de-estados)
5. [Motor de recomendación](#5-motor-de-recomendación)
6. [Requisitos](#6-requisitos)
7. [Pruebas y evaluación](#7-pruebas-y-evaluación)
8. [Estructura del proyecto](#8-estructura-del-proyecto)
9. [Decisiones, mejoras y pendientes](#9-decisiones-mejoras-y-pendientes)
10. [Equipo](#10-equipo)

---

## 1. Inicio rápido

### Requisitos previos

- Python 3.11 o superior
- Conexión a internet en el navegador para la fuente Manrope y el modelo 3D (Three.js). Sin conexión la aplicación funciona igual: usa una fuente del sistema y una ilustración en CSS.

### Instalación

```bash
python -m venv .venv
# Windows:      .venv\Scripts\activate
# Linux/macOS:  source .venv/bin/activate
pip install -r requirements.txt
```

### Ejecución

```bash
python app.py
```

Abrir http://127.0.0.1:5000

| Ruta                            | Método | Página                                                                                 |
| ------------------------------- | ------- | --------------------------------------------------------------------------------------- |
| `/` o `/inicio`             | GET     | Portada con accesos al cuestionario y al catálogo                                      |
| `/cuestionario`               | GET     | Pantalla inicial: nombre y edad                                                         |
| `/cuestionario`               | POST    | Valida nombre y edad y abre el wizard (400 si no son válidos)                          |
| `/recomendar`                 | POST    | 4 recomendaciones y panel «Cómo se decidió» (400 si alguna respuesta no es válida) |
| `/catalogo?marca=&so=&orden=` | GET     | Catálogo filtrable y ordenable                                                         |
| `/laptop/<id>`                | GET     | Ficha de una laptop (404 si no existe)                                                  |
| `/historial`                  | GET     | Consultas registradas y estadísticas                                                   |

### Pruebas y evaluación

```bash
pytest -v                       # 154 pruebas: datos, funcional, lógico, wizard, controlador, web y escenarios
python evaluacion.py            # tabla de escenarios: rama, n.º de preguntas, perfil, modo, recomendación y tiempos
python evaluacion.py --rep 100  # más repeticiones por escenario
```

---

## 2. Stack técnico

| Capa      | Tecnología                             | Uso                                                                                                                                                                                                                 |
| --------- | --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Lenguaje  | Python ≥ 3.11                          | `dataclasses(frozen, slots)`, `typing.Protocol`, anotaciones de tipos                                                                                                                                           |
| Web       | Flask ≥ 3.0 (Werkzeug, Jinja2)         | *Application factory* `create_app()` y un *blueprint* `ui` con plantillas y estáticos                                                                                                                      |
| Lógica   | miniKanren ≥ 1.0.3 (`import kanren`) | `Relation`, `facts`, `run`, `conde`, `lall`, `membero`, `eq`, `neq`                                                                                                                                 |
| Funcional | Biblioteca estándar                    | `functools.reduce`, `map`, `filter`, `lambda`, `dataclasses.replace`, `types.MappingProxyType`                                                                                                          |
| Datos     | CSV + memoria, detrás de `Protocol`  | [`laptops.csv`](recomendador/data/laptops.csv) (194 laptops de 5 tiendas), banco de preguntas en [`data/preguntas/`](recomendador/data/preguntas/) (29 preguntas, 95 respuestas, 6 alertas), historial en memoria |
| Frontend  | HTML + CSS + JS sin frameworks          | Wizard adaptativo ([`wizard.js`](recomendador/ui/static/js/wizard.js)), `<progress>` nativo y laptop 3D ([`laptop3d.js`](recomendador/ui/static/js/laptop3d.js), Three.js 0.180 desde CDN)                      |
| Pruebas   | pytest ≥ 8.0                           | Fixtures en [`conftest.py`](tests/conftest.py), pruebas parametrizadas, cliente de pruebas de Flask y catálogos en memoria                                                                                        |

**Catálogo actual:** 194 laptops de 11 marcas (Lenovo 55, ASUS 47, HP 33, Acer 16, MSI 13, Dell 13, Apple 12, Samsung 2, Chuwi 1, LG 1, Gigabyte 1). Por sistema operativo: Windows 173, macOS 12 y Linux 9 (los equipos vendidos con FreeDOS se clasifican como Linux). Los precios van de S/1399 a S/28 449. Las 22 laptops originales se conservan sin enlace; las 172 nuevas se consultaron el 24-11-2026 e incluyen `link_compra` (enlace a la ficha) y `tienda`: Falabella 86, Tiendamia 34, Plaza Vea 28, La Curacao 13 y Efe 11. El precio es el que muestra cada tienda en su web, sin descuentos con tarjeta; en Tiendamia es el precio del producto importado, **sin** envío ni impuestos de importación. CPU, GPU, RAM, almacenamiento y pantalla salen de la ficha o del título del producto; el peso y la batería salen de la ficha cuando la tienda los publica (Plaza Vea, La Curacao, Efe) y si no se estiman; `cpu_score`, `gpu_score` y `pantalla_score` son estimaciones en la misma escala que el catálogo original. Mercado Libre no se incluyó porque bloquea las consultas automáticas (pide iniciar sesión).

Cada laptop tiene estos campos: `id`, `marca`, `modelo`, `precio`, `cpu`, `cpu_score`, `gpu`, `gpu_score`, `ram_gb`, `almacenamiento_gb`, `pantalla_pulg`, `pantalla_score`, `peso_kg`, `bateria_horas` y `so`.

---

## 3. Arquitectura

### 3.1 Diagrama de componentes

```mermaid
flowchart LR
    U(["Usuario<br/>navegador"])

    subgraph UI["ui · Flask + Jinja2"]
        R["routes.py<br/>Blueprint 'ui'"]
        T["templates/*.html"]
        E["etiquetas.py<br/>perfiles, roles, modos"]
        S["static/<br/>wizard.js · estilos.css · laptop3d.js"]
    end

    subgraph CTRL["controller · imperativo / OO"]
        C["RecomendadorController<br/>datos_personales · validar<br/>procesar · historial"]
    end

    subgraph PROC["processor · funcional"]
        TR["transformaciones.py<br/>prefiltrar · hechos · etapa_por_edad<br/>hechos_exigencias · impactos_en_pesos"]
        RK["ranking.py<br/>pesos · SAW · recomendar_por_rol"]
    end

    subgraph LOG["logic_rules · lógico (kanren)"]
        WZ["wizard.py<br/>rama · activa · podadas<br/>defecto · marcas_compatibles"]
        RG["reglas.py<br/>perfil · requisito · permitida<br/>apta · categoria"]
        BC["base_conocimiento.py<br/>hechos estáticos"]
    end

    subgraph DATA["data · repositorios"]
        I{{"interfaces.py<br/>Protocol"}}
        CJ["CatalogoCSV"]
        PJ["PreguntasCSV"]
        HM["HistorialEnMemoria"]
    end

    M["modelos.py<br/>dataclasses inmutables"]
    JL[("laptops.csv")]
    JP[("preguntas/*.csv")]
    CDN[["CDN<br/>Three.js · Google Fonts"]]

    U -- HTTP --> R
    R --> T --> E
    U -. carga .-> S
    S -. import .-> CDN
    R -- "árbol como JSON" --> S
    R --> C
    C -- "0. recorrer árbol" --> WZ
    C -- "1. prefiltrar + hechos" --> TR
    C -- "2. inferir" --> RG
    C -- "4. pesos + 4 roles" --> RK
    WZ --> RG --> BC
    C -- "solo vía Protocol" --> I
    I -.-> CJ & PJ & HM
    CJ --> JL
    PJ --> JP
    M -. usado por .- C & TR & RK & RG & WZ & I
```

**Reglas de dependencia.**

- `ui` solo conoce a `controller` y la función `razones()` de `processor`.
- `controller` es el único módulo que llama a `processor`, a `logic_rules` y a los repositorios. Los repositorios los recibe por constructor y solo usa sus `Protocol`.
- `processor` y `logic_rules` no se conocen entre sí: se comunican a través de **hechos** que el controlador pasa de uno al otro, como `(id, atributo, nivel)` o `(pregunta, valor, atributo, nivel)`.
- Solo [`recomendador/data/__init__.py`](recomendador/data/__init__.py) (`repositorios_por_defecto()`) sabe qué implementaciones concretas se usan.

### 3.2 Responsabilidades por módulo

| Módulo     | Archivo                                                                                                                                                                               | Responsabilidad                                                                                                                                                                   | Efectos secundarios                   |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------- |
| Arranque    | [`app.py`](app.py), [`recomendador/__init__.py`](recomendador/__init__.py)                                                                                                          | `create_app()` pide los repositorios a la capa de datos, crea el controlador y registra el blueprint                                                                            | —                                    |
| Modelos     | [`modelos.py`](recomendador/modelos.py)                                                                                                                                              | `Laptop`, `ArbolPreguntas`/`Pregunta`/`Opcion`/`Clausula`, `Preferencias`, `Inferencia`, `Recomendacion`, `PerfilBusqueda`, `Resultado`, `RegistroConsulta` | Ninguno (inmutables)                  |
| Datos       | [`interfaces.py`](recomendador/data/interfaces.py)                                                                                                                                   | Contratos `RepositorioCatalogo`, `RepositorioPreguntas` y `RepositorioHistorial`, y sus errores                                                                             | —                                    |
| Datos       | [`catalogo_csv.py`](recomendador/data/catalogo_csv.py), [`preguntas_csv.py`](recomendador/data/preguntas_csv.py), [`historial_memoria.py`](recomendador/data/historial_memoria.py) | Implementaciones actuales; validan los datos al cargarlos                                                                                                                         | Lectura de disco, estado en memoria   |
| Controller  | [`recomendador_controller.py`](recomendador/controller/recomendador_controller.py)                                                                                                   | Datos personales, recorrido del árbol (bucle `for`), orquestación, decisión del modo, historial, estadísticas y tiempos                                                     | Escribe en el historial               |
| Processor   | [`transformaciones.py`](recomendador/processor/transformaciones.py)                                                                                                                  | Predicados, composición, discretización, edad → etapa, árbol → hechos `preferencia_exige`, respuestas → ajustes de pesos                                                  | Ninguno (funciones puras)             |
| Processor   | [`ranking.py`](recomendador/processor/ranking.py)                                                                                                                                    | Pesos por perfil, ajustes, normalización min-max, suma ponderada, pesos agregados, 4 roles y razones                                                                             | Ninguno (funciones puras)             |
| Logic rules | [`base_conocimiento.py`](recomendador/logic_rules/base_conocimiento.py)                                                                                                              | Hechos fijos del dominio (`requiere`, `cumple`, `uso_define_perfil`, `regla_categoria`…)                                                                                 | Ninguno                               |
| Logic rules | [`reglas.py`](recomendador/logic_rules/reglas.py)                                                                                                                                    | Reglas de recomendación y consultas                                                                                                                                              | Crea una base nueva por consulta      |
| Logic rules | [`wizard.py`](recomendador/logic_rules/wizard.py)                                                                                                                                    | Traduce las condiciones del árbol a metas kanren: rama, activación, poda, defectos, marcas compatibles y alertas                                                                | Crea un `EstadoWizard` por consulta |
| UI          | [`routes.py`](recomendador/ui/routes.py), [`etiquetas.py`](recomendador/ui/etiquetas.py)                                                                                            | Traduce HTTP ↔ controlador; envía el árbol al navegador como JSON                                                                                                              | —                                    |

### 3.3 Capa de datos: cómo integrar una base de datos

```mermaid
classDiagram
    direction LR
    class RepositorioCatalogo {
        <<Protocol>>
        +listar() tuple~Laptop~
        +buscar(id) Laptop
    }
    class RepositorioPreguntas {
        <<Protocol>>
        +arbol() ArbolPreguntas
    }
    class RepositorioHistorial {
        <<Protocol>>
        +agregar(registro) RegistroConsulta
        +listar() tuple~RegistroConsulta~
    }
    class CatalogoCSV
    class CatalogoEnMemoria
    class PreguntasCSV
    class HistorialEnMemoria
    class CatalogoSQL {
        <<futuro>>
    }
    class HistorialSQL {
        <<futuro>>
    }
    RepositorioCatalogo <|.. CatalogoCSV
    RepositorioCatalogo <|.. CatalogoEnMemoria
    RepositorioCatalogo <|.. CatalogoSQL
    RepositorioPreguntas <|.. PreguntasCSV
    RepositorioHistorial <|.. HistorialEnMemoria
    RepositorioHistorial <|.. HistorialSQL
    RecomendadorController --> RepositorioCatalogo
    RecomendadorController --> RepositorioPreguntas
    RecomendadorController --> RepositorioHistorial
```

Para pasar a una base de datos (por ejemplo, SQLite o PostgreSQL):

1. Crear en `recomendador/data/` clases que cumplan los `Protocol`, por ejemplo `CatalogoSQL.listar()`, que lea la tabla y la valide con `validar_catalogo(registros)`, y `HistorialSQL.agregar()`, que inserte el registro y devuelva el `numero` generado.
2. Devolverlas en `repositorios_por_defecto()`.

Nada fuera de `recomendador/data/` cambia. La prueba `test_el_controlador_funciona_con_otro_catalogo` lo demuestra con `CatalogoEnMemoria`.

### 3.4 Modelo de dominio

```mermaid
classDiagram
    direction LR
    class ArbolPreguntas {
        +tuple rangos_edad
        +tuple exige_por_etapa
        +tuple rama_tecnica_si
        +tuple preguntas
        +tuple alertas
    }
    class Pregunta {
        +str id
        +str etiqueta
        +str nivel_perfil
        +str tipo
        +Texto texto
        +tuple condicion_activacion
        +tuple reglas_poda
        +tuple valor_por_defecto
        +tuple opciones
        +condicion_completa() tuple
    }
    class Opcion {
        +valor
        +Texto texto
        +tuple exige
        +tuple impacto_en_pesos
    }
    class Clausula {
        +str campo
        +tuple en
        +tuple no_en
    }
    class Preferencias {
        +str nombre
        +int edad
        +tuple respuestas
        +tuple marcas_excluidas
        +tuple respondidas
        +valor(campo)
    }
    class Inferencia {
        +str perfil_principal
        +tuple perfiles
        +tuple requisitos
        +tuple aptas
        +tuple permitidas
        +tuple sistemas_validos
        +dict incumplimientos
        +dict categorias
    }
    class Recomendacion {
        +tuple roles
        +LaptopPuntuada item
    }
    class LaptopPuntuada {
        +Laptop laptop
        +float puntaje
        +tuple contribuciones
        +tuple incumplidos
        +tuple destacados
    }
    class PerfilBusqueda {
        +tuple sistemas_permitidos
        +tuple marcas_permitidas
        +float presupuesto_maximo
        +dict pesos
    }
    class Resultado {
        +dict pesos
        +str modo
        +dict tiempos_ms
        +tuple alertas
    }
    class Laptop
    class RegistroConsulta
    ArbolPreguntas *-- "1..*" Pregunta
    Pregunta *-- "0..*" Opcion
    Pregunta --> "0..*" Clausula
    Resultado *-- Preferencias
    Resultado *-- Inferencia
    Resultado *-- PerfilBusqueda
    Resultado *-- "0..4" Recomendacion
    Recomendacion --> LaptopPuntuada
    LaptopPuntuada --> Laptop
```

---

## 4. Diagramas de secuencia y de estados

### 4.1 Pantalla inicial y wizard

Cubre RF02, RF03, RF04, RF15 y RF16, y RN-19 a RN-24.

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuario
    participant R as routes.py
    participant C as RecomendadorController
    participant D as data (PreguntasCSV)
    participant L as logic_rules (kanren)
    participant JS as wizard.js

    U->>R: GET /cuestionario
    R-->>U: datos_personales.html (nombre, edad)
    U->>R: POST /cuestionario (nombre, edad)
    R->>C: datos_personales(form)
    alt nombre o edad inválidos
        C-->>R: ErrorValidacion
        R-->>U: 400 datos_personales.html con mensajes
    else válidos
        C->>D: arbol()
        C-->>R: {nombre, edad, etapa, tono}
        R->>C: mapa_marcas()
        C->>L: marcas compatibles por (SO, nivel técnico)
        R-->>U: cuestionario.html + árbol en JSON
        loop cada respuesta
            U->>JS: elige una opción
            JS->>JS: resolver(): rama, activas, podadas, defectos
            JS-->>U: siguiente pregunta, timeline, % y alertas
        end
    end
```

### 4.2 Obtener una recomendación (`POST /recomendar`)

Cubre RF05 a RF08, RF11 y RF16, RN-01 a RN-15 y RN-25 a RN-26, y RNF01 a RNF03 y RNF15.

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuario
    participant R as routes.py
    participant C as RecomendadorController
    participant D as data (repositorios)
    participant P as processor
    participant L as logic_rules (kanren)

    U->>R: POST /recomendar (nombre, edad, respuestas)
    R->>C: procesar(form)
    C->>C: datos_personales() → etapa
    loop cada pregunta del árbol, en orden
        C->>L: ¿rama? ¿activa? ¿opciones podadas?
        alt activa
            C->>C: leer y validar la respuesta
        else inactiva u omitida
            C->>L: valor por defecto
        end
        C->>L: agregar hecho responde(pregunta, valor)
    end
    alt alguna respuesta inválida o podada
        C-->>R: ErrorValidacion
        R-->>U: 400 cuestionario.html en la primera pregunta con error
    else válidas
        C->>D: catálogo.listar()
        C->>P: prefiltrar + extraer_hechos + hechos_exigencias(árbol)
        C->>L: inferir(prefs, candidatas, hechos, exigencias)
        L-->>C: perfiles, requisitos, aptas, permitidas, SO válidos
        C->>C: modo estricto / flexible / alternativas / sin_resultados
        C->>P: impactos_en_pesos + calcular_pesos
        C->>P: recomendar_por_rol(selección, pesos)
        P-->>C: ≤ 4 Recomendacion (global, costo, jornada, especificaciones)
        C->>D: historial.agregar(registro sin datos personales)
        C-->>R: Resultado + PerfilBusqueda + alertas + tiempos
        R-->>U: 200 resultado.html
    end
```

### 4.3 Consultar el catálogo y la ficha

Cubre RF09 y RF10.

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuario
    participant R as routes.py
    participant C as RecomendadorController
    participant P as processor
    participant L as logic_rules

    U->>R: GET /catalogo?marca=ASUS&so=WINDOWS&orden=peso
    R->>C: catalogo(marca, so, orden)
    C->>P: consultar_catalogo(...) filter + sorted
    R->>C: categorias()
    C->>L: construir_base + consultar_categorias
    R-->>U: catalogo.html
    U->>R: GET /laptop/13
    R->>C: detalle(13)
    alt existe
        R-->>U: 200 detalle.html con categorías inferidas
    else no existe
        R-->>U: 404 error.html
    end
```

### 4.4 Estados del wizard (una pregunta por pantalla)

```mermaid
stateDiagram-v2
    [*] --> DatosPersonales: GET /cuestionario
    DatosPersonales --> DatosPersonales: nombre o edad inválidos (400)
    DatosPersonales --> Pregunta: válidos → rama provisional por edad
    state Pregunta {
        [*] --> Mostrando
        Mostrando --> Respondida: elige opción (clic avanza solo)
        Respondida --> Recalculo: resolver()
        Recalculo --> Mostrando: Siguiente → próxima pregunta activa
        Mostrando --> Mostrando: Atrás / clic en el timeline
    }
    Pregunta --> Enviado: última pregunta activa → Ver mi recomendación
    Enviado --> Pregunta: 400 → se abre la primera pregunta con error
    Enviado --> Resultado: 200
    Resultado --> [*]
```

### 4.5 Decisión del modo de recomendación

```mermaid
flowchart TD
    A[Preferencias válidas] --> B["Candidatas = catálogo<br/>∩ presupuesto ∩ pantalla"]
    B --> C{"¿Hay aptas?<br/>SO + marca + todos los requisitos"}
    C -- sí --> E["<b>estricto</b><br/>4 roles entre las aptas"]
    C -- no --> D{"¿Hay permitidas?<br/>SO + marca"}
    D -- sí --> F["<b>flexible</b><br/>4 roles entre las permitidas,<br/>−15 % por requisito incumplido"]
    D -- no --> G{"¿Hay laptops con SO + marca<br/>en el catálogo completo?"}
    G -- sí --> H["<b>alternativas</b><br/>se relajan presupuesto y pantalla"]
    G -- no --> I["<b>sin_resultados</b><br/>0 recomendaciones + aviso"]
```

---

## 5. Motor de recomendación

### 5.1 Wizard adaptativo

El árbol de preguntas (CSV en [`data/preguntas/`](recomendador/data/preguntas/)) declara para cada pregunta su **rama** (`todos`, `basico` o `tecnico`), su **condición de activación**, sus **reglas de poda**, su **valor por defecto** y, para cada opción, lo que **exige** (requisito duro) y su **impacto en los pesos** (ajuste blando). El esquema completo, el árbol actual y la comparación de recorridos están en [docs/wizard-adaptativo.md](docs/wizard-adaptativo.md).

```prolog
% logic_rules/wizard.py — las condiciones del árbol se resuelven como metas kanren
satisface([]).
satisface([en(C, Vs)    | R]) :- responde(C, V), member(V, Vs), satisface(R).
satisface([no_en(C, Vs) | R]) :- responde(C, V), \+ member(V, Vs), satisface(R).
rama(tecnico)       :- rama_tecnica(Cond), satisface(Cond).
activa(P)           :- condicion(P, Cond), satisface(Cond).
podada(P, O)        :- regla_poda(P, Si, Quitar), satisface(Si), member(O, Quitar).
marca_compatible(M) :- laptop(_, M, S), so_valido(S).
```

| Recorrido                                                    | Rama     | Preguntas |
| ------------------------------------------------------------ | -------- | --------- |
| Escolar (6–14 años)                                        | básica  | 7–8      |
| Universitario o adulto con uso básico                       | básica  | 11–12    |
| Gaming / programación / diseño / ingeniería (≥ 15 años) | técnica | 12–14    |

### 5.2 Discretización (funcional → lógico)

[`transformaciones.py`](recomendador/processor/transformaciones.py) convierte cada laptop en 7 hechos `(id, atributo, nivel)`, con `nivel ∈ {baja, media, alta}`:

| Atributo       | Campo                 | baja  | media     | alta    |
| -------------- | --------------------- | ----- | --------- | ------- |
| cpu            | `cpu_score`         | < 50  | 50–89    | ≥ 90   |
| gpu            | `gpu_score`         | < 25  | 25–79    | ≥ 80   |
| ram            | `ram_gb`            | < 16  | 16–31    | ≥ 32   |
| almacenamiento | `almacenamiento_gb` | < 512 | 512–999  | ≥ 1000 |
| bateria        | `bateria_horas`     | < 7   | 7–10.9   | ≥ 11   |
| pantalla       | `pantalla_score`    | < 6   | 6–7      | ≥ 8    |
| portabilidad   | `peso_kg` (inverso) | > 2.0 | 1.51–2.0 | ≤ 1.5  |

La edad también se discretiza: 6–14 escolar, 15–24 universitario, 25–59 profesional y 60–100 adulto mayor.

### 5.3 Reglas de recomendación (kanren)

```prolog
perfil_principal(P)  :- responde(uso, U), uso_define_perfil(U, P).
requisito(A, N, M)   :- perfil_principal(P), requiere(P, A, N), M = P.
requisito(A, N, M)   :- responde(Q, V), preferencia_exige(Q, V, A, N), M = Q.   % hechos del árbol
so_valido(S)         :- responde(so, P), P \= indiferente, so_elegido(P, S).
so_valido(S)         :- responde(so, indiferente), responde(nivel_tecnico, T), so_sugerido(T, S).
permitida(L)         :- laptop(L, Marca, S), so_valido(S), \+ excluida(Marca).
cumple_todos(_, []).
cumple_todos(L, [(A,N)|R]) :- atributo(L, A, X), cumple(X, N), cumple_todos(L, R).
apta(L)              :- permitida(L), requisitos(Rs), cumple_todos(L, Rs).
categoria(L, C)      :- regla_categoria(C, A1, N1, A2, N2), atributo(L, A1, N1), atributo(L, A2, N2).
```

**Requisitos por perfil** (`requiere`, hechos fijos): ESTUDIANTE → batería media; PROGRAMADOR → RAM y CPU media; CREATIVO → pantalla alta, RAM y CPU media; GAMER → GPU alta, CPU media; INGENIERIA → CPU alta, RAM y GPU media; HOGAR → ninguno.

**Requisitos por respuesta** (`preferencia_exige`): ya no están fijos en el código. Salen del campo `exige` de cada opción del árbol, más «adulto mayor → pantalla media», y se cargan en cada consulta (tabla completa en [docs/wizard-adaptativo.md](docs/wizard-adaptativo.md#árbol-actual)).

**Categorías inferidas:** Gaming (GPU y CPU altas), Ultraportátil (portabilidad y batería altas), Estación de trabajo (CPU y RAM altas), Pantalla premium, Gran almacenamiento y Básica (CPU y GPU bajas).

### 5.4 Ranking (SAW) y las 4 recomendaciones

```text
puntaje(l) = (Σ_c peso_c × norm_c(l)) × max(0, 1 − 0.15 × incumplimientos(l))
norm_c(l)  = (x − min) / (max − min) sobre las laptops seleccionadas   (1 − … si es criterio de costo)
```

**Pesos base por perfil** (cada fila suma 1):

| Perfil      | cpu | gpu | ram | alm. | batería | portab. | pantalla | precio |
| ----------- | --- | --- | --- | ---- | -------- | ------- | -------- | ------ |
| ESTUDIANTE  | .15 | .05 | .10 | .05  | .20      | .15     | .05      | .25    |
| PROGRAMADOR | .25 | .05 | .25 | .05  | .10      | .10     | .10      | .10    |
| CREATIVO    | .20 | .20 | .15 | .10  | .05      | .05     | .20      | .05    |
| GAMER       | .20 | .40 | .10 | .05  | .00      | .00     | .10      | .15    |
| INGENIERIA  | .25 | .20 | .20 | .05  | .05      | .05     | .05      | .15    |
| HOGAR       | .05 | .05 | .10 | .10  | .10      | .05     | .15      | .40    |

1. Si se infieren varios perfiles, el principal cuenta doble y los secundarios una vez.
2. Se suman los `impacto_en_pesos` de las opciones elegidas, incluidas las que se asignaron por defecto, y se vuelve a normalizar.
3. Los 8 pesos se resumen en el **payload** como 3 pesos blandos: `costo` (precio), `jornada` (batería + portabilidad) y `especificaciones` (el resto).

**Roles.** Se eligen en orden y sin repetir laptop:

| Rol                | Criterio (desempate: puntaje global)                |
| ------------------ | --------------------------------------------------- |
| Mejor match global | Mayor puntaje; si hay empate, la más barata        |
| Opción económica | Menor precio                                        |
| Para tu jornada    | Mayor batería + portabilidad normalizadas          |
| Más potente       | Mayor CPU + GPU + RAM + almacenamiento normalizados |

Si no quedan laptops distintas, el rol se suma a la que ya lo gana.

---

## 6. Requisitos

> Requisitos deducidos del código, del enunciado del curso, de las pruebas y de la propuesta de wizard adaptativo del equipo (noviembre de 2026). Se conservan los IDs anteriores; los requisitos que cambiaron dicen *(actualizado)* y los nuevos siguen la numeración.

### 6.1 Contexto y objetivos

**Problema.** A una persona sin conocimientos técnicos le cuesta traducir lo que necesita («estudio y la llevo a diario», «juego títulos exigentes») a especificaciones de hardware. A una persona técnica, en cambio, un cuestionario sin jerga no le deja expresar lo que necesita (RAM mínima, virtualización, autonomía).

**Objetivo.** Hacer a cada persona solo las preguntas que le corresponden, en su lenguaje, y recomendarle 4 laptops del catálogo según distintos criterios (equilibrio, costo, jornada y potencia), explicando por qué. Todo integrando de forma explícita los paradigmas imperativo, funcional y lógico.

**Indicadores de éxito.**

- Los 7 escenarios de referencia obtienen el perfil y el modo esperados ([`test_escenarios.py`](tests/test_escenarios.py)).
- Un escolar responde como máximo 9 preguntas; un perfil técnico, como máximo 18.
- Tiempo del motor < 200 ms por consulta (hoy, con 194 laptops: unos 105 ms en promedio; el escenario más pesado, con 85 laptops aptas, ronda los 285 ms, y la primera consulta tarda más porque deduce las categorías del catálogo, que luego se reutilizan).
- Toda recomendación muestra el perfil, los requisitos, los filtros duros y los pesos que la produjeron.

### 6.2 Actores

| Actor                            | Descripción                                                                            | Cómo accede                                                         |
| -------------------------------- | --------------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| Visitante                        | Persona que busca una laptop. No se registra; da su nombre y edad solo para la consulta | Navegador → interfaz web                                            |
| Equipo de desarrollo / evaluador | Mide el desempeño, valida el sistema y mantiene el árbol de preguntas                 | CLI (`pytest`, `evaluacion.py`) y los CSV de `data/preguntas/` |
| Sistema                          | Carga los datos, recorre el árbol, infiere y registra                                  | Interno                                                              |

### 6.3 Alcance

**Incluye:** pantalla de nombre y edad, wizard adaptativo (una pregunta por pantalla, ramas, poda, timeline, progreso dinámico y alertas), 4 recomendaciones por rol con explicación y perfil de búsqueda, catálogo con filtros y orden, ficha con categorías inferidas, historial con estadísticas, capa de datos intercambiable y script de evaluación.

**Fuera del alcance:**

- **Cuentas de usuario:** no hay registro, inicio de sesión ni roles.
- **Financiamiento, cuotas, equipos reacondicionados y año de fabricación:** el catálogo no tiene esos datos.
- **Marcas preferidas:** solo se pueden excluir marcas (ver la sección 9.1).
- **Administración del catálogo y del árbol:** no hay pantallas; se editan los archivos CSV.
- **Persistencia en base de datos:** la capa de datos está lista para integrarla, pero hoy el historial vive en memoria (RN-17).
- **Compra:** no hay carrito, pagos, enlaces a tiendas ni precios en tiempo real.
- **Despliegue en producción:** se ejecuta con el servidor de desarrollo de Flask en localhost.

**Supuestos y restricciones** (del enunciado del curso): Python ≥ 3.11; interfaz web con Flask o Django; módulos `controller`, `logic_rules`, `processor` y `ui`; una librería lógica (pyDatalog o kanren); al menos 10 ítems en la base de conocimiento.

### 6.4 Requerimientos funcionales

| ID   | Requerimiento                                                                                                                                                                                                        | Actor                        | Pantalla / interfaz                    |
| ---- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------- | -------------------------------------- |
| RF01 | Mostrar una portada con accesos al cuestionario y al catálogo                                                                                                                                                       | Visitante                    | `/`, `/inicio`                     |
| RF02 | *(actualizado)* Responder el cuestionario **una pregunta por pantalla**, con un **timeline** de las preguntas de la rama actual, una barra de progreso dinámica y los botones Atrás / Siguiente      | Visitante                    | `POST /cuestionario`                 |
| RF03 | *(actualizado)* Adaptar el cuestionario según la edad y las respuestas: rama básica o técnica, tono del texto, preguntas que se saltan, opciones podadas y valores por defecto                                  | Sistema (cliente y servidor) | `POST /cuestionario`                 |
| RF04 | *(actualizado)* Excluir marcas, entre las compatibles con el SO elegido                                                                                                                                            | Visitante                    | Wizard, pregunta «Marcas»            |
| RF05 | *(actualizado)* Validar en el servidor los datos personales y cada respuesta, volviendo a aplicar activación y poda. Si hay errores, volver al wizard en la primera pregunta con error y conservar las respuestas | Sistema                      | `POST /recomendar`                   |
| RF06 | *(actualizado)* Generar y mostrar **4 recomendaciones por rol** (mejor match global, opción económica, para tu jornada y más potente) con precio, puntaje 0–100, especificaciones, categorías y razones | Sistema                      | Resultado                              |
| RF07 | *(actualizado)* Explicar la decisión: perfiles y requisitos con su motivo, **perfil de búsqueda** (filtros duros y 3 pesos blandos), conteo de aptas, pesos por criterio, modo y tiempo por etapa          | Sistema                      | Resultado, panel «Cómo se decidió» |
| RF08 | Informar el modo de recomendación y, en modo flexible, qué le falta a cada laptop                                                                                                                                  | Sistema                      | Resultado                              |
| RF09 | Consultar el catálogo filtrando por marca y sistema operativo, y ordenando por precio, rendimiento, peso o batería                                                                                                 | Visitante                    | `/catalogo`                          |
| RF10 | Ver la ficha de una laptop con sus especificaciones y categorías inferidas                                                                                                                                          | Visitante                    | `/laptop/<id>`                       |
| RF11 | *(actualizado)* Registrar cada recomendación generada en el historial, **sin nombre ni edad**                                                                                                               | Sistema                      | Interno                                |
| RF12 | Consultar el historial y las estadísticas                                                                                                                                                                           | Visitante                    | `/historial`                         |
| RF13 | *(actualizado)* Cargar y validar el catálogo **y el árbol de preguntas** a través de la capa de datos                                                                                                     | Sistema                      | Interno                                |
| RF14 | Ejecutar escenarios de evaluación y mostrar rama, n.º de preguntas, perfil, modo, recomendación y tiempo por etapa                                                                                                | Equipo                       | CLI `evaluacion.py`                  |
| RF15 | *(nuevo)* Pedir **nombre y edad** en una pantalla inicial, antes de la primera pregunta                                                                                                                      | Visitante                    | `GET/POST /cuestionario`             |
| RF16 | *(nuevo)* Mostrar **alertas de viabilidad** cuando las respuestas chocan entre sí (presupuesto bajo con un uso exigente; mucha batería con poco peso)                                                      | Sistema                      | Wizard y resultado                     |

#### Criterios de aceptación

- **RF02.** Se ve una sola pregunta. El timeline lista las preguntas activas de la rama con su etiqueta corta, marca con ✓ las respondidas y resalta la actual. Al hacer clic en una respondida se vuelve a ella. «Siguiente» y «Ver mi recomendación» están deshabilitados hasta responder (las preguntas opcionales no bloquean). En las preguntas de opción única, elegir con clic o toque avanza solo; con teclado no, para no saltarse opciones al navegar con las flechas. El texto dice «Pregunta *n* de *total*», y el total se recalcula cuando cambia la rama o se salta una pregunta (RN-24).
- **RF03.** Ver RN-19 a RN-22 y el árbol en [docs/wizard-adaptativo.md](docs/wizard-adaptativo.md#árbol-actual). Una respuesta a una pregunta que no corresponde se ignora y se usa el valor por defecto. Por ejemplo, `juegos = 2` con `uso = estudios` da `juegos = 0`.
- **RF04.** Las opciones son las marcas del catálogo con al menos una laptop de un SO válido, sin las que poda el árbol. Si queda menos de 2, la pregunta se salta. Si se marcan todas, el error es «No puedes excluir todas las marcas disponibles para tu sistema».
- **RF05.** Respuesta HTTP 400. Mensajes por pregunta: «Esta pregunta es obligatoria», «Debe ser un número», «Opción no válida», «Esa opción no aplica según tus respuestas anteriores», «Opciones que no aplican: …». Si fallan el nombre o la edad, se vuelve a la pantalla inicial.
- **RF06.** Hasta 4 tarjetas: la principal es la del rol global; las otras dicen su rol y qué significa. Si una laptop cubre varios roles, la tarjeta muestra todos. En modo `sin_resultados` no hay tarjetas y se muestra «No hay laptops con esos filtros».
- **RF07.** El perfil de búsqueda muestra los sistemas y marcas permitidos, el presupuesto máximo (o «sin tope») y los pesos de costo, jornada y especificaciones, que suman 1. Además se informan la etapa, el tono y el número de preguntas respondidas.
- **RF11.** Se guarda el número correlativo (lo asigna el repositorio), la fecha y hora, el perfil, el modo, la laptop del rol global (o «Ninguna») y el tiempo total.
- **RF13.** Al cargar, el catálogo y el árbol se validan (RN-18, RN-28). Si fallan, se lanza `ErrorCatalogo` o `ErrorPreguntas` con un mensaje que dice qué está mal.
- **RF15.** Nombre: de 2 a 40 caracteres, solo letras (con tildes y ñ), espacios, apóstrofo o guion; los espacios repetidos se reducen a uno. Edad: entero entre 6 y 100. Mensajes: «Cuéntanos tu nombre», «Usa solo letras y espacios (de 2 a 40 caracteres)», «Cuéntanos tu edad», «La edad debe ser un número entero», «La edad debe estar entre 6 y 100 años». El wizard saluda con «Hola, *nombre*» y el resultado empieza con el nombre.
- **RF16.** La alerta aparece en la pantalla siguiente a la pregunta que la dispara y se repite en el resultado. No bloquea el avance.

### 6.5 Reglas de negocio

| ID    | Regla                                                                                                                                                                                                                                         | Garantizada por                                               |
| ----- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------- |
| RN-01 | *(actualizado)* Toda pregunta **activa** y obligatoria debe responderse con una opción del árbol que no esté podada                                                                                                                | Controller (`_resolver_pregunta`) + Lógico (`wizard.py`) |
| RN-02 | *(actualizado)* No se pueden excluir todas las marcas compatibles con el SO elegido                                                                                                                                                         | Controller (`_leer`)                                        |
| RN-03 | Topes del presupuesto: 1 → S/2000, 2 → S/3500, 3 → S/5000, 4 → S/7000, 5 → sin tope                                                                                                                                                      | Processor (`PRECIO_MAXIMO`)                                 |
| RN-04 | Rangos de pantalla: 13–14 → 13.0–14.9″; 15–16 → 15.0–16.9″; 17+ → 17.0–20.0″; indiferente → cualquiera                                                                                                                            | Processor (`RANGOS_PANTALLA`)                               |
| RN-05 | El uso declarado define el perfil principal: estudios → ESTUDIANTE, programación → PROGRAMADOR, diseño → CREATIVO, gaming → GAMER, ingeniería → INGENIERIA, multimedia → HOGAR                                                       | Lógico (`uso_define_perfil`)                               |
| RN-06 | *(actualizado)* Perfiles secundarios: juegos exigentes → GAMER; etapa escolar o universitaria → ESTUDIANTE; adulto mayor → HOGAR; nivel técnico 3 → PROGRAMADOR. La etapa se deriva de la edad (RN-19)                                 | Lógico (`respuesta_sugiere_perfil`)                        |
| RN-07 | *(actualizado)* Los requisitos salen del perfil principal (`requiere`) y del campo `exige` de cada opción elegida o asignada por defecto. Si un atributo tiene varios, vale el más exigente                                           | Lógico (`requisito`) + Datos (`respuestas.csv`)          |
| RN-08 | Un nivel cumple a otro si es igual o superior: alta ⊇ media ⊇ baja                                                                                                                                                                          | Lógico (`cumple`)                                          |
| RN-09 | Si el SO es explícito, solo se aceptan laptops con ese SO. Si es «indiferente», a un usuario con nivel técnico 1 no se le recomienda Linux                                                                                                | Lógico (`so_valido`)                                       |
| RN-10 | Una laptop de una marca excluida nunca se recomienda, en ningún modo                                                                                                                                                                         | Lógico (`permitida`)                                       |
| RN-11 | Modo **estricto**: si al menos una candidata es apta, los roles se eligen solo entre las aptas                                                                                                                                          | Controller                                                    |
| RN-12 | Modo **flexible**: si ninguna es apta pero hay permitidas, se usan las permitidas y cada requisito incumplido multiplica el puntaje por (1 − 0.15 × n)                                                                                | Controller + Processor                                        |
| RN-13 | Modo **alternativas**: si ninguna candidata es permitida, se buscan en todo el catálogo sin presupuesto ni pantalla, pero respetando el SO y las marcas excluidas                                                                      | Controller + Lógico (`permitidas_en`)                      |
| RN-14 | Modo **sin resultados**: si ninguna laptop del catálogo tiene un SO válido y una marca no excluida, no se recomienda nada. Con el árbol actual solo ocurre si el catálogo no tiene laptops del SO elegido                           | Controller                                                    |
| RN-15 | *(actualizado)* El puntaje usa una suma ponderada con normalización min-max sobre la selección; precio y peso son criterios de costo. Se muestran como máximo **4** laptops (una por rol, RN-25)                                   | Processor (`rankear`, `recomendar_por_rol`)               |
| RN-16 | Una laptop pertenece a una categoría si cumple los dos niveles de `regla_categoria`. Puede tener 0 o más                                                                                                                                  | Lógico (`categoria`)                                       |
| RN-17 | *(actualizado)* El historial vive en memoria (`HistorialEnMemoria`): lo comparten todos los visitantes, se pierde al reiniciar y **no guarda nombre ni edad**                                                                       | Datos                                                         |
| RN-18 | El catálogo debe tener al menos 10 laptops con ids únicos y todos los campos del modelo `Laptop`                                                                                                                                          | Datos (`validar_catalogo`)                                  |
| RN-19 | *(nuevo)* La etapa se deriva de la edad: 6–14 escolar, 15–24 universitario, 25–59 profesional, 60–100 adulto mayor. Escolar y adulto mayor empiezan con el tono básico                                                                 | Processor (`etapa_por_edad`)                                |
| RN-20 | *(nuevo)* La rama es **técnica** si el uso es programación, diseño, gaming o ingeniería **y** la etapa no es escolar; si no, es **básica**. Define qué preguntas se hacen y en qué tono                            | Lógico (`EstadoWizard.rama`) + Datos                       |
| RN-21 | *(nuevo)* Una pregunta se muestra solo si se cumple su condición (incluida la rama). Si se salta, toma su valor por defecto, que puede depender de respuestas anteriores (p. ej., escolar → prioridad «valor», nivel técnico 1)        | Lógico (`activa`, `defecto`)                             |
| RN-22 | *(nuevo)* Poda: escolar sin presupuesto 4–5 ni uso «ingeniería»; gaming sin macOS; nivel técnico 1 sin Linux; macOS → se salta Marcas; Windows/Linux → Apple no aparece en Marcas; 11 h de batería + ≤ 1.5 kg → sin GPU potente   | Lógico (`podadas`) + Datos                                 |
| RN-23 | *(nuevo)* Alertas: presupuesto < S/2000 con uso gaming, diseño o ingeniería; 11 h de batería con ≤ 1.5 kg. Informan, pero no bloquean                                                                                                   | Lógico (`alertas`) + Datos                                 |
| RN-24 | *(nuevo)* Progreso = respondidas / (respondidas + restantes estimadas en la rama actual). Al avanzar no retrocede; solo baja al volver atrás                                                                                               | Cliente (`wizard.js`)                                       |
| RN-25 | *(nuevo)* Roles en orden: global (mayor puntaje), costo (menor precio), jornada (batería + portabilidad), especificaciones (CPU + GPU + RAM + almacenamiento), sin repetir laptop. Si no quedan distintas, el rol se suma a la que lo gana | Processor (`recomendar_por_rol`)                            |
| RN-26 | *(nuevo)* Payload: filtros duros (SO válidos, marcas permitidas, presupuesto máximo) y 3 pesos blandos que suman 1: costo = precio; jornada = batería + portabilidad; especificaciones = CPU + GPU + RAM + almacenamiento + pantalla     | Processor (`pesos_agregados`) + Controller                  |
| RN-27 | *(nuevo)* Nombre de 2 a 40 letras y espacios; edad entera entre 6 y 100. Solo se usan para personalizar la consulta                                                                                                                         | Controller (`datos_personales`)                             |
| RN-28 | *(nuevo)* El árbol es coherente: ids únicos; las condiciones solo usan campos ya respondidos o derivados; toda pregunta que puede saltarse tiene valor por defecto; las exigencias e impactos usan atributos y criterios conocidos        | Datos (`validar_arbol`)                                     |

**Conceptos derivados** (se calculan en cada consulta, no se guardan): *etapa* (de la edad), *rama* (de etapa y uso), *candidata* (dentro del presupuesto y la pantalla), *permitida* (candidata con SO y marca válidos) y *apta* (permitida que cumple todos los requisitos).

**Etiquetas en pantalla:**

| Valor                                                           | Texto                                                                    |
| --------------------------------------------------------------- | ------------------------------------------------------------------------ |
| `estricto`                                                    | Cumple todo lo que necesitas                                             |
| `flexible`                                                    | Ninguna laptop cumplía todo; estas son las más cercanas                |
| `alternativas`                                                | Ampliamos presupuesto y pantalla, respetando tu sistema y marcas         |
| `sin_resultados`                                              | Sin coincidencias exactas                                                |
| rol `global` / `costo` / `jornada` / `especificaciones` | Mejor match global / Opción económica / Para tu jornada / Más potente |

### 6.6 Requerimientos no funcionales

| ID    | Categoría                    | Requerimiento                                                                                                                                                                                                                                                               | Cómo se verifica                                                                                                                          |
| ----- | ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| RNF01 | Desempeño                    | *(actualizado)* Wizard + filtrado + inferencia + ranking < 200 ms por consulta                                                                                                                                                                                            | `python evaluacion.py` con 194 laptops: unos 105 ms en promedio; se supera solo cuando hay muchas laptops aptas (Ingeniero CAD: ~285 ms) |
| RNF02 | Observabilidad                | *(actualizado)* Cada consulta mide `wizard_validacion`, `funcional_filtrado`, `logico_inferencia`, `funcional_ranking` y `total`                                                                                                                                | `test_tiempos_por_etapa`; panel «Cómo se decidió»                                                                                    |
| RNF03 | Explicabilidad                | Toda recomendación muestra el perfil, los requisitos con su motivo, el perfil de búsqueda y los pesos                                                                                                                                                                     | `test_recomendacion_se_muestra`                                                                                                          |
| RNF04 | Mantenibilidad / arquitectura | *(actualizado)* Módulos `controller`, `processor`, `logic_rules`, `ui` y `data`; `processor` y `logic_rules` no se importan entre sí; solo `controller` usa los repositorios, y solo a través de sus `Protocol`                                      | Revisar los `import`; sección 3.1                                                                                                       |
| RNF05 | Paradigma funcional           | `processor` solo tiene funciones puras sobre datos inmutables                                                                                                                                                                                                             | `test_aplicar_ajustes_no_modifica_la_entrada`, `test_rankear_es_determinista_y_ordenado`                                               |
| RNF06 | Paradigma lógico             | *(actualizado)* Rama, activación, poda, perfiles, requisitos, aptitud, incumplimientos y categorías se deducen con kanren                                                                                                                                               | `test_logic_rules.py` y `test_wizard.py`                                                                                               |
| RNF07 | Compatibilidad                | Python ≥ 3.11; Flask ≥ 3.0; miniKanren ≥ 1.0.3                                                                                                                                                                                                                           | `requirements.txt`                                                                                                                       |
| RNF08 | Calidad                       | *(actualizado)* La suite pasa completa (hoy 154 pruebas en unos 8 s)                                                                                                                                                                                                      | `pytest -v`                                                                                                                              |
| RNF09 | Usabilidad responsive         | Cortes en 900, 700 y 560 px, sin desplazamiento horizontal desde 360 px. El timeline se acomoda en varias filas                                                                                                                                                             | `@media` en `estilos.css`; DevTools a 360 px                                                                                           |
| RNF10 | Accesibilidad                 | *(actualizado)* `lang="es"`; `aria-current` en la navegación y en la pregunta actual del timeline; `<progress>` nativo; alertas en `<output aria-live>`; foco en el enunciado de cada pregunta; `aria-invalid` en datos personales; `prefers-reduced-motion` | Revisión de plantillas y CSS                                                                                                              |
| RNF11 | Degradación                  | Sin internet: laptop ilustrada en CSS y fuente del sistema. Sin JavaScript: todas las preguntas en una sola página y el servidor aplica las reglas igual                                                                                                                   | Probar sin conexión o con JS desactivado                                                                                                  |
| RNF12 | Robustez                      | *(actualizado)* Un catálogo o un árbol inválido falla al cargar con un mensaje claro                                                                                                                                                                                   | `test_datos.py` (11 pruebas de validación)                                                                                              |
| RNF13 | Determinismo                  | Las mismas respuestas sobre el mismo catálogo producen siempre las mismas recomendaciones                                                                                                                                                                                  | `test_rankear_es_determinista_y_ordenado`                                                                                                |
| RNF14 | Intercambiabilidad de datos   | *(nuevo)* Cambiar la fuente de datos solo requiere implementar los `Protocol` y cambiar `repositorios_por_defecto()`                                                                                                                                                  | `test_el_controlador_funciona_con_otro_catalogo`, `test_implementaciones_cumplen_los_contratos`                                        |
| RNF15 | Integridad                    | *(nuevo)* El servidor no confía en el navegador: un formulario manipulado no puede saltarse la poda ni responder preguntas que no corresponden                                                                                                                           | `test_wizard.py` (poda y respuestas ignoradas)                                                                                           |
| RNF16 | Privacidad                    | *(nuevo)* El nombre y la edad no se guardan en el historial ni en ningún archivo                                                                                                                                                                                         | `test_el_historial_no_guarda_datos_personales`                                                                                           |

### 6.7 Pantallas y trazabilidad

| Pantalla         | Plantilla                             | RF                           | RN                          |
| ---------------- | ------------------------------------- | ---------------------------- | --------------------------- |
| Portada          | `inicio.html`                       | RF01                         | —                          |
| Datos personales | `datos_personales.html`             | RF15                         | RN-19, RN-27                |
| Wizard           | `cuestionario.html` + `wizard.js` | RF02, RF03, RF04, RF05, RF16 | RN-01, RN-02, RN-20 a RN-24 |
| Resultado        | `resultado.html`                    | RF06, RF07, RF08, RF16       | RN-03 a RN-15, RN-25, RN-26 |
| Catálogo        | `catalogo.html`                     | RF09                         | RN-16                       |
| Ficha            | `detalle.html`                      | RF10                         | RN-16                       |
| Historial        | `historial.html`                    | RF11, RF12                   | RN-17                       |
| Error 404        | `error.html`                        | RF10                         | —                          |
| Carga de datos   | `recomendador/data/`                | RF13                         | RN-18, RN-28                |
| CLI              | `evaluacion.py`                     | RF14                         | RNF01, RNF02                |

---

## 7. Pruebas y evaluación

| Archivo                                             | Casos | Qué cubre                                                                                                                        |
| --------------------------------------------------- | ----- | --------------------------------------------------------------------------------------------------------------------------------- |
| [`test_datos.py`](tests/test_datos.py)             | 15    | Contratos `Protocol`, catálogo intercambiable, historial, lectura y validación del catálogo CSV y del banco de preguntas CSV |
| [`test_processor.py`](tests/test_processor.py)     | 33    | Prefiltro, umbrales, hechos, edad → etapa, impactos, pesos agregados, ranking, 4 roles, penalización y razones                  |
| [`test_logic_rules.py`](tests/test_logic_rules.py) | 19    | Perfiles, requisitos (del perfil y del árbol), SO sugerido, marcas excluidas, aptas vs. incumplidas y categorías                |
| [`test_wizard.py`](tests/test_wizard.py)           | 31    | Datos personales, ramas, recorridos, respuestas ignoradas, poda, salto de marcas, preguntas por uso, alertas y mapa de marcas     |
| [`test_controller.py`](tests/test_controller.py)   | 16    | Validación, los 4 modos, 4 roles, perfil de búsqueda, historial sin datos personales y tiempos                                  |
| [`test_web.py`](tests/test_web.py)                 | 16    | Páginas, pantalla inicial, wizard, resultado con roles, errores 400/404, sin resultados e historial                              |
| [`test_escenarios.py`](tests/test_escenarios.py)   | 7     | Usuarios completos de punta a punta, incluido un niño de 10 años                                                                |

Además, el wizard se recorrió en Chrome (headless) con los tres perfiles de [docs/wizard-adaptativo.md](docs/wizard-adaptativo.md#3-recorridos-comparados): poda, timeline, progreso, alertas y envío.

**Resultados de `python evaluacion.py`** (30 repeticiones, promedio en ms, macOS / Python 3.11.7):

| Escenario                  | Rama     | Preguntas | Perfil      | Modo     | Aptas / candidatas | Mejor match                           | Puntaje | Wizard | Lógico | Total  |
| -------------------------- | -------- | --------- | ----------- | -------- | ------------------ | ------------------------------------- | ------- | ------ | ------- | ------ |
| Niño de 10 años, colegio | básica  | 9         | ESTUDIANTE  | estricto | 9 / 52             | ASUS Zenbook 14 UX3480QA OLED         | 57      | 21.05  | 30.68   | 52.07  |
| Gamer, S/5000-7000         | técnica | 18        | GAMER       | estricto | 32 / 143           | Gigabyte AERO X16 RTX 5070            | 70      | 14.26  | 133.16  | 148.16 |
| Universitario móvil       | básica  | 16        | ESTUDIANTE  | estricto | 19 / 99            | ASUS Zenbook A14 Snapdragon X         | 60      | 18.57  | 78.22   | 97.30  |
| Adulto mayor, < S/2000     | básica  | 15        | HOGAR       | estricto | 1 / 13             | ASUS Vivobook 16 X1607QA Snapdragon X | 100     | 18.48  | 8.90    | 27.57  |
| Diseñador con macOS       | técnica | 15        | CREATIVO    | estricto | 7 / 178            | Apple MacBook Pro 14 M5 Pro           | 90      | 12.87  | 82.89   | 96.36  |
| Ingeniero CAD              | técnica | 17        | INGENIERIA  | estricto | 85 / 178           | ASUS ROG Flow Z13 2 en 1              | 78      | 19.11  | 264.56  | 284.93 |
| Ing. de Sistemas, Windows  | técnica | 18        | PROGRAMADOR | estricto | 86 / 143           | ASUS TUF Gaming A14 Ryzen AI Max+     | 71      | 15.67  | 133.62  | 150.55 |
| Ing. de Sistemas, macOS    | técnica | 17        | PROGRAMADOR | estricto | 7 / 178            | Apple MacBook Pro 14 M5 Pro           | 76      | 12.67  | 42.32   | 55.58  |
| Programador sin Apple      | técnica | 17        | PROGRAMADOR | estricto | 93 / 143           | ASUS TUF Gaming A14 Ryzen AI Max+     | 77      | 18.58  | 152.21  | 172.05 |
| Gamer, < S/2000            | técnica | 18        | GAMER       | flexible | 0 / 13             | ASUS Vivobook 16 X1607QA Snapdragon X | 78      | 14.12  | 8.19    | 22.61  |

Consultas ejecutadas: 300  |  tiempo promedio: 110.72 ms  |  máximo: 782.92 ms (la primera consulta incluye deducir las categorías del catálogo).

La inferencia lógica sigue siendo la etapa más costosa. Para escalar a 194 laptops: `incumple` ordena sus metas de la más selectiva a la menos; `aptas` e `incumplimientos` reutilizan las permitidas ya deducidas como hechos `permitida_id(L)` y prueban primero los requisitos más exigentes; y las categorías, que solo dependen del catálogo, se deducen una vez y se memorizan. El filtrado y el ranking funcionales siguen por debajo de 1 ms.

---

## 8. Estructura del proyecto

```text
app.py                         punto de entrada (servidor de desarrollo)
evaluacion.py                  métricas de desempeño por escenario
docs/wizard-adaptativo.md      esquema del árbol, poda, payload y recorridos comparados
requirements.txt · pytest.ini
recomendador/
  __init__.py                  create_app(): pide los repositorios a la capa de datos
  modelos.py                   dataclasses inmutables compartidas (incluye el árbol de preguntas)
  data/                        CAPA DE DATOS (único lugar que cambia al integrar una BD)
    __init__.py                repositorios_por_defecto()
    interfaces.py              Protocol: RepositorioCatalogo, RepositorioPreguntas, RepositorioHistorial
    catalogo_csv.py            CatalogoCSV, CatalogoEnMemoria, validar_catalogo
    preguntas_csv.py           PreguntasCSV, leer_crudo, construir_arbol, validar_arbol
    historial_memoria.py       HistorialEnMemoria
    laptops.csv                base de conocimiento (194 laptops, con tienda y link de compra)
    preguntas/                 banco del wizard en CSV (29 preguntas, 95 respuestas, 6 alertas)
      preguntas.csv · respuestas.csv · reglas_poda.csv · derivados.csv · alertas.csv
  controller/
    recomendador_controller.py datos personales, recorrido del árbol, flujo, modos, historial
  processor/
    transformaciones.py        filtros, discretización, edad → etapa, árbol → hechos e impactos
    ranking.py                 pesos, suma ponderada, pesos agregados, 4 roles, razones
  logic_rules/
    base_conocimiento.py       hechos estáticos (relaciones kanren)
    reglas.py                  reglas de recomendación y consultas
    wizard.py                  rama, activación, poda, defectos y marcas compatibles
  ui/
    routes.py                  blueprint Flask
    etiquetas.py               perfiles, roles, modos y motivos legibles
    templates/                 base, inicio, datos_personales, cuestionario, resultado, catálogo, detalle, historial, error
    static/                    css/estilos.css · js/wizard.js · js/laptop3d.js · logo-jm-laptops.svg
tests/                         conftest + 7 archivos de pruebas
```

---

## 9. Decisiones, mejoras y pendientes

### 9.1 Decisiones

| Fecha      | Pregunta                                                                           | Decisión                                                                                                                                                              | Motivo                                                                                          |
| ---------- | ---------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| 2026-11-18 | En modo `alternativas` se recomendaban laptops con otro SO o de marcas excluidas | Las alternativas relajan solo el presupuesto y la pantalla; si no queda ninguna laptop, el modo es `sin_resultados` (RN-13, RN-14)                                   | Recomendar una marca excluida contradice una respuesta explícita                               |
| 2026-11-18 | ¿El historial es por sesión o global?                                            | Se documenta como está: global y en memoria (RN-17)                                                                                                                   | Refleja el comportamiento real                                                                  |
| 2026-11-18 | Formato de los diagramas                                                           | Mermaid                                                                                                                                                                | GitHub y VS Code lo muestran directamente                                                       |
| 2026-11-18 | ¿Cuánto de la propuesta de wizard adaptativo se implementa?                      | Árbol con ramas y poda, progreso dinámico y 4 recomendaciones por rol. Quedan fuera financiamiento, reacondicionados y año, porque el catálogo no tiene esos datos | Cumple las 4 reglas propuestas con los datos disponibles                                        |
| 2026-11-18 | ¿Quién decide la siguiente pregunta y la poda?                                   | El navegador, para la experiencia; el servidor vuelve a aplicar las mismas reglas con kanren al enviar                                                                 | Navegación sin recargas y sin confiar en el cliente (RNF15)                                    |
| 2026-11-18 | ¿Qué hace la edad?                                                               | Deriva la etapa (que reemplaza a la pregunta «etapa») y el tono inicial. El nombre solo personaliza y no se guarda                                                   | El historial es compartido entre visitantes (RNF16)                                             |
| 2026-11-18 | ¿Qué se abstrae en la capa de datos?                                             | Catálogo, árbol de preguntas e historial, detrás de `Protocol`                                                                                                    | Integrar una BD solo cambia `recomendador/data/`                                              |
| 2026-11-18 | ¿Marcas preferidas o excluidas?                                                   | Se mantienen las excluidas, podadas por SO                                                                                                                             | Elegir una sola marca preferida cierra el catálogo con facilidad y puede llevar a 0 resultados |
| 2026-11-18 | Umbrales de la regla «portabilidad vs. potencia»                                 | 11 h y 1.5 kg, en vez de 10 h y 1.4 kg                                                                                                                                 | Coinciden con los niveles «alta» de la discretización existente                              |

### 9.2 Mejoras propuestas

1. ~~**Banco de preguntas adaptativo por perfil.**~~ Implementado como árbol con ramas (sección 5.1). Ya incluye preguntas específicas por perfil (fluidez y streaming para GAMER, tipo de desarrollo, software de ingeniería, edición 4K, IA local, calidad de pantalla). Se agregan más editando solo los CSV de `data/preguntas/` (si el catálogo tiene el atributo).
2. **Implementar `HistorialSQL` y `CatalogoSQL`** en `recomendador/data/` (SQLite para empezar) y separar el historial por sesión de Flask.
3. ~~**Validar las dependencias también en el servidor.**~~ Implementado (RF05, RNF15).
4. ~~**Actualizar el catálogo** con precios de tiendas peruanas.~~ Hecho con Falabella, Plaza Vea, La Curacao, Efe y Tiendamia (172 modelos con enlace de compra). Pendiente: reemplazar los puntajes estimados por benchmarks públicos, sumar Mercado Libre (requiere su API con credenciales) y refrescar precios periódicamente.
5. **Servir Three.js y la fuente desde `static/`** para no depender de un CDN.
6. **Pantallas de administración** del catálogo y del árbol de preguntas, que solo serían viables con la base de datos.

### 9.3 Preguntas abiertas

| # | Pregunta                                                                                                                                  | Afecta a    | Responsable |
| - | ----------------------------------------------------------------------------------------------------------------------------------------- | ----------- | ----------- |
| 1 | En modo `alternativas`, ¿conviene priorizar las laptops más cercanas al presupuesto, en lugar de rankearlas con los pesos del perfil? | RN-13       | Equipo      |
| 2 | ¿Se agregará el enlace al prototipo de Figma (índice del informe, sección 3.3)?                                                       | Sección 10 | Equipo      |
| 3 | ¿Se agrega un tramo de presupuesto «menos de S/1500»? Hoy el catálogo empieza en S/1399 y solo 1 laptop quedaría en ese tramo        | RN-03       | Equipo      |

---

## 10. Equipo

| Integrante        | Rol |
| ----------------- | --- |
| _por completar_ |     |

Curso: Lenguajes de Programación 2026-1 · Docente: _por completar_ · Prototipo Figma: _por completar_
