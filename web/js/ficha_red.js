// =============================================================================
// ficha_red.js — la ficha de UNA estación de la red troncal (Fase 3): su zona,
// los servicios que paran ahí y un atajo para ver hasta dónde se llega desde ella.
//
// Todo sale de GET /api/red: cada servicio trae la lista de sus paradas. Para la
// ficha basta "darle la vuelta" a esas listas una vez (por estación: qué
// servicios paran) y ordenarlas para mostrarlas. Al tocar un servicio, red.js
// dibuja su recorrido en el mapa.
// =============================================================================

const ANCHO_FICHA = 400;   // el mismo de .ficha--red en el CSS (para dejarle espacio al volar)
const comparar = new Intl.Collator("es", { numeric: true }).compare;   // "B2" antes que "B10"

export function crearFichaRed({ alElegirServicio, alVerAlcance, alPlanearViaje, alCerrar }) {
    const tarjeta = document.getElementById("ficha-red");
    const caja = document.getElementById("ficha-red-servicios");
    const detalle = document.getElementById("ficha-red-servicio");
    let red = null;
    let porEstacion = [];   // porEstacion[id] = servicios que paran en esa estación
    let estacion = null;    // la que está abierta (o null)
    let elegido = null;     // el servicio resaltado (o null)

    // Cada vez que llega la red (al cargar o al cambiar de escenario)
    function usarRed(datos) {
        red = datos;
        porEstacion = datos.estaciones.map(() => []);
        datos.servicios.forEach((servicio) => {
            servicio.paradas.forEach((id) => {
                if (!porEstacion[id].includes(servicio)) porEstacion[id].push(servicio);
            });
        });
        porEstacion.forEach((lista) => lista.sort((a, b) => comparar(a.codigo, b.codigo)));
        if (estacion !== null) cerrar();
    }

    function abrir(id) {
        estacion = red.estaciones[id];
        elegido = null;
        document.getElementById("ficha-red-nombre").textContent = estacion.nombre;
        document.getElementById("ficha-red-tipo").textContent =
            `${estacion.es_portal ? "Portal" : "Estación"} de la zona ${estacion.zona}`;
        document.getElementById("ficha-red-zona").style.background = estacion.color;

        const servicios = porEstacion[id];
        document.getElementById("ficha-red-cuenta").textContent = String(servicios.length);
        caja.replaceChildren();
        servicios.forEach((servicio) => {
            // La ficha de rutero: el color y el color de texto los manda el dato
            const boton = document.createElement("button");
            boton.type = "button";
            boton.className = "codigo codigo--boton";
            boton.textContent = servicio.codigo;
            boton.style.background = servicio.color;
            boton.style.color = servicio.color_texto;
            // En los datos cada servicio se llama como su destino: "5 hacia Portal Eldorado"
            // distingue los dos sentidos de una misma ruta (dos fichas con el mismo código)
            boton.title = `${servicio.codigo} hacia ${servicio.nombre}: ver su recorrido`;
            boton.setAttribute("aria-pressed", "false");
            boton.addEventListener("click", () => elegir(servicio, boton));
            caja.append(boton);
        });
        detalle.textContent = servicios.length > 0
            ? "Toca un servicio para ver su recorrido en el mapa."
            : "Ningún servicio para aquí en este escenario.";

        tarjeta.hidden = false;
        tarjeta.classList.remove("ficha--entra");
        void tarjeta.offsetWidth;                  // reinicia la animación de entrada del CSS
        tarjeta.classList.add("ficha--entra");
    }

    // Tocar un servicio lo resalta; tocarlo otra vez lo quita
    function elegir(servicio, boton) {
        elegido = elegido === servicio ? null : servicio;
        caja.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b === boton && elegido !== null)));
        if (elegido) {
            const primera = red.estaciones[servicio.paradas[0]].nombre;
            const ultima = red.estaciones[servicio.paradas[servicio.paradas.length - 1]].nombre;
            detalle.textContent = `${servicio.codigo} hacia ${servicio.nombre}: ${servicio.paradas.length} paradas, ` +
                `de ${primera} a ${ultima}.`;
        } else {
            detalle.textContent = "Toca un servicio para ver su recorrido en el mapa.";
        }
        alElegirServicio(elegido, ANCHO_FICHA);
    }

    function cerrar() {
        if (estacion === null) return;
        estacion = null;
        elegido = null;
        tarjeta.hidden = true;
        alCerrar();
    }

    document.getElementById("ficha-red-cerrar").addEventListener("click", cerrar);
    document.getElementById("ficha-red-alcance").addEventListener("click", () => {
        if (estacion !== null) alVerAlcance(estacion);
    });
    document.getElementById("ficha-red-viaje").addEventListener("click", () => {
        if (estacion !== null) alPlanearViaje(estacion);
    });
    document.addEventListener("keydown", (evento) => {
        if (evento.key === "Escape") cerrar();
    });

    return { usarRed, abrir, cerrar, ancho: ANCHO_FICHA };
}
