# Sistema web de recomendación de laptops (multiparadigma)

Aplicación web en Python que recomienda qué laptop comprar a partir de un cuestionario de 12 preguntas, combinando tres paradigmas de programación en módulos separados:

| Paradigma | Módulo | Qué hace |
|---|---|---|
| Imperativo / OO | `recomendador/controller/` | Valida el formulario, coordina el flujo, decide el modo (estricto o flexible), guarda el historial y mide tiempos |
| Funcional | `recomendador/processor/` | Filtra por presupuesto, convierte specs en hechos, calcula pesos y rankea con funciones puras (`map`, `filter`, `reduce`, `lambda`, closures) |
| Lógico | `recomendador/logic_rules/` | Con **kanren** deduce el perfil, los requisitos mínimos, qué laptops son aptas, qué les falta y su categoría |
| Interfaz | `recomendador/ui/` | Flask + plantillas Jinja2: cuestionario por pasos, resultado, catálogo, detalle e historial |

## Requisitos

- Python 3.11 o superior
- Dependencias: `Flask`, `miniKanren` (se importa como `kanren`) y `pytest`

## Instalación

```bash
python -m venv .venv
# Windows:      .venv\Scripts\activate
# Linux/macOS:  source .venv/bin/activate
pip install -r requirements.txt
```

## Ejecución

```bash
python app.py
```

Abrir http://127.0.0.1:5000

| Ruta | Página |
|---|---|
| `/` | Cuestionario |
| `/recomendar` (POST) | Recomendación final y panel "Cómo se decidió" |
| `/catalogo` | Catálogo con filtros por marca y sistema, y orden por precio, rendimiento, peso o batería |
| `/laptop/<id>` | Ficha de una laptop con sus categorías inferidas |
| `/historial` | Consultas de la sesión y tiempos promedio |

## Pruebas y evaluación

```bash
pytest -v               # 62 pruebas: funcional, lógico, controlador, web y escenarios de usuario
python evaluacion.py    # tabla de escenarios con perfil, modo, recomendación y tiempo por etapa
```

## Estructura

```
app.py                         punto de entrada
evaluacion.py                  métricas de desempeño por escenario
recomendador/
  __init__.py                  create_app()
  modelos.py                   dataclasses inmutables compartidas
  data/laptops.json            base de conocimiento (22 laptops)
  controller/
    repositorio.py             lectura y validación del catálogo
    recomendador_controller.py flujo principal, validación, historial
  processor/
    transformaciones.py        filtros, discretización a hechos, consultas del catálogo
    ranking.py                 pesos por perfil, ajustes y suma ponderada
  logic_rules/
    base_conocimiento.py       hechos estáticos (relaciones kanren)
    reglas.py                  reglas de inferencia y consultas
  ui/
    routes.py, etiquetas.py, templates/, static/
tests/
```

## Flujo de una recomendación

```
Formulario ──► Controller.validar()                         [imperativo]
           ──► processor.prefiltrar() + extraer_hechos()    [funcional]
           ──► logic_rules.inferir()                        [lógico]
                 perfil ─► requisitos ─► aptas / incumplimientos / categorías
           ──► Controller decide: estricto | flexible | sin resultados   [imperativo]
           ──► processor.calcular_pesos() + rankear()       [funcional]
           ──► plantilla resultado.html                     [ui]
```

Los precios y puntajes de rendimiento del catálogo son referenciales. Para la versión final conviene actualizarlos con datos de tiendas peruanas y benchmarks públicos.
