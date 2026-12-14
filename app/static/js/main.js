/* JavaScript global de Control de Gastos */
(function () {
  "use strict";

  var raiz = document.documentElement;

  function guardar(clave, valor) {
    try { localStorage.setItem(clave, valor); } catch (e) { /* sin almacenamiento */ }
  }
  function leer(clave) {
    try { return localStorage.getItem(clave); } catch (e) { return null; }
  }

  /* ---------- 1. Accesibilidad: tema y tamaño de letra ---------- */
  function marcar(atributo, valor) {
    document.querySelectorAll("[" + atributo + "]").forEach(function (boton) {
      boton.setAttribute("aria-pressed", boton.getAttribute(atributo) === valor ? "true" : "false");
    });
  }

  function aplicarTema(valor) {
    if (valor === "auto") { delete raiz.dataset.tema; } else { raiz.dataset.tema = valor; }
    marcar("data-set-tema", valor);
    window.dispatchEvent(new Event("tema-cambiado"));
  }
  function aplicarTexto(valor) {
    if (valor === "normal") { delete raiz.dataset.texto; } else { raiz.dataset.texto = valor; }
    marcar("data-set-texto", valor);
  }

  marcar("data-set-tema", leer("tema") || "auto");
  marcar("data-set-texto", leer("texto") || "normal");

  document.addEventListener("click", function (e) {
    var tema = e.target.closest("[data-set-tema]");
    if (tema) {
      var t = tema.getAttribute("data-set-tema");
      if (t === "auto") { try { localStorage.removeItem("tema"); } catch (x) {} } else { guardar("tema", t); }
      aplicarTema(t);
      return;
    }
    var texto = e.target.closest("[data-set-texto]");
    if (texto) {
      var s = texto.getAttribute("data-set-texto");
      if (s === "normal") { try { localStorage.removeItem("texto"); } catch (x) {} } else { guardar("texto", s); }
      aplicarTexto(s);
    }
  });

  // Cerrar el menú de accesibilidad con Escape o al hacer clic fuera
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      var abierto = document.querySelector(".acc[open]");
      if (abierto) { abierto.removeAttribute("open"); abierto.querySelector("summary").focus(); }
    }
  });
  document.addEventListener("click", function (e) {
    var abierto = document.querySelector(".acc[open]");
    if (abierto && !abierto.contains(e.target)) { abierto.removeAttribute("open"); }
  });

  /* ---------- 2. Confirmación antes de eliminar ---------- */
  document.addEventListener("submit", function (e) {
    var mensaje = e.target.getAttribute && e.target.getAttribute("data-confirmar");
    if (mensaje && !window.confirm(mensaje)) { e.preventDefault(); }
  });

  /* ---------- 3. Mostrar u ocultar contraseñas ---------- */
  document.addEventListener("DOMContentLoaded", function () {
    // Lleva el foco al primer campo con error para que se anuncie y sea visible
    var primerError = document.querySelector(
      ".campo-error input, .campo-error select, .campo-error textarea"
    );
    if (primerError) {
      primerError.focus({ preventScroll: true });
      primerError.scrollIntoView({ block: "center" });
      primerError.focus({ preventScroll: true });
    }

    document.querySelectorAll("[data-toggle-clave]").forEach(function (boton) {
      var input = document.getElementById(boton.getAttribute("data-toggle-clave"));
      if (!input) { return; }
      boton.addEventListener("click", function () {
        var mostrar = input.type === "password";
        input.type = mostrar ? "text" : "password";
        boton.setAttribute("aria-pressed", String(mostrar));
        boton.setAttribute("aria-label", mostrar ? "Ocultar contraseña" : "Mostrar contraseña");
        boton.textContent = mostrar ? "Ocultar" : "Mostrar";
      });
    });

    /* ---------- 4. Impresión de reportes ---------- */
    document.querySelectorAll("[data-imprimir]").forEach(function (boton) {
      boton.addEventListener("click", function () { window.print(); });
    });
  });

  /* ---------- 5. Avisos del navegador para las metas de ahorro ----------
     Funcionan mientras la aplicación esté abierta en una pestaña del navegador. */
  var botonesAvisos = document.querySelectorAll("[data-activar-avisos]");
  var autenticado = document.body.getAttribute("data-autenticado") === "si";

  function revisarRecordatorios() {
    if (!autenticado || !("Notification" in window) || Notification.permission !== "granted") { return; }
    fetch("/api/recordatorios", { credentials: "same-origin", headers: { Accept: "application/json" } })
      .then(function (r) {
        var tipo = r.headers.get("content-type") || "";
        return r.ok && tipo.indexOf("json") !== -1 ? r.json() : null;
      })
      .then(function (datos) {
        if (!datos) { return; }
        datos.recordatorios.forEach(function (rec) {
          var clave = "aviso:" + rec.id + ":" + datos.fecha;   // un aviso por meta y por día
          if (leer(clave)) { return; }
          guardar(clave, "1");
          new Notification(rec.titulo, { body: rec.mensaje, tag: "meta-" + rec.id });
        });
      })
      .catch(function () { /* sin conexión: se intenta de nuevo luego */ });
  }

  if ("Notification" in window) {
    if (Notification.permission === "default") {
      botonesAvisos.forEach(function (b) { b.hidden = false; });
    }
    botonesAvisos.forEach(function (b) {
      b.addEventListener("click", function () {
        Notification.requestPermission().then(function (permiso) {
          botonesAvisos.forEach(function (x) { x.hidden = true; });
          if (permiso === "granted") { revisarRecordatorios(); }
        });
      });
    });
    revisarRecordatorios();
    setInterval(revisarRecordatorios, 10 * 60 * 1000);
  }

  /* ---------- 6. Previsión en el formulario de metas ---------- */
  var prevision = document.querySelector("[data-prevision]");
  if (prevision) {
    var objetivo = document.getElementById("valor_objetivo");
    var cuota = document.getElementById("valor_cuota");
    var frecuencia = document.getElementById("frecuencia");
    if (objetivo && cuota && frecuencia) {
      var pesos = new Intl.NumberFormat("es-CO", { style: "currency", currency: "COP", maximumFractionDigits: 0 });
      var diasPorCuota = { diaria: 1, semanal: 7, mensual: 30.44 };
      var unidad = { diaria: "día", semanal: "semana", mensual: "mes" };

      var calcular = function () {
        var o = parseFloat(objetivo.value), c = parseFloat(cuota.value);
        if (!(o > 0) || !(c > 0)) { prevision.textContent = ""; return; }
        if (c > o) { prevision.textContent = "La cuota no puede ser mayor que el valor de la meta."; return; }
        var n = Math.ceil(o / c);
        var dias = n * diasPorCuota[frecuencia.value];
        var tiempo;
        if (dias >= 365) { tiempo = (dias / 365).toFixed(1).replace(".", ",") + " años"; }
        else if (dias >= 60) { tiempo = Math.round(dias / 30.44) + " meses"; }
        else { tiempo = Math.round(dias) + " días"; }
        var plural = n === 1 ? unidad[frecuencia.value] : (frecuencia.value === "mensual" ? "meses" : unidad[frecuencia.value] + "s");
        if (frecuencia.value === "diaria" && n !== 1) { plural = "días"; }
        prevision.textContent = "Con esto necesitas " + n.toLocaleString("es-CO") + " cuotas de " + pesos.format(c) +
          " (una por " + unidad[frecuencia.value] + "), unos " + tiempo + " en total, si no te saltas ninguna.";
      };
      [objetivo, cuota, frecuencia].forEach(function (campo) {
        campo.addEventListener("input", calcular);
        campo.addEventListener("change", calcular);
      });
      calcular();
    }
  }
})();
