# Wizard adaptativo: árbol de preguntas, poda y payload

El cuestionario de JM Laptops funciona como un **árbol de decisión con poda**. Las preguntas, sus condiciones, sus reglas de poda y su efecto en el motor no están escritos en el código: viven en [`recomendador/data/preguntas.json`](../recomendador/data/preguntas.json). Ese archivo lo leen dos evaluadores:

- **Navegador** ([`wizard.js`](../recomendador/ui/static/js/wizard.js)): muestra una pregunta por pantalla, calcula el timeline y el progreso, y oculta las opciones podadas.
- **Servidor** ([`logic_rules/wizard.py`](../recomendador/logic_rules/wizard.py)): convierte cada condición en metas de **kanren** y vuelve a recorrer el árbol al recibir el formulario. Una respuesta podada o de una pregunta que no correspondía se rechaza o se ignora, aunque alguien manipule el formulario.

Este documento cubre lo que planteó el equipo para el wizard: las 4 reglas, el esquema del árbol y la comparación de recorridos.

---

## 1. Cómo se cumplen las 4 reglas

| Regla propuesta | Implementación | Diferencias con la propuesta |
|---|---|---|
| **1. Calibración inicial** (edad/etapa + propósito definen el tono y la profundidad) | Una pantalla previa pide **nombre y edad**. La edad se convierte en `etapa` (6–14 escolar, 15–24 universitario, 25–59 profesional, 60–100 adulto mayor). La primera pregunta es `uso`. Con `etapa` y `uso` se deduce la **rama**: `tecnico` si el uso es programación, diseño, gaming o ingeniería y la etapa no es escolar; si no, `basico`. Cada pregunta y cada opción tienen un texto básico (sin jerga) y uno técnico. | No hay financiamiento ni cuotas en el catálogo, así que no hay nada que deshabilitar. Para la etapa escolar se podan los presupuestos de 4 y 5 («montos realistas al contado») y la prioridad pasa a «valor» por defecto. |
| **2. Coherencia y poda** | `reglas_poda` por pregunta: **macOS → se salta Marcas** (solo Apple ofrece macOS); **Windows o Linux → Apple sale de las opciones de marca**. Además, las marcas se calculan desde el catálogo con kanren (`marca_compatible(M) :- laptop(_, M, S), so_valido(S)`): si queda una sola marca, la pregunta se salta (hoy Linux → solo Lenovo). **Presupuesto bajo + tarea pesada →** alerta amigable, y el motor nunca devuelve 0 resultados mientras exista alguna laptop con el SO y las marcas válidas (modos flexible y alternativas). **11 h de batería + 1.5 kg o menos →** se poda la GPU potente (RTX xx70/xx80) y se muestra una alerta que orienta a ultrabooks. Otras podas: escolar sin «Ingeniería»; gaming sin macOS; nivel técnico básico sin Linux. | Las marcas se **excluyen**, no se eligen como preferidas: así el usuario no cierra el catálogo por accidente (RN-02). Los umbrales son 11 h y 1.5 kg (no 10 h y 1.4 kg) para coincidir con la discretización existente (batería alta ≥ 11 h, portabilidad alta ≤ 1.5 kg). No hay equipos reacondicionados, así que la alerta habla de «opciones de entrada». |
| **3. Progreso dinámico** | `Progreso = respondidas / (respondidas + restantes estimadas en la rama actual)`. Las restantes se recalculan en cada cambio con las mismas reglas de activación. Mientras no se conoce la rama (antes de responder «Uso») se estima con el tono que da la edad; un campo sin responder se trata como «aún posible» si la condición es de exclusión (`no_en`). El porcentaje nunca baja al avanzar: solo baja si la persona vuelve atrás. Sobre la barra hay un **timeline** con una etiqueta por pregunta activa (✓ respondida, actual o pendiente) y se puede saltar a las ya respondidas. | — |
| **4. Payload y 4 recomendaciones** | `PerfilBusqueda` = filtros duros (sistemas permitidos, marcas permitidas, presupuesto máximo) + 3 pesos blandos que suman 1 (`costo` = precio; `jornada` = batería + portabilidad; `especificaciones` = CPU + GPU + RAM + almacenamiento + pantalla). El motor devuelve 4 **roles**: mejor match global, opción económica, para tu jornada y más potente. | Si hay menos de 4 laptops distintas en la selección, una misma laptop puede cubrir varios roles: se muestran menos tarjetas, pero siempre se cubren los 4 roles. |

---

## 2. Esquema del árbol (`preguntas.json`)

```jsonc
{
  "version": 1,
  "derivados": {
    "etapa": {
      "desde": "edad",
      "rangos": [{ "desde": 6, "hasta": 14, "etapa": "escolar" }, …],
      "exige": { "adulto_mayor": [["pantalla", "media"]] }      // hechos preferencia_exige(etapa, …)
    },
    "rama": {
      "tecnico_si": [                                          // condición (AND de cláusulas)
        { "campo": "uso",   "en":    ["programacion", "diseno", "gaming", "ingenieria"] },
        { "campo": "etapa", "no_en": ["escolar"] }
      ],
      "si_no": "basico"
    }
  },
  "preguntas": [ /* en orden; ver tabla */ ],
  "alertas":   [ { "id", "despues_de", "si": [cláusulas], "mensaje" } ]
}
```

### Campos de una pregunta

| Campo | Tipo | Obligatorio | Significado |
|---|---|---|---|
| `id` | texto | sí | Nombre del campo en el formulario y en los hechos `responde(id, valor)` |
| `etiqueta` | texto | sí | Nombre corto que aparece en el timeline |
| `nivel_perfil` | `todos` \| `basico` \| `tecnico` | no (`todos`) | Rama en la que se pregunta. Agrega a la condición la cláusula `rama ∈ {nivel}` |
| `tipo` | `unica` \| `escala` \| `multiple` | no (`unica`) | Botones de opción, escala 1–5 o casillas |
| `tipo_valor` | `entero` \| `texto` | no (`texto`) | Cómo se convierte la respuesta |
| `texto` | texto o `{basico, tecnico}` | sí | Enunciado en cada tono |
| `condicion_activacion` | lista de cláusulas | no | La pregunta se muestra si se cumplen todas |
| `reglas_poda` | lista de `{si, quitar, motivo}` | no | Si se cumple `si`, las opciones de `quitar` desaparecen |
| `valor_por_defecto` | valor, o lista de `{si, valor}` | sí, si la pregunta puede saltarse | Valor que toma si se salta. Con una lista se usa el primero cuyo `si` se cumple |
| `opciones` | lista de opciones | sí, salvo `opciones_desde` | Ver tabla siguiente |
| `opciones_desde` | `catalogo.marcas` | no | Las opciones salen del catálogo (marcas compatibles con el SO) |
| `omitir_si_menos_de` | entero | no (0) | Se salta si después de podar quedan menos opciones |
| `obligatoria` | booleano | no (`true`) | Si es `false`, se puede dejar en blanco |
| `extremos` | `[texto, texto]` | no | Rótulos de los extremos de una escala |

**Cláusula:** `{ "campo": "...", "en": [valores] }` o `{ "campo": "...", "no_en": [valores] }`, nunca ambas. Una condición es una lista de cláusulas que deben cumplirse todas. Solo puede referirse a `edad`, `etapa`, `rama` o a preguntas **anteriores**.

### Campos de una opción

| Campo | Significado |
|---|---|
| `valor` | Lo que se envía y se guarda |
| `texto` | Texto o `{basico, tecnico}` |
| `exige` | Lista de `[atributo, nivel]`: requisito mínimo **duro**. Se carga en kanren como `preferencia_exige(pregunta, valor, atributo, nivel)` |
| `impacto_en_pesos` | Objeto `{criterio: delta}`: ajuste **blando** de los pesos del ranking (criterios: cpu, gpu, ram, almacenamiento, bateria, portabilidad, pantalla, precio) |

### Validaciones al cargar

[`preguntas_json.py`](../recomendador/data/preguntas_json.py) rechaza el árbol con `ErrorPreguntas` si: hay ids repetidos; una condición usa un campo que todavía no está respondido ni derivado; una pregunta que puede saltarse no tiene valor por defecto; una regla de poda quita valores que no existen; una exigencia usa un atributo o nivel desconocido; un impacto apunta a un criterio desconocido; o una alerta apunta a una pregunta inexistente.

### Árbol actual

| # | id | Rama | Se muestra si… | Poda | Efecto (exige / impacto) |
|---|---|---|---|---|---|
| 1 | `uso` | todos | siempre | escolar: sin `ingenieria` | define el perfil principal y la rama |
| 2 | `presupuesto` | todos | siempre | escolar: sin 4 y 5 | filtro duro de precio |
| 3 | `prioridad` | todos | etapa ≠ escolar (escolar → `valor`) | — | rendimiento: cpu/gpu +.05, precio −.05 · valor: precio +.10 |
| 4 | `nivel_tecnico` | básica | etapa ≠ escolar (escolar → 1; técnica → 2) | — | SO sugerido; 3 → perfil secundario PROGRAMADOR |
| 5 | `juegos` | todos | uso = gaming (si no → 0) | — | exigentes: GPU alta, gpu +.10 |
| 6 | `carga` | básica | uso ≠ gaming | — | media: CPU media · pesada: CPU y RAM media |
| 7 | `virtualizacion` | técnica | uso ∈ {programación, ingeniería} | — | ocasional: RAM media · intensivo: RAM alta, CPU media |
| 8 | `cpu_gama` | técnica | siempre en la rama | — | media/alta: CPU media/alta |
| 9 | `ram_min` | técnica | siempre en la rama | — | 16: RAM media · 32: RAM alta |
| 10 | `portabilidad` | básica | siempre en la rama | — | a diario: portabilidad alta y batería media |
| 11 | `peso_max` | técnica | siempre en la rama | — | ≤ 2 kg: portabilidad media · ≤ 1.5 kg: alta |
| 12 | `bateria` | básica | siempre en la rama | — | 4: batería media · 5: alta |
| 13 | `horas_bateria` | técnica | siempre en la rama | — | 7–10 h: batería media · ≥ 11 h: alta |
| 14 | `gpu` | técnica | uso ≠ gaming | 11 h + 1.5 kg: sin `potente` | dedicada: GPU media · potente: GPU alta |
| 15 | `almacenamiento` | todos | siempre | — | 512 GB: media · 1 TB: alta |
| 16 | `anios_uso` | todos | etapa ≠ escolar (→ 2) | — | más de 5 años: RAM media |
| 17 | `pantalla` | todos | etapa ≠ escolar (→ indiferente) | — | filtro duro de tamaño |
| 18 | `so` | todos | siempre | gaming: sin macOS · nivel 1: sin Linux | filtro duro de SO |
| 19 | `marcas_excluidas` | todos | SO ≠ macOS y ≥ 2 marcas compatibles | Windows/Linux: sin Apple | filtro duro de marca |

---

## 3. Recorridos comparados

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
