// Wizard adaptativo: una pregunta por pantalla, timeline y progreso dinámico.
// Evalúa las MISMAS condiciones del árbol (data/preguntas/*.csv) que el servidor
// resuelve con kanren; el servidor vuelve a validar todo al enviar.
(function () {
  const form = document.querySelector(".wizard");
  const fuente = document.getElementById("wizard-datos");
  if (!form || !fuente) return;

  const datos = JSON.parse(fuente.textContent);
  const preguntas = datos.preguntas;
  const porId = new Map(preguntas.map((p) => [p.id, p]));
  const pantallas = new Map([...form.querySelectorAll("[data-pregunta]")].map((f) => [f.dataset.pregunta, f]));

  const progreso = document.querySelector("[data-progreso]");
  const barra = progreso.querySelector("progress");
  const textoProgreso = progreso.querySelector("[data-progreso-texto]");
  const porcentaje = progreso.querySelector("[data-progreso-porcentaje]");
  const timeline = progreso.querySelector("[data-timeline]");
  const alerta = document.querySelector("[data-alerta]");
  const atras = form.querySelector('[data-accion="atras"]');
  const siguiente = form.querySelector('[data-accion="siguiente"]');
  const enviar = form.querySelector('[data-accion="enviar"]');

  let actual = null;          // id de la pregunta en pantalla
  let ultimoPorcentaje = 0;
  let ultimoPuntero = 0;

  const texto = (v) => String(v);

  // ---------------------------------------------------------------- reglas
  // Si el campo aún no tiene respuesta (solo pasa al estimar preguntas futuras):
  // "∈ valores" todavía no se cumple; "∉ valores" todavía es posible.
  function satisface(clausulas, r) {
    return clausulas.every((c) => {
      if (!(c.campo in r)) return c.en.length === 0;
      const v = texto(r[c.campo]);
      return c.en.length ? c.en.map(texto).includes(v) : !c.no_en.map(texto).includes(v);
    });
  }

  function defecto(p, r) {
    const d = p.valor_por_defecto.find((x) => satisface(x.si, r));
    return d ? d.valor : null;
  }

  function leer(p) {
    const f = pantallas.get(p.id);
    if (p.tipo === "multiple") return [...f.querySelectorAll("input:checked")].map((i) => i.value);
    return f.querySelector("input:checked")?.value ?? null;
  }

  function opcionesBase(p, r) {
    if (p.opciones_desde === "catalogo.marcas") {
      // Mientras no se elija el SO se estima con "indiferente" para no subestimar el total.
      const so = r.so ?? "indiferente";
      return [...(datos.mapaMarcas[`${so}|${r.nivel_tecnico ?? 1}`] || [])];
    }
    return p.opciones.map((o) => texto(o.valor));
  }

  // Recorre el árbol en orden, igual que el controlador: rama, activación, poda y defectos.
  function resolver() {
    const r = { edad: datos.base.edad, etapa: datos.base.etapa };
    const activas = [];
    const visibles = {};
    for (const p of preguntas) {
      if (!("rama" in r) && datos.rama.campos.every((c) => c in r)) {
        r.rama = satisface(datos.rama.tecnico_si, r) ? "tecnico" : "basico";
      } else if (!("rama" in r) && p.condicion.some((c) => c.campo === "rama")) {
        r.rama = datos.base.tono;   // estimación provisional: aún no se respondió "uso"
      }
      const quitar = new Set(p.reglas_poda.filter((g) => satisface(g.si, r)).flatMap((g) => g.quitar.map(texto)));
      const opciones = opcionesBase(p, r).filter((v) => !quitar.has(v));
      let activa = satisface(p.condicion, r);
      if (activa && p.omitir_si_menos_de && opciones.length < p.omitir_si_menos_de) activa = false;
      visibles[p.id] = new Set(opciones);

      let valor = null;
      if (activa) {
        activas.push(p.id);
        valor = leer(p);
        if (p.tipo !== "multiple" && valor !== null && !opciones.includes(valor)) valor = null;
      }
      if (valor === null || !activa) valor = defecto(p, r);
      if (p.tipo !== "multiple" && valor !== null && valor !== undefined) r[p.id] = valor;
    }
    return { r, activas, visibles };
  }

  // ---------------------------------------------------------------- vista
  function tono(r) {
    return r.rama || datos.base.tono;
  }

  function respondida(id) {
    const p = porId.get(id);
    return p.tipo === "multiple" || leer(p) !== null;
  }

  function aplicarTono(t) {
    form.querySelectorAll("[data-basico]").forEach((el) => {
      el.textContent = t === "tecnico" ? el.dataset.tecnico : el.dataset.basico;
    });
  }

  function aplicarPoda(id, visibles) {
    pantallas.get(id).querySelectorAll("[data-opcion]").forEach((label) => {
      const visible = visibles.has(label.dataset.opcion);
      label.hidden = !visible;
      const input = label.querySelector("input");
      if (!visible && input.checked) input.checked = false;
    });
  }

  function dibujarTimeline(activas, indice) {
    timeline.replaceChildren(...activas.map((id, n) => {
      const li = document.createElement("li");
      const boton = document.createElement("button");
      boton.type = "button";
      boton.textContent = porId.get(id).etiqueta;
      boton.dataset.ir = id;
      const hecha = n < indice && respondida(id);
      li.className = n === indice ? "actual" : hecha ? "hecho" : "pendiente";
      boton.disabled = !(hecha || n === indice);
      if (n === indice) boton.setAttribute("aria-current", "step");
      li.append(boton);
      return li;
    }));
  }

  // Progreso = respondidas / (respondidas + restantes estimadas en la rama actual)
  function dibujarProgreso(activas, indice, permitirBajar) {
    const respondidas = activas.slice(0, indice).filter(respondida).length;
    const restantes = activas.length - respondidas;
    let valor = Math.round((respondidas / Math.max(respondidas + restantes, 1)) * 100);
    if (!permitirBajar) valor = Math.max(valor, ultimoPorcentaje);
    ultimoPorcentaje = valor;
    barra.value = valor;
    porcentaje.textContent = `${valor} %`;
    textoProgreso.textContent = `Pregunta ${indice + 1} de ${activas.length}`;
  }

  // Una alerta aparece en la pantalla que sigue a la pregunta que la dispara.
  function dibujarAlertas(r, activas, indice) {
    const anterior = activas[indice - 1];
    const mensajes = datos.alertas.filter((a) => a.despues_de === anterior && satisface(a.si, r))
                                  .map((a) => a.mensaje);
    alerta.hidden = mensajes.length === 0;
    alerta.replaceChildren(...mensajes.map((m) => Object.assign(document.createElement("p"), { textContent: m })));
  }

  function mostrar(id, { permitirBajar = false } = {}) {
    const { r, activas, visibles } = resolver();
    actual = activas.includes(id) ? id : activas[Math.min(activas.length - 1, Math.max(0, activas.indexOf(actual)))];
    const indice = activas.indexOf(actual);

    pantallas.forEach((f, pid) => { f.hidden = pid !== actual; });
    aplicarTono(tono(r));
    aplicarPoda(actual, visibles[actual]);

    const fieldset = pantallas.get(actual);
    fieldset.classList.remove("aparece");
    requestAnimationFrame(() => fieldset.classList.add("aparece"));

    dibujarTimeline(activas, indice);
    dibujarProgreso(activas, indice, permitirBajar);
    dibujarAlertas(r, activas, indice);

    const ultima = indice === activas.length - 1;
    atras.hidden = indice === 0;
    siguiente.hidden = ultima;
    enviar.hidden = !ultima;
    const lista = respondida(actual);
    siguiente.disabled = enviar.disabled = !lista;
    siguiente.classList.toggle("listo", lista);
    enviar.classList.toggle("listo", lista);
  }

  function mover(paso) {
    const { activas } = resolver();
    const indice = activas.indexOf(actual);
    const destino = activas[indice + paso];
    if (!destino) return;
    mostrar(destino, { permitirBajar: paso < 0 });
    pantallas.get(destino).querySelector("legend").focus({ preventScroll: true });
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  // ---------------------------------------------------------------- eventos
  form.addEventListener("pointerdown", () => { ultimoPuntero = Date.now(); });
  form.addEventListener("change", (event) => {
    mostrar(actual);
    document.dispatchEvent(new CustomEvent("jm:preferencia", {
      detail: { campo: event.target.name, valor: event.target.value },
    }));
    // Con clic o toque en una opción única se avanza solo; con teclado no.
    const p = porId.get(actual);
    if (p.tipo !== "multiple" && Date.now() - ultimoPuntero < 800 && !siguiente.hidden) {
      setTimeout(() => mover(1), 220);
    }
  });
  atras.addEventListener("click", () => mover(-1));
  siguiente.addEventListener("click", () => { if (respondida(actual)) mover(1); });
  timeline.addEventListener("click", (event) => {
    const id = event.target.closest("[data-ir]")?.dataset.ir;
    if (id) mostrar(id, { permitirBajar: true });
  });
  form.addEventListener("submit", (event) => {
    if (!respondida(actual)) event.preventDefault();
  });

  pantallas.forEach((f) => f.querySelector("legend").setAttribute("tabindex", "-1"));
  form.classList.add("activo");
  progreso.hidden = false;

  const { activas } = resolver();
  const conError = datos.errores.find((id) => activas.includes(id));
  mostrar(conError || activas[0], { permitirBajar: true });
})();
