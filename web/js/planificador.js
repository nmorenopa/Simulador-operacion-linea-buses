// =============================================================================
// planificador.js — la pestaña "Viaje": de una estación a otra, ¿cómo llego?
//
// Python responde con GET /api/camino de dos maneras, y aquí se muestran lado a lado:
//   "Más rápido"  -> criterio "tiempo": Dijkstra en el grafo de servicios (menos minutos);
//   "Menos buses" -> criterio "transbordos": BFS en el grafo de transbordos (menos buses).
// Del elegido se dibuja la "tira de rutero" (dónde se sube, dónde se cambia de bus y
// dónde se baja, con el servicio de cada tramo) y el viaje en el mapa (red.js).
// El JS no calcula caminos: pide los dos y los muestra.
// =============================================================================

import * as api from "./api.js";
import { crearBuscador } from "./buscador.js";

const CRITERIOS = [
    { id: "tiempo", nombre: "Más rápido", metodo: "Dijkstra" },
    { id: "transbordos", nombre: "Menos buses", metodo: "BFS" },
];

// Un viaje de ejemplo para probar sin escribir (entre dos portales lejanos)
const EJEMPLO = ["Portal Usme", "Portal Suba"];

const formatoMinutos = new Intl.NumberFormat("es-CO", { maximumFractionDigits: 0 });
const plural = (n, una, varias) => (n === 1 ? `1 ${una}` : `${n} ${varias}`);

export function crearPlanificador({ capaRed, alElegirEstacion, alFallar }) {
    const resultado = document.getElementById("viaje-resultado");
    const anuncio = document.getElementById("viaje-anuncio");
    const campoOrigen = document.getElementById("viaje-origen");
    const campoDestino = document.getElementById("viaje-destino");
    let origen = null;        // estación de salida {id, nombre} (o null)
    let destino = null;       // estación de llegada
    let respuestas = null;    // { tiempo, transbordos }: lo que respondió la API
    let elegido = "tiempo";   // el criterio que se está mostrando
    let tramos = null;        // los tramos del viaje elegido, listos para el mapa
    let visible = false;      // ¿está abierta la pestaña?
    let pedido = 0;           // número de la última consulta (para ignorar respuestas viejas)

    const buscadorOrigen = crearBuscador(campoOrigen, {
        alElegir: (estacion) => {
            origen = estacion;
            if (destino === null) campoDestino.focus();
            consultar();
        },
    });
    const buscadorDestino = crearBuscador(campoDestino, {
        alElegir: (estacion) => {
            destino = estacion;
            consultar();
        },
    });

    // Invertir: el destino pasa a ser el origen y al revés
    document.getElementById("viaje-invertir").addEventListener("click", () => {
        [origen, destino] = [destino, origen];
        poner(buscadorOrigen, campoOrigen, origen);
        poner(buscadorDestino, campoDestino, destino);
        consultar();
    });

    function poner(buscador, campo, estacion) {
        if (estacion) buscador.poner(estacion);
        else campo.value = "";
    }

    async function consultar() {
        const numero = ++pedido;
        if (origen === null || destino === null) {
            respuestas = null;
            pintar();
            return;
        }
        try {
            // Las dos consultas salen a la vez y se espera a ambas
            const [tiempo, transbordos] = await Promise.all(
                CRITERIOS.map((c) => api.obtenerCamino(origen.id, destino.id, c.id)),
            );
            if (numero !== pedido) return;      // mientras tanto se pidió otro viaje
            respuestas = { tiempo, transbordos };
            pintar();
        } catch (error) {
            alFallar(error);
        }
    }

    // --- La hoja de resultados ---------------------------------------------------------
    function pintar() {
        resultado.replaceChildren();
        tramos = null;
        anuncio.textContent = "";

        if (respuestas === null) {
            pintarVacio();
        } else if (origen.id === destino.id) {
            anuncio.textContent = agregarTexto("vacio", `Sales y llegas en ${origen.nombre}: no hay viaje que planear.`).textContent;
        } else if (respuestas.tiempo.minutos === null) {
            anuncio.textContent = agregarTexto("vacio", `No hay cómo llegar de ${origen.nombre} a ${destino.nombre} con los servicios de este escenario.`).textContent;
        } else {
            anuncio.textContent = CRITERIOS.map((c) => {
                const r = respuestas[c.id];
                return `${c.nombre}: ${formatoMinutos.format(r.minutos)} minutos, ${plural(r.buses, "bus", "buses")}.`;
            }).join(" ");
            pintarOpciones();
            if (mismoViaje(respuestas.tiempo, respuestas.transbordos)) {
                agregarTexto("viaje__nota", "Los dos criterios dan el mismo viaje: el más rápido es también el de menos buses.");
            }
            const lista = document.createElement("ol");
            lista.className = "rutero";
            lista.id = "viaje-rutero";
            lista.setAttribute("aria-label", "Paso a paso del viaje");
            resultado.append(lista);
            agregarTexto("viaje__pie", "Los minutos suman la espera de cada bus (medio intervalo entre buses) y el viaje.");
            pintarRutero();
            return;
        }
        if (visible) capaRed.mostrarViaje(null);
    }

    function agregarTexto(clase, texto) {
        const parrafo = document.createElement("p");
        parrafo.className = clase;
        parrafo.textContent = texto;
        resultado.append(parrafo);
        return parrafo;
    }

    function pintarVacio() {
        agregarTexto("vacio", "Elige de dónde sales y a dónde vas.");
        const a = capaRed.porNombre(EJEMPLO[0]);
        const b = capaRed.porNombre(EJEMPLO[1]);
        if (!a || !b) return;
        const boton = document.createElement("button");
        boton.type = "button";
        boton.className = "boton-texto";
        boton.id = "viaje-ejemplo";
        boton.textContent = `Probar de ${a.nombre} a ${b.nombre}`;
        boton.addEventListener("click", () => {
            origen = { id: a.id, nombre: a.nombre };
            destino = { id: b.id, nombre: b.nombre };
            buscadorOrigen.poner(origen);
            buscadorDestino.poner(destino);
            consultar();
        });
        resultado.append(boton);
    }

    // Dos viajes son el mismo si usan los mismos servicios y bajan en las mismas estaciones
    function mismoViaje(a, b) {
        return a.tramos.length === b.tramos.length &&
            a.tramos.every((t, k) => t.servicio === b.tramos[k].servicio && t.hasta.id === b.tramos[k].hasta.id);
    }

    // Las dos opciones, como botones: la elegida queda marcada (aria-pressed)
    function pintarOpciones() {
        const grupo = document.createElement("div");
        grupo.className = "opciones";
        grupo.setAttribute("role", "group");
        grupo.setAttribute("aria-label", "Cómo quieres viajar");
        CRITERIOS.forEach((criterio) => {
            const respuesta = respuestas[criterio.id];
            const boton = document.createElement("button");
            boton.type = "button";
            boton.className = "opcion";
            boton.dataset.criterio = criterio.id;
            boton.setAttribute("aria-pressed", String(criterio.id === elegido));

            const nombre = document.createElement("span");
            nombre.className = "opcion__nombre";
            nombre.textContent = criterio.nombre;
            const cifra = document.createElement("span");
            cifra.className = "opcion__cifra";
            cifra.textContent = `${formatoMinutos.format(respuesta.minutos)} min`;
            const detalle = document.createElement("span");
            detalle.className = "opcion__detalle";
            detalle.textContent = plural(respuesta.buses, "bus", "buses");
            const metodo = document.createElement("span");
            metodo.className = "opcion__metodo";
            metodo.textContent = criterio.metodo;
            boton.append(nombre, cifra, detalle, metodo);

            // Solo se cambian las marcas y la tira: los botones siguen siendo los mismos
            // (así el foco del teclado no se pierde)
            boton.addEventListener("click", () => {
                elegido = criterio.id;
                grupo.querySelectorAll(".opcion").forEach((b) => b.setAttribute("aria-pressed", String(b === boton)));
                pintarRutero();
            });
            grupo.append(boton);
        });
        resultado.append(grupo);
    }

    // --- La tira de rutero ---------------------------------------------------------------
    // Una lista de arriba abajo: la estación de salida, cada tramo con su servicio (y una
    // línea en su color) y la estación donde se baja, que es donde empieza el siguiente.
    function pintarRutero() {
        const lista = document.getElementById("viaje-rutero");
        const viaje = respuestas[elegido];
        lista.replaceChildren();
        tramos = viaje.tramos.map((tramo) => {
            const datos = capaRed.tramoDeViaje(tramo.servicio, tramo.desde.id, tramo.hasta.id);
            return {
                ...tramo,
                servicio: datos ? datos.servicio : null,
                codigo: tramo.servicio,
                paradas: datos ? datos.paradas : [tramo.desde.id, tramo.hasta.id],
                color: datos ? datos.servicio.color : "#1f2933",
            };
        });

        // Cada estación sabe el color del tramo que llega (--antes) y del que sale (--despues)
        const salida = parada(viaje.origen, "Sales de aquí", "salida");
        if (tramos.length > 0) salida.style.setProperty("--despues", tramos[0].color);
        lista.append(salida);
        tramos.forEach((tramo, k) => {
            lista.append(tramoDeRutero(tramo));
            const ultimo = k === tramos.length - 1;
            const estacion = parada(tramo.hasta, ultimo ? "Llegas" : "Cambias de bus", ultimo ? "llegada" : "cambio");
            estacion.style.setProperty("--antes", tramo.color);
            if (!ultimo) estacion.style.setProperty("--despues", tramos[k + 1].color);
            lista.append(estacion);
        });
        if (visible) capaRed.mostrarViaje(tramos);
    }

    function parada(estacion, accion, tipo) {
        const item = document.createElement("li");
        item.className = `rutero__parada rutero__parada--${tipo}`;
        const nombre = document.createElement("button");
        nombre.type = "button";
        nombre.className = "rutero__nombre";
        nombre.textContent = estacion.nombre;
        nombre.title = "Ver la estación en el mapa";
        nombre.addEventListener("click", () => alElegirEstacion(estacion.id));
        const texto = document.createElement("span");
        texto.className = "rutero__accion";
        texto.textContent = accion;
        item.append(nombre, texto);
        return item;
    }

    function tramoDeRutero(tramo) {
        const item = document.createElement("li");
        item.className = "rutero__tramo";
        item.style.setProperty("--servicio", tramo.color);
        const codigo = document.createElement("span");
        codigo.className = "codigo";
        codigo.textContent = tramo.codigo;
        if (tramo.servicio) {
            codigo.style.background = tramo.servicio.color;
            codigo.style.color = tramo.servicio.color_texto;
        }
        const texto = document.createElement("span");
        texto.className = "rutero__hacia";
        texto.textContent = tramo.servicio ? `hacia ${tramo.servicio.nombre}` : "";
        const paradas = document.createElement("span");
        paradas.className = "rutero__paradas";
        paradas.textContent = plural(tramo.paradas.length - 1, "parada", "paradas");
        item.append(codigo, texto, paradas);
        return item;
    }

    pintar();

    return {
        // Desde la ficha de una estación: "Planear un viaje desde aquí"
        desde(estacion) {
            origen = { id: estacion.id, nombre: estacion.nombre };
            buscadorOrigen.poner(origen);
            if (destino === null) campoDestino.focus();
            consultar();
        },
        // La pestaña se abre o se cierra: el mapa muestra o quita el viaje
        mostrar(abierta) {
            visible = abierta;
            capaRed.mostrarViaje(abierta ? tramos : null);
        },
        // Tras cambiar de escenario cambian los servicios: se vuelve a preguntar
        refrescar() {
            consultar();
        },
    };
}
