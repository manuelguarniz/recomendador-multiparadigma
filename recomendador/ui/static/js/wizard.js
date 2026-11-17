// Muestra el cuestionario paso a paso. Sin JavaScript, todas las preguntas se ven juntas.
(function () {
  const form = document.querySelector(".wizard");
  if (!form) return;
  const pasos = [...form.querySelectorAll("[data-paso]")];
  const indicadores = [...form.querySelectorAll("[data-paso-indicador]")];
  const atras = form.querySelector('[data-accion="atras"]');
  const siguiente = form.querySelector('[data-accion="siguiente"]');
  const enviar = form.querySelector('[data-accion="enviar"]');
  let actual = 0;

  // Si el servidor devolvió errores, abrir el primer paso que los tenga
  const conError = form.querySelector(".con-error");
  if (conError) actual = pasos.indexOf(conError.closest("[data-paso]"));

  form.classList.add("activo");

  function mostrar(i) {
    actual = Math.max(0, Math.min(i, pasos.length - 1));
    pasos.forEach((p, n) => (p.hidden = n !== actual));
    indicadores.forEach((li, n) => {
      li.classList.toggle("hecho", n < actual);
      li.toggleAttribute("aria-current", n === actual);
    });
    atras.hidden = actual === 0;
    siguiente.hidden = actual === pasos.length - 1;
    enviar.hidden = actual !== pasos.length - 1;
  }

  atras.addEventListener("click", () => mostrar(actual - 1));
  siguiente.addEventListener("click", () => {
    mostrar(actual + 1);
    pasos[actual].querySelector("h2").focus({ preventScroll: true });
    window.scrollTo({ top: 0 });
  });
  pasos.forEach((p) => p.querySelector("h2").setAttribute("tabindex", "-1"));
  mostrar(actual);
})();
