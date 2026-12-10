// =============================================================================
// buses.js — dibuja y anima los buses sobre el mapa.
//
// Cada tick, Python dice dónde está cada bus: en un andén (en estación) o entre
// "parada" y "siguiente_parada" con un avance = 1 - ticks_restantes / duracion_tramo.
// El JS NO decide nada: solo convierte ese avance en un punto de la vía y,
// con requestAnimationFrame, desliza el bus desde donde estaba hasta ese punto
// durante el tiempo que dura un tick en pantalla. Así se ve fluido sin saltos.
// =============================================================================

/* global L */

import { puntoEnRecorrido } from "./mapa.js";
import { enTexto } from "./texto.js";

// Posición de un bus a lo largo del recorrido, contada en andenes: 3 = en el andén 3;
// 3,25 = un cuarto del camino entre el andén 3 y el 4. Python siempre manda
// siguiente_parada = parada + 1 (y después del último andén, el 0).
function posicion(bus) {
    if (!bus.en_transito) return bus.parada;
    return bus.parada + (1 - bus.ticks_restantes / bus.duracion_tramo);
}

export function crearCapaBuses(vista) {
    const capa = L.layerGroup().addTo(vista.mapa);
    const buses = new Map();   // id del bus -> { marcador, desde, hasta, actual, clase }
    let inicioAnimacion = 0;
    let duracionAnimacion = 250;

    // El color va por el SENTIDO del andén donde está (o del que salió), no por el
    // código: en las rutas fáciles los dos sentidos tienen el mismo código
    function clase(bus) {
        if (bus.expreso) return "bus bus--expreso";
        return vista.ruta.andenes[bus.parada].sentido === "F" ? "bus bus--f" : "bus bus--b";
    }

    function icono(bus) {
        // Forma de bus (rectángulo redondeado), para no confundirlo con un andén (círculo)
        return L.divIcon({ className: clase(bus), iconSize: bus.expreso ? [22, 14] : [17, 11] });
    }

    function texto(bus) {
        const aBordo = `${bus.pasajeros} de ${bus.capacidad} a bordo`;
        if (bus.expreso) {
            const destino = vista.ruta ? vista.ruta.andenes[bus.anden_destino] : null;
            const hacia = destino ? `${destino.nombre} (${destino.servicio})` : `el andén ${bus.anden_destino}`;
            return `Bus ${bus.id}, expreso hacia ${hacia}: ${aBordo}`;
        }
        return `Bus ${bus.id}, ${bus.servicio}: ${aBordo}`;
    }

    // Recibe el estado nuevo: cada bus guarda dónde va AHORA (desde) y a dónde debe
    // llegar (hasta), las dos como posición en andenes. La animación las une en
    // `duracion` milisegundos.
    function actualizar(estado, duracion) {
        duracionAnimacion = duracion;
        inicioAnimacion = performance.now();
        const vistos = new Set();
        const n = vista.ruta.andenes.length;

        estado.buses.forEach((bus) => {
            vistos.add(bus.id);
            let hasta = posicion(bus);
            let registro = buses.get(bus.id);
            if (!registro) {
                const marcador = L.marker(puntoEnRecorrido(vista, hasta), { icon: icono(bus), keyboard: false }).addTo(capa);
                marcador.bindTooltip(enTexto(texto(bus)), { direction: "top", offset: [0, -8] });
                registro = { marcador, desde: hasta, hasta, actual: hasta, clase: clase(bus) };
                buses.set(bus.id, registro);
            } else {
                const desde = ((registro.actual % n) + n) % n;
                // Del último andén (25,9) al primero (0,1) hay un paso corto, no una vuelta
                // entera hacia atrás: se cuenta como 26,1.
                if (hasta - desde < -n / 2) hasta += n;
                registro.desde = desde;
                registro.hasta = hasta;
                if (registro.clase !== clase(bus)) {       // cambió de servicio o dejó de ser expreso
                    registro.marcador.setIcon(icono(bus));
                    registro.clase = clase(bus);
                }
                registro.marcador.setTooltipContent(enTexto(texto(bus)));
            }
        });

        // Buses que ya no existen (por ejemplo, un despacho deshecho)
        for (const [id, registro] of buses) {
            if (!vistos.has(id)) {
                registro.marcador.remove();
                buses.delete(id);
            }
        }
    }

    function cuadro(ahora) {
        // Con duración 0 (dibujar sin animar, al cargar o reiniciar) se salta directo
        // al final: dividir entre 0 daría NaN y Leaflet rechaza esa coordenada.
        const t = duracionAnimacion > 0
            ? Math.min(1, Math.max(0, (ahora - inicioAnimacion) / duracionAnimacion))
            : 1;
        // Cada cuadro se busca el punto de nuevo: si el zoom cambió los carriles, el bus
        // aparece de una vez en su carril nuevo.
        try {
            for (const registro of buses.values()) {
                registro.actual = registro.desde + (registro.hasta - registro.desde) * t;
                registro.marcador.setLatLng(puntoEnRecorrido(vista, registro.actual));
            }
        } finally {
            requestAnimationFrame(cuadro);   // pase lo que pase, el siguiente cuadro se pide
        }
    }
    requestAnimationFrame(cuadro);

    function vaciar() {
        capa.clearLayers();
        buses.clear();
    }

    return { actualizar, vaciar };
}
