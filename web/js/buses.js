// =============================================================================
// buses.js — dibuja y anima los buses sobre el mapa.
//
// Cada tick, Python dice dónde está cada bus: en un andén (en estación) o entre
// "parada" y "siguiente_parada" con un avance = 1 - ticks_restantes / duracion_tramo.
// El JS NO decide nada: solo convierte ese avance en un punto de la línea y,
// con requestAnimationFrame, desliza el bus desde donde estaba hasta ese punto
// durante el tiempo que dura un tick en pantalla. Así se ve fluido sin saltos.
// =============================================================================

/* global L */

function interpolar(a, b, t) {
    return L.latLng(a.lat + (b.lat - a.lat) * t, a.lng + (b.lng - a.lng) * t);
}

export function crearCapaBuses(vista) {
    const capa = L.layerGroup().addTo(vista.mapa);
    const buses = new Map();   // id del bus -> { marcador, desde, hasta, datos }
    let inicioAnimacion = 0;
    let duracionAnimacion = 250;

    // Punto del mapa que corresponde al estado de un bus (con su carril).
    function objetivo(bus) {
        const origen = vista.posiciones[bus.parada];
        if (!bus.en_transito) {
            return origen;
        }
        const destino = vista.posiciones[bus.siguiente_parada];
        const avance = 1 - bus.ticks_restantes / bus.duracion_tramo;
        return interpolar(origen, destino, avance);
    }

    function clase(bus) {
        if (bus.expreso) return "bus bus--expreso";
        return bus.servicio === "F28" ? "bus bus--f" : "bus bus--b";
    }

    function icono(bus) {
        // Forma de bus (rectángulo redondeado), para no confundirlo con un andén (círculo)
        return L.divIcon({ className: clase(bus), iconSize: bus.expreso ? [22, 14] : [17, 11] });
    }

    function texto(bus) {
        const tipo = bus.expreso ? `Expreso → andén ${bus.anden_destino}` : bus.servicio;
        return `Bus ${bus.id} · ${tipo} · ${bus.pasajeros}/${bus.capacidad} a bordo`;
    }

    // Recibe el estado nuevo: cada bus guarda dónde está dibujado AHORA (desde) y a
    // dónde debe llegar (hasta). La animación los une en `duracion` milisegundos.
    function actualizar(estado, duracion) {
        duracionAnimacion = duracion;
        inicioAnimacion = performance.now();
        const vistos = new Set();

        estado.buses.forEach((bus) => {
            vistos.add(bus.id);
            const hasta = objetivo(bus);
            let registro = buses.get(bus.id);
            if (!registro) {
                const marcador = L.marker(hasta, { icon: icono(bus), keyboard: false }).addTo(capa);
                marcador.bindTooltip(texto(bus), { direction: "top", offset: [0, -8] });
                registro = { marcador, desde: hasta, hasta, clase: clase(bus) };
                buses.set(bus.id, registro);
            } else {
                registro.desde = registro.marcador.getLatLng();
                registro.hasta = hasta;
                if (registro.clase !== clase(bus)) {       // cambió de servicio o dejó de ser expreso
                    registro.marcador.setIcon(icono(bus));
                    registro.clase = clase(bus);
                }
                registro.marcador.setTooltipContent(texto(bus));
            }
            registro.datos = bus;
        });

        // Buses que ya no existen (por ejemplo, un despacho deshecho)
        for (const [id, registro] of buses) {
            if (!vistos.has(id)) {
                registro.marcador.remove();
                buses.delete(id);
            }
        }
    }

    // Al hacer zoom cambian las posiciones de los carriles: se recolocan sin animar.
    function recolocar() {
        for (const registro of buses.values()) {
            if (!registro.datos) continue;
            const punto = objetivo(registro.datos);
            registro.desde = punto;
            registro.hasta = punto;
            registro.marcador.setLatLng(punto);
        }
    }
    vista.alCambiarZoom.push(recolocar);

    function cuadro(ahora) {
        // Con duración 0 (dibujar sin animar, al cargar o reiniciar) se salta directo
        // al final: dividir entre 0 daría NaN y Leaflet rechaza esa coordenada.
        const t = duracionAnimacion > 0
            ? Math.min(1, Math.max(0, (ahora - inicioAnimacion) / duracionAnimacion))
            : 1;
        try {
            for (const registro of buses.values()) {
                registro.marcador.setLatLng(interpolar(registro.desde, registro.hasta, t));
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
