// =============================================================================
// alcance.js — la pestaña "Alcance": ¿a qué estaciones llego desde aquí sin pasar
// de k paradas?
//
// La respuesta la calcula Python con un BFS con límite en el grafo físico
// (GET /api/alcance): cada estación viene con "tramos", cuántas paradas hay que
// recorrer para llegar. El JS solo la muestra de dos formas:
//   - en la lista, agrupada por número de paradas (1, 2, 3…);
//   - en el mapa, con ese número sobre cada estación (red.js).
// Cuenta paradas, no minutos: un tramo expreso cuenta como una parada.
// =============================================================================

import * as api from "./api.js";
import { crearBuscador } from "./buscador.js";

const formatoEntero = new Intl.NumberFormat("es-CO");

export function crearAlcance({ capaRed, alElegirEstacion, alFallar }) {
    const control = document.getElementById("alcance-paradas");
    const resultado = document.getElementById("alcance-resultado");
    let origen = null;       // id de la estación de salida (o null)
    let visible = false;     // ¿está abierta la pestaña?
    let ultimo = null;       // la última respuesta de la API

    const buscador = crearBuscador(document.getElementById("alcance-origen"), {
        alElegir: (estacion) => {
            origen = estacion.id;
            consultar();
        },
    });

    control.addEventListener("input", () => {
        document.getElementById("alcance-paradas-valor").textContent = control.value;
        if (origen !== null) consultar();
    });

    async function consultar() {
        try {
            ultimo = await api.obtenerAlcance(origen, Number(control.value));
            pintar(ultimo);
            if (visible) capaRed.mostrarAlcance(ultimo);
        } catch (error) {
            alFallar(error);
        }
    }

    function pintar(respuesta) {
        resultado.replaceChildren();
        const otras = respuesta.estaciones.filter((e) => e.tramos > 0);   // sin la de salida

        const resumen = document.createElement("p");
        resumen.className = "alcance__resumen";
        const cifra = document.createElement("strong");
        cifra.textContent = formatoEntero.format(otras.length);
        const plural = respuesta.paradas === 1 ? "parada" : "paradas";
        resumen.append(cifra, ` estaciones a ${respuesta.paradas} ${plural} o menos de ${respuesta.origen.nombre}.`);
        const nota = document.createElement("p");
        nota.className = "alcance__nota";
        nota.textContent = "En el mapa, el número de cada estación dice a cuántas paradas queda.";
        resultado.append(resumen, nota);

        // Un grupo por número de paradas (1, 2, 3…). La API entrega las estaciones en
        // orden de id, no de distancia: primero se reparten en un Map (número de
        // paradas -> lista de estaciones) y luego se pintan los grupos de menor a mayor.
        const porTramos = new Map();
        otras.forEach((estacion) => {
            if (!porTramos.has(estacion.tramos)) porTramos.set(estacion.tramos, []);
            porTramos.get(estacion.tramos).push(estacion);
        });
        [...porTramos.keys()].sort((a, b) => a - b).forEach((tramos) => {
            const grupo = document.createElement("section");
            grupo.className = "alcance__grupo";
            grupo.dataset.tramos = String(tramos);
            const titulo = document.createElement("h3");
            titulo.className = "alcance__titulo";
            titulo.textContent = tramos === 1 ? "A 1 parada" : `A ${tramos} paradas`;
            const lista = document.createElement("ul");
            lista.className = "alcance__estaciones";
            porTramos.get(tramos).forEach(({ id, nombre }) => {
                const item = document.createElement("li");
                const boton = document.createElement("button");
                boton.type = "button";
                boton.className = "alcance__estacion";
                boton.textContent = nombre;
                boton.addEventListener("click", () => alElegirEstacion(id));
                item.append(boton);
                lista.append(item);
            });
            grupo.append(titulo, lista);
            resultado.append(grupo);
        });
    }

    return {
        // Desde la ficha de una estación: "Ver hasta dónde llego desde aquí"
        desde(estacion) {
            origen = estacion.id;
            buscador.poner(estacion);
            consultar();
        },
        // La pestaña se abre o se cierra: el mapa muestra o quita los números
        mostrar(abierta) {
            visible = abierta;
            capaRed.mostrarAlcance(abierta ? ultimo : null);
        },
        // Tras cambiar de escenario, la red cambia: se vuelve a preguntar
        refrescar() {
            if (origen !== null) consultar();
        },
    };
}
