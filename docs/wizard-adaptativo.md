# Wizard adaptativo: árbol de preguntas, poda y payload

El cuestionario de JM Laptops funciona como un **árbol de decisión con poda**. Las preguntas, sus condiciones, sus reglas de poda y su efecto en el motor no están escritos en el código: viven en los CSV de [`recomendador/data/preguntas/`](../recomendador/data/preguntas/). Ese banco de preguntas lo leen dos evaluadores (el navegador lo recibe ya convertido a JSON desde el servidor):

- **Navegador** ([`wizard.js`](../recomendador/ui/static/js/wizard.js)): muestra una pregunta por pantalla, calcula el timeline y el progreso, y oculta las opciones podadas.
- **Servidor** ([`logic_rules/wizard.py`](../recomendador/logic_rules/wizard.py)): convierte cada condición en metas de **kanren** y vuelve a recorrer el árbol al recibir el formulario. Una respuesta podada o de una pregunta que no correspondía se rechaza o se ignora, aunque alguien manipule el formulario.

Este documento cubre lo que planteó el equipo para el wizard: las 4 reglas, el esquema del árbol y la comparación de recorridos.

---

## 1. Cómo se cumplen las 4 reglas

| Regla propuesta | Implementación | Diferencias con la propuesta |
|---|---|---|
| **1. Calibración inicial** (edad/etapa + propósito definen el tono y la profundidad) | Una pantalla previa pide **nombre y edad**. La edad se convierte en `etapa` (6–14 escolar, 15–24 universitario, 25–59 profesional, 60–100 adulto mayor). La primera pregunta es `uso`. Con `etapa` y `uso` se deduce la **rama**: `tecnico` si el uso es programación, diseño, gaming o ingeniería y la etapa no es escolar; si no, `basico`. Cada pregunta y cada opción tienen un texto básico (sin jerga) y uno técnico. | No hay financiamiento ni cuotas en el catálogo, así que no hay nada que deshabilitar. Para la etapa escolar se podan los presupuestos 4, 5 y 6 («montos realistas al contado») y la prioridad pasa a «valor» por defecto. |
| **2. Coherencia y poda** | `reglas_poda` por pregunta: **macOS → se salta Marcas** (solo Apple ofrece macOS); **Windows o Linux → Apple sale de las opciones de marca**. Además, las marcas se calculan desde el catálogo con kanren (`marca_compatible(M) :- laptop(_, M, S), so_valido(S)`): si queda una sola marca, la pregunta se salta (con el catálogo actual Linux ofrece Lenovo y MSI, así que se pregunta). **Presupuesto bajo + tarea pesada →** alerta amigable, y el motor nunca devuelve 0 resultados mientras exista alguna laptop con el SO y las marcas válidas (modos flexible y alternativas). **11 h de batería + 1.5 kg o menos →** se poda la GPU potente (RTX xx70/xx80) y se muestra una alerta que orienta a ultrabooks. Otras podas: escolar sin «Ingeniería»; gaming sin macOS; nivel técnico básico sin Linux. | Las marcas se **excluyen**, no se eligen como preferidas: así el usuario no cierra el catálogo por accidente (RN-02). Los umbrales son 11 h y 1.5 kg (no 10 h y 1.4 kg) para coincidir con la discretización existente (batería alta ≥ 11 h, portabilidad alta ≤ 1.5 kg). No hay equipos reacondicionados, así que la alerta habla de «opciones de entrada». |
| **3. Progreso dinámico** | `Progreso = respondidas / (respondidas + restantes estimadas en la rama actual)`. Las restantes se recalculan en cada cambio con las mismas reglas de activación. Mientras no se conoce la rama (antes de responder «Uso») se estima con el tono que da la edad; un campo sin responder se trata como «aún posible» si la condición es de exclusión (`no_en`). El porcentaje nunca baja al avanzar: solo baja si la persona vuelve atrás. Sobre la barra hay un **timeline** con una etiqueta por pregunta activa (✓ respondida, actual o pendiente) y se puede saltar a las ya respondidas. | — |
| **4. Payload y 4 recomendaciones** | `PerfilBusqueda` = filtros duros (sistemas permitidos, marcas permitidas, presupuesto máximo) + 3 pesos blandos que suman 1 (`costo` = precio; `jornada` = batería + portabilidad; `especificaciones` = CPU + GPU + RAM + almacenamiento + pantalla). El motor devuelve 4 **roles**: mejor match global, opción económica, para tu jornada y más potente. | Una misma laptop puede cubrir varios roles: cuando hay menos de 4 laptops distintas, o cuando la que ya fue elegida es la mejor en el criterio del rol (p. ej. la ganadora global ya es la más barata, así que también es la «opción económica»). Así ninguna tarjeta contradice su rol; se muestran menos tarjetas, pero siempre se cubren los 4 roles. |

---

## 2. Esquema del banco de preguntas (CSV)

El árbol se guarda en cinco tablas CSV (UTF-8, con encabezado) dentro de `recomendador/data/preguntas/`. [`preguntas_csv.py`](../recomendador/data/preguntas_csv.py) las une en un diccionario intermedio (`leer_crudo`) y lo convierte en dataclasses inmutables (`construir_arbol`).

| Archivo | Una fila por… | Columnas |
|---|---|---|
| `preguntas.csv` | pregunta, **en el orden del wizard** | `id, etiqueta, nivel_perfil, tipo, tipo_valor, texto_basico, texto_tecnico, condicion_activacion, valor_por_defecto, opciones_desde, omitir_si_menos_de, obligatoria, extremo_min, extremo_max` |
| `respuestas.csv` | opción de respuesta | `pregunta_id, valor, texto_basico, texto_tecnico, exige, impacto_en_pesos` |
| `reglas_poda.csv` | regla de poda | `pregunta_id, si, quitar, motivo` |
| `derivados.csv` | rango de edad o regla de rama | `derivado (etapa \| rama), valor, desde, hasta, si, exige` |
| `alertas.csv` | alerta | `id, despues_de, si, mensaje` |

### Mini-sintaxis dentro de las celdas

| Celda | Sintaxis | Ejemplo |
|---|---|---|
| Condición (`condicion_activacion`, `si`) | cláusulas unidas por `;` (AND). `campo=a\|b` es «en», `campo!=a\|b` es «no en» | `horas_bateria=larga; peso_max=ligera` |
| `exige` | `atributo:nivel` separados por `;` | `cpu:alta; ram:media` |
| `impacto_en_pesos` | `criterio:delta` separados por `;` | `gpu:0.05; precio:-0.05` |
| `quitar` | valores separados por `\|` | `4\|5\|6` |
| `valor_por_defecto` | un valor, o alternativas `condición => valor` separadas por `\|\|`; la última sin condición. `[]` es la lista vacía | `etapa=escolar => valor \|\| equilibrio` |
| `texto_tecnico` | vacío = igual al texto básico | — |
| `obligatoria` | vacío = sí; `no` = puede quedar en blanco | — |

Los valores se convierten según el `tipo_valor` de la pregunta (`entero` o `texto`). Una condición solo puede referirse a `edad`, `etapa`, `rama` o a preguntas **anteriores**.

### Significado de los campos

| Campo | Valores | Significado |
|---|---|---|
| `id` | texto | Nombre del campo en el formulario y en los hechos `responde(id, valor)` |
| `etiqueta` | texto | Nombre corto que aparece en el timeline |
| `nivel_perfil` | `todos` \| `basico` \| `tecnico` | Rama en la que se pregunta. Agrega a la condición la cláusula `rama ∈ {nivel}` |
| `tipo` | `unica` \| `escala` \| `multiple` | Botones de opción, escala 1–5 o casillas |
| `tipo_valor` | `entero` \| `texto` | Cómo se convierte la respuesta |
| `condicion_activacion` | condición | La pregunta se muestra si se cumple |
| `valor_por_defecto` | ver sintaxis | Obligatorio si la pregunta puede saltarse |
| `opciones_desde` | `catalogo.marcas` | Las opciones salen del catálogo (marcas compatibles con el SO) |
| `omitir_si_menos_de` | entero | Se salta si después de podar quedan menos opciones |
| `extremo_min`, `extremo_max` | texto | Rótulos de los extremos de una escala |
| `exige` (respuesta) | ver sintaxis | Requisito mínimo **duro**. Se carga en kanren como `preferencia_exige(pregunta, valor, atributo, nivel)` |
| `impacto_en_pesos` (respuesta) | ver sintaxis | Ajuste **blando** de los pesos del ranking (cpu, gpu, ram, almacenamiento, bateria, portabilidad, pantalla, precio) |

### Validaciones al cargar

`preguntas_csv.py` rechaza el banco con `ErrorPreguntas` si: falta un archivo; una condición está mal escrita; una respuesta o regla apunta a una pregunta inexistente; hay ids repetidos; una condición usa un campo que todavía no está respondido ni derivado; una pregunta que puede saltarse no tiene valor por defecto; una regla de poda quita valores que no existen; una exigencia usa un atributo o nivel desconocido; un impacto apunta a un criterio desconocido; o una alerta apunta a una pregunta inexistente.

### Árbol actual

| # | id | Rama | Se muestra si… | Poda | Efecto (exige / impacto) |
|---|---|---|---|---|---|
| 1 | `uso` | todos | siempre | escolar: sin `ingenieria` | define el perfil principal y la rama |
| 2 | `presupuesto` | todos | siempre | escolar: sin 4, 5 y 6 | filtro duro de precio (6 tramos: < S/2000 … > S/10 000) |
| 3 | `prioridad` | todos | etapa ≠ escolar (escolar → `valor`) | — | rendimiento: cpu/gpu +.05, precio −.05 · valor: precio +.10 |
| 4 | `nivel_tecnico` | básica | etapa ≠ escolar (escolar → 1; técnica → 2) | — | SO sugerido; 3 → perfil secundario PROGRAMADOR |
| 5 | `juegos` | todos | uso = gaming (si no → 0) | — | exigentes: GPU alta, gpu +.10 |
| 6 | `fluidez` | todos | uso = gaming | presupuesto 1: sin `alto` | 120 FPS+: GPU alta y pantalla media |
| 7 | `streaming` | todos | uso = gaming | — | ocasional: CPU media · frecuente: CPU alta y RAM media |
| 8 | `carga` | básica | uso ≠ gaming | — | media: CPU media · pesada: CPU y RAM media |
| 9 | `multitarea` | básica | etapa ≠ escolar | — | varias: RAM media · muchas: RAM alta |
| 10 | `virtualizacion` | técnica | uso ∈ {programación, ingeniería} | — | ocasional: RAM media · intensivo: RAM alta, CPU media |
| 11 | `desarrollo` | técnica | uso = programación | — | móvil: CPU y RAM media · datos/IA: RAM alta, GPU media · videojuegos: GPU alta |
| 12 | `software_ingenieria` | todos | uso = ingeniería | — | CAD 2D: GPU media · CAD 3D: CPU alta, GPU y RAM media · simulación: CPU y RAM alta |
| 13 | `edicion` | todos | uso = diseño | — | video HD: CPU y RAM media · 4K/3D: CPU y RAM alta, GPU media |
| 14 | `cpu_gama` | técnica | siempre en la rama | — | media/alta: CPU media/alta |
| 15 | `ram_min` | técnica | siempre en la rama | presupuesto 1–2: sin 64 GB | 16: RAM media · 32/64: RAM alta |
| 16 | `portabilidad` | básica | siempre en la rama | — | a diario: portabilidad alta y batería media |
| 17 | `peso_max` | técnica | siempre en la rama | — | ≤ 2 kg: portabilidad media · ≤ 1.5 kg: alta |
| 18 | `bateria` | básica | siempre en la rama | — | 4: batería media · 5: alta |
| 19 | `horas_bateria` | técnica | siempre en la rama | — | 7–10 h: batería media · ≥ 11 h: alta |
| 20 | `gpu` | técnica | uso ≠ gaming | 11 h + 1.5 kg: sin `potente` | dedicada: GPU media · potente: GPU alta |
| 21 | `ia_local` | técnica | siempre en la rama | 11 h + 1.5 kg: sin `pesada` | ligera: RAM media · pesada: GPU y RAM alta |
| 22 | `almacenamiento` | todos | siempre | presupuesto 1–2: sin 2 TB | 512 GB: media · 1 TB / 2 TB: alta |
| 23 | `anios_uso` | todos | etapa ≠ escolar (→ 2) | — | más de 5 años: RAM media |
| 24 | `clases_virtuales` | todos | etapa ∈ {escolar, universitario} | — | diarias: batería media |
| 25 | `uso_compartido` | básica | etapa ≠ escolar | — | sí: almacenamiento medio |
| 26 | `pantalla` | todos | etapa ≠ escolar (→ indiferente) | — | filtro duro de tamaño |
| 27 | `calidad_pantalla` | todos | etapa ≠ escolar | — | buena: pantalla media · premium (OLED): pantalla alta |
| 28 | `so` | todos | siempre | gaming: sin macOS · nivel 1: sin Linux | filtro duro de SO (Linux incluye equipos FreeDOS) |
| 29 | `marcas_excluidas` | todos | SO ≠ macOS y ≥ 2 marcas compatibles | Windows/Linux: sin Apple | filtro duro de marca |

Alertas: presupuesto bajo + tarea pesada; ligera + 11 h (ultrabooks); streaming frecuente con presupuesto bajo; edición 4K con presupuesto bajo; IA pesada con límite de peso; simulación con presupuesto bajo.

---

## 3. Recorridos comparados

> Nota: estos recorridos se registraron con el catálogo anterior (22 laptops) y el árbol de 19 preguntas. Con el árbol actual Luis responde 9 preguntas (se agrega «Clases virtuales») y Rosa 18 con Windows y 17 con macOS (se agregan «Desarrollo», «IA local», «Calidad de imagen» y «Clases virtuales»); las recomendaciones cambian con el catálogo nuevo. Ver `python evaluacion.py`.

Recorridos reales. Se obtuvieron en Chrome con el wizard en ejecución y se confirmaron con `python evaluacion.py`.

| Paso | Luis, 10 años (escolar) | Rosa, 21 años, Ing. de Sistemas + Windows | Rosa, 21 años, Ing. de Sistemas + macOS |
|---|---|---|---|
| Pantalla inicial | nombre + edad → etapa **escolar**, tono básico | nombre + edad → etapa **universitario**, tono técnico | igual |
| 1 | **Uso** «Tareas del colegio» (sin «Ingeniería») → rama **básica** | **Uso** «Programación» → rama **técnica** | igual |
| 2 | **Presupuesto** solo 3 opciones (< S/2000 … S/5000) | **Presupuesto** 5 opciones → S/5000–7000 | → Más de S/7000 |
| 3 | — (prioridad = valor) | **Prioridad** máximo rendimiento | igual |
| 4 | **Programas**: «¿Usarás programas pesados o solo navegador, Word y videos?» | **VMs y contenedores** ocasional | igual |
| 5 | **Movilidad**: «¿La llevarás en la mochila todos los días?» | **Procesador** Core i5 · Ryzen 5 · Apple M | igual |
| 6 | **Batería** 1–5 | **RAM** 16 GB | igual |
| 7 | **Almacenamiento**: «Poco, uso la nube» | **Peso máximo** hasta 2 kg | igual |
| 8 | **Sistema** (sin Linux) | **Autonomía** 7 a 10 h | igual |
| 9 | **Marcas** (opcional) | **Gráfica** integrada | igual |
| 10–12 | — | **Almacenamiento**, **Duración**, **Pantalla** | igual |
| 13 | — | **Sistema** Windows | **Sistema** macOS → se salta Marcas |
| 14 | — | **Marcas** (Apple no aparece) | — |
| **Preguntas** | **8** | **14** | **13** |
| Progreso al inicio | «Pregunta 1 de 8» | «Pregunta 1 de 13» → «de 14» al elegir Programación | igual → «de 13» al elegir macOS |

### Payload generado

```jsonc
// Luis (10 años, presupuesto < S/2000)
{ "filtros_duros": { "sistemas": ["MACOS", "WINDOWS"], "marcas": ["ASUS","Acer","Apple","Dell","HP","Lenovo","MSI"],
                     "presupuesto_maximo": 2000 },
  "pesos": { "costo": 0.28, "jornada": 0.39, "especificaciones": 0.33 } }

// Rosa + Windows (S/5000–7000)
{ "filtros_duros": { "sistemas": ["WINDOWS"], "marcas": ["ASUS","Acer","Dell","HP","Lenovo","MSI"],
                     "presupuesto_maximo": 7000 },
  "pesos": { "costo": 0.09, "jornada": 0.23, "especificaciones": 0.68 } }

// Rosa + macOS (sin tope)
{ "filtros_duros": { "sistemas": ["MACOS"], "marcas": ["Apple"], "presupuesto_maximo": null },
  "pesos": { "costo": 0.09, "jornada": 0.23, "especificaciones": 0.68 } }
```

### Recomendaciones

| Rol | Luis | Rosa + Windows | Rosa + macOS |
|---|---|---|---|
| Mejor match global | ASUS Vivobook Go 14 · S/1599 | ASUS Zenbook 14 OLED · S/4299 · 91 | MacBook Pro 14 M4 Pro · S/9499 · 80 |
| Opción económica | *(la misma)* | Acer Aspire 5 A515 · S/2499 | MacBook Air 15 M3 · S/5999 |
| Para tu jornada | *(la misma)* | Lenovo ThinkPad E14 Gen 5 · S/3699 | *(la Pro 14)* |
| Más potente | *(la misma)* | HP Pavilion Plus 14 OLED · S/3499 | *(la Pro 14)* |

Con presupuesto < S/2000 y la exigencia de llevarla a diario (portabilidad alta, batería media), solo una laptop del catálogo es apta, así que cubre los 4 roles. Con macOS solo hay 2 Mac aptos: una tarjeta cubre 3 roles y la otra, el de costo.
