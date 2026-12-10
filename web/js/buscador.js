// =============================================================================
// buscador.js — campo de texto con sugerencias (autocompletar) para elegir una
// estación de la red. Se usa en el mapa, en la pestaña Alcance y en Viaje.
//
// Las sugerencias las da Python: GET /api/estaciones busca en el AVL de nombres
// las estaciones que EMPIEZAN por lo escrito (sin importar tildes ni mayúsculas).
// El JS solo pregunta, pinta la lista y avisa cuál se eligió.
//
// Sigue el patrón accesible "combobox" de WAI-ARIA:
//   - el campo tiene role="combobox" y aria-expanded (si la lista está abierta);
//   - la lista tiene role="listbox" y cada sugerencia role="option";
//   - aria-activedescendant dice cuál sugerencia está resaltada, para que un
//     lector de pantalla la lea mientras se mueve con las flechas.
// Teclado: ↓ ↑ para moverse, Enter para elegir y Esc para cerrar la lista.
// =============================================================================

import * as api from "./api.js";

const ESPERA_MS = 120;   // se pregunta cuando la persona hace una pausa al escribir

export function crearBuscador(campo, { alElegir, limite = 8 }) {
    const lista = document.createElement("ul");
    lista.className = "sugerencias";
    lista.id = `${campo.id}-sugerencias`;
    lista.setAttribute("role", "listbox");
    lista.hidden = true;
    campo.after(lista);

    campo.setAttribute("role", "combobox");
    campo.setAttribute("aria-autocomplete", "list");
    campo.setAttribute("aria-expanded", "false");
    campo.setAttribute("aria-controls", lista.id);
    campo.autocomplete = "off";
    campo.spellcheck = false;

    let opciones = [];      // las sugerencias que se ven: [{ id, nombre }]
    let activa = -1;        // posición de la resaltada (-1 = ninguna)
    let pedido = 0;         // número de la última pregunta enviada
    let temporizador = null;

    async function sugerir() {
        const texto = campo.value.trim();
        pedido += 1;
        const numero = pedido;
        if (texto === "") {
            cerrar();
            return;
        }
        try {
            const encontradas = await api.buscarEstaciones(texto, limite);
            // Si mientras tanto se escribió otra cosa, esta respuesta ya no sirve
            if (numero !== pedido) return;
            opciones = encontradas;
            activa = encontradas.length > 0 ? 0 : -1;
            pintar("Ninguna estación empieza así. Prueba con el comienzo del nombre.");
        } catch {
            if (numero !== pedido) return;
            opciones = [];
            activa = -1;
            pintar("No se pudo consultar la API.");
        }
    }

    function pintar(textoVacio) {
        lista.replaceChildren();
        if (opciones.length === 0) {
            const vacio = document.createElement("li");
            vacio.className = "sugerencias__vacio";
            vacio.textContent = textoVacio;
            lista.append(vacio);
        }
        opciones.forEach((estacion, i) => {
            const opcion = document.createElement("li");
            opcion.id = `${lista.id}-${i}`;
            opcion.setAttribute("role", "option");
            opcion.setAttribute("aria-selected", String(i === activa));
            opcion.textContent = estacion.nombre;
            // mousedown (y no click): así el campo no pierde el foco antes de elegir
            opcion.addEventListener("mousedown", (evento) => {
                evento.preventDefault();
                elegir(i);
            });
            lista.append(opcion);
        });
        lista.hidden = false;
        campo.setAttribute("aria-expanded", "true");
        if (activa >= 0) campo.setAttribute("aria-activedescendant", `${lista.id}-${activa}`);
        else campo.removeAttribute("aria-activedescendant");
    }

    function resaltar(nueva) {
        activa = nueva;
        [...lista.querySelectorAll('[role="option"]')].forEach((opcion, i) => {
            opcion.setAttribute("aria-selected", String(i === activa));
            if (i === activa) opcion.scrollIntoView({ block: "nearest" });
        });
        campo.setAttribute("aria-activedescendant", `${lista.id}-${activa}`);
    }

    function elegir(i) {
        const estacion = opciones[i];
        campo.value = estacion.nombre;
        cerrar();
        alElegir(estacion);
    }

    function cerrar() {
        lista.hidden = true;
        campo.setAttribute("aria-expanded", "false");
        campo.removeAttribute("aria-activedescendant");
    }

    campo.addEventListener("input", () => {
        clearTimeout(temporizador);
        temporizador = setTimeout(sugerir, ESPERA_MS);
    });

    campo.addEventListener("keydown", (evento) => {
        const abierta = !lista.hidden && opciones.length > 0;
        if (evento.key === "ArrowDown" && abierta) {
            evento.preventDefault();
            resaltar((activa + 1) % opciones.length);
        } else if (evento.key === "ArrowUp" && abierta) {
            evento.preventDefault();
            resaltar((activa - 1 + opciones.length) % opciones.length);
        } else if (evento.key === "Enter" && abierta && activa >= 0) {
            evento.preventDefault();
            elegir(activa);
        } else if (evento.key === "Escape" && !lista.hidden) {
            evento.stopPropagation();   // que Esc cierre la lista y no también la ficha abierta
            cerrar();
        }
    });

    campo.addEventListener("blur", () => setTimeout(cerrar, 120));

    return {
        // Escribe una estación en el campo sin abrir la lista (por ejemplo, al llegar desde la ficha)
        poner: (estacion) => {
            campo.value = estacion.nombre;
            cerrar();
        },
    };
}
