// =============================================================================
// pestanas.js — las pestañas de la columna izquierda (Recorrido, Viaje, Alcance).
//
// Sigue el patrón accesible de "pestañas" de WAI-ARIA (la guía del W3C para que
// los lectores de pantalla entiendan los controles):
//   - cada botón tiene role="tab" y aria-controls con el id de su panel;
//   - cada panel tiene role="tabpanel"; solo se ve el de la pestaña elegida;
//   - aria-selected dice cuál está elegida;
//   - con el teclado, Tab entra a la pestaña elegida y las flechas ← → cambian
//     de pestaña (por eso las otras llevan tabindex="-1").
// No sabe nada del simulador: solo muestra y oculta paneles.
// =============================================================================

export function crearPestanas(contenedor, alCambiar = () => {}) {
    const pestanas = [...contenedor.querySelectorAll('[role="tab"]')];

    function elegir(pestana, conFoco) {
        pestanas.forEach((otra) => {
            const activa = otra === pestana;
            otra.setAttribute("aria-selected", String(activa));
            otra.tabIndex = activa ? 0 : -1;
            document.getElementById(otra.getAttribute("aria-controls")).hidden = !activa;
        });
        if (conFoco) pestana.focus();
        alCambiar(pestana.getAttribute("aria-controls"));
    }

    pestanas.forEach((pestana, i) => {
        pestana.addEventListener("click", () => elegir(pestana, false));
        pestana.addEventListener("keydown", (evento) => {
            if (evento.key !== "ArrowRight" && evento.key !== "ArrowLeft") return;
            evento.preventDefault();
            const paso = evento.key === "ArrowRight" ? 1 : -1;
            // % (módulo) hace que después de la última se vuelva a la primera
            elegir(pestanas[(i + paso + pestanas.length) % pestanas.length], true);
        });
    });

    // Para elegir una pestaña desde otro módulo, por el id de su panel
    return {
        elegir: (idPanel) => {
            const pestana = pestanas.find((p) => p.getAttribute("aria-controls") === idPanel);
            if (pestana) elegir(pestana, false);
        },
    };
}
