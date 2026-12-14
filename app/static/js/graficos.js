/* Gráficas del panel. Si Chart.js no carga (sin internet), las tablas siguen disponibles. */
(function () {
  "use strict";

  var nodo = document.getElementById("panel-datos");
  if (!nodo) { return; }

  var datos;
  try { datos = JSON.parse(nodo.textContent); } catch (e) { return; }

  var graficos = {};

  function variable(nombre) {
    return getComputedStyle(document.documentElement).getPropertyValue(nombre).trim();
  }
  function pesos(n) {
    return "$ " + Math.round(Number(n) || 0).toLocaleString("es-CO");
  }
  function crearLienzo(contenedor, etiqueta) {
    contenedor.innerHTML = "";
    var lienzo = document.createElement("canvas");
    lienzo.setAttribute("role", "img");
    lienzo.setAttribute("aria-label", etiqueta);
    contenedor.appendChild(lienzo);
    return lienzo;
  }

  function mostrarRespaldo() {
    document.querySelectorAll("[data-grafico]").forEach(function (caja) {
      if (caja.querySelector(".chart-vacio")) { return; }
      var aviso = document.createElement("p");
      aviso.className = "chart-vacio";
      aviso.textContent =
        "No se pudo cargar la gráfica. Puedes revisar los mismos datos en la tabla de abajo.";
      caja.appendChild(aviso);
    });
  }

  function dibujar() {
    Object.keys(graficos).forEach(function (clave) {
      if (graficos[clave]) { graficos[clave].destroy(); }
    });
    graficos = {};

    if (typeof Chart === "undefined") {
      mostrarRespaldo();
      return;
    }

    var sinAnimacion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    Chart.defaults.font.family = variable("--fuente-texto") || "system-ui, sans-serif";
    Chart.defaults.font.size = 13;
    Chart.defaults.color = variable("--texto");
    Chart.defaults.borderColor = variable("--linea");
    if (sinAnimacion) { Chart.defaults.animation = false; }

    /* Gastos del mes por categoría */
    var cajaGastos = document.querySelector('[data-grafico="gastos-mes"]');
    var filasGastos = datos.gastos_mes || [];
    if (cajaGastos && filasGastos.length) {
      var lienzoGastos = crearLienzo(
        cajaGastos,
        "Gráfico de dona con los gastos de este mes por categoría."
      );
      var paleta = ["#0f6b5c", "#c2562b", "#2f6db5", "#b08900", "#7a4eab", "#d1477a", "#4c8b2b", "#6b7c85"];
      graficos.gastos = new Chart(lienzoGastos, {
        type: "doughnut",
        data: {
          labels: filasGastos.map(function (f) { return f.categoria; }),
          datasets: [{
            data: filasGastos.map(function (f) { return f.total; }),
            backgroundColor: filasGastos.map(function (_, i) { return paleta[i % paleta.length]; }),
            borderColor: variable("--superficie"),
            borderWidth: 2
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          cutout: "58%",
          plugins: {
            legend: { position: window.innerWidth > 620 ? "right" : "bottom", labels: { boxWidth: 14 } },
            tooltip: {
              callbacks: {
                label: function (c) {
                  var pct = filasGastos[c.dataIndex].porcentaje;
                  return c.label + ": " + pesos(c.parsed) + " (" + pct.toLocaleString("es-CO") + "%)";
                }
              }
            }
          }
        }
      });
    }

    /* Ingresos vs gastos de los últimos 6 meses */
    var cajaSerie = document.querySelector('[data-grafico="flujo-6m"]');
    var serie = datos.serie_6_meses || [];
    if (cajaSerie && serie.length) {
      var lienzoSerie = crearLienzo(
        cajaSerie,
        "Gráfico de barras con ingresos y gastos de los últimos seis meses."
      );
      graficos.serie = new Chart(lienzoSerie, {
        type: "bar",
        data: {
          labels: serie.map(function (f) { return f.etiqueta; }),
          datasets: [
            { label: "Ingresos", data: serie.map(function (f) { return f.ingresos; }), backgroundColor: variable("--ingreso"), borderRadius: 4 },
            { label: "Gastos", data: serie.map(function (f) { return f.gastos; }), backgroundColor: variable("--gasto"), borderRadius: 4 }
          ]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          interaction: { mode: "index", intersect: false },
          plugins: {
            legend: { position: "bottom" },
            tooltip: { callbacks: { label: function (c) { return c.dataset.label + ": " + pesos(c.parsed.y); } } }
          },
          scales: {
            y: { beginAtZero: true, ticks: { callback: function (v) { return pesos(v); } } },
            x: { grid: { display: false } }
          }
        }
      });
    }
  }

  function iniciar() {
    dibujar();
    window.addEventListener("tema-cambiado", function () {
      window.setTimeout(dibujar, 0);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
