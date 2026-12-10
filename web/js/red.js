// =============================================================================
// red.js — la red troncal completa en el mapa (Fase 3): 140 estaciones y sus
// tramos, debajo del FB28. Solo DIBUJA lo que manda GET /api/red.
//
// Los dos niveles del mapa (plan_fase3.md §2.1):
//   - la RED, siempre visible: cada troncal en el color de su zona, como en el
//     plano de TransMilenio (docs/Mapa_TM_Fase_3.png), y cada estación como un
//     circulito;
//   - encima, el DETALLE del FB28 (mapa.js) y lo que se esté consultando:
//     el recorrido de un servicio o el alcance desde una estación.
//
// Leaflet ordena las capas en "panes" (planos apilados, cada uno con su z-index).
// Aquí se crean tres:
//   red        (z 380, debajo del FB28)        -> la red, dibujada en un <canvas>
//   resalte    (z 450, encima de los andenes)  -> el recorrido de un servicio o el viaje
//   insignias  (z 640, encima de los buses)    -> los números del alcance
// Un canvas dibuja cientos de figuras como UNA sola imagen: es más liviano que
// crear un elemento SVG por cada tramo.
// =============================================================================

/* global L */

import { enTexto } from "./texto.js";

const TINTA = "#1f2933";
const BLANCO = "#ffffff";

// Un tramo sobra si ya hay un camino dibujado entre sus puntas a lo sumo este
// porcentaje más largo que el directo (regla 2 de tramosDeLaVia)
const DESVIO_MAXIMO = 0.2;

// Opacidades de cada figura: normal y cuando se eligió OTRA troncal (casi transparente)
const OPACIDAD = {
    borde: { normal: 0.22, tenue: 0.04 },
    linea: { normal: 0.95, tenue: 0.13 },
    estacion: { normal: 1, tenue: 0.2 },
};

// Distancia en metros entre dos estaciones (Leaflet la mide sobre la Tierra)
const metros = (a, b) => L.latLng(a.lat, a.lon).distanceTo([b.lat, b.lon]);

const clave = (a, b) => (a < b ? `${a}-${b}` : `${b}-${a}`);

// --- Dijkstra para el dibujo --------------------------------------------------------
// Camino más corto en metros sobre la lista de adyacencia 'via' (por estación, sus
// vecinas con la distancia). Es la versión más simple, sin montículo: en cada vuelta
// se recorre la lista para escoger la estación sin visitar más cercana. Con 140
// estaciones es instantáneo. Se detiene al llegar al destino o cuando la más cercana
// ya pasa de 'tope' (más allá no interesa). Devuelve la distancia al destino
// (Infinity si no se llega) y la estación anterior a cada una, para rehacer el camino.
// Solo sirve para dibujar: el simulador tiene su propio Dijkstra (por tiempo).
function dijkstra(via, origen, destino, tope = Infinity) {
    const n = via.length;
    const distancia = new Array(n).fill(Infinity);
    const anterior = new Array(n).fill(null);
    const visitada = new Array(n).fill(false);
    distancia[origen] = 0;
    for (let vuelta = 0; vuelta < n; vuelta++) {
        let u = -1;
        for (let i = 0; i < n; i++) {
            if (!visitada[i] && (u === -1 || distancia[i] < distancia[u])) u = i;
        }
        if (distancia[u] === Infinity || distancia[u] > tope || u === destino) break;
        visitada[u] = true;
        via[u].forEach(([v, largo]) => {
            if (distancia[u] + largo < distancia[v]) {
                distancia[v] = distancia[u] + largo;
                anterior[v] = u;
            }
        });
    }
    return { distancia: distancia[destino], anterior };
}

// --- Qué tramos se dibujan -----------------------------------------------------------
// El grafo físico une cada par de paradas SEGUIDAS de algún servicio. Como los expresos
// se saltan estaciones, también trae tramos A–C que pasan por encima de otras sin parar.
// Si se dibujan todos, salen abanicos de líneas en vez de una troncal recta. Sobran:
//   regla 1: si algún servicio para en A, luego en otras estaciones y después en C,
//            el tramo directo A–C es de un expreso que se las salta;
//   regla 2: se revisan los tramos de más corto a más largo, y uno se dibuja solo si
//            entre sus puntas no hay ya un camino dibujado a lo sumo 20 % más largo.
//            Así caen los expresos que ningún servicio corriente cubre, como el del
//            propio FB28 de CDS Carrera 32 a La Castellana.
// Devuelve los tramos que se dibujan y su lista de adyacencia (con metros).
function tramosDeLaVia(red) {
    const E = red.estaciones;
    const conParadasEnMedio = new Set();
    red.servicios.forEach(({ paradas }) => {
        paradas.forEach((a, i) => paradas.slice(i + 2).forEach((c) => conParadasEnMedio.add(clave(a, c))));
    });

    // Un par por cada dos estaciones unidas (el grafo trae los dos sentidos), de más corto a más largo
    const vistos = new Set();
    const pares = [];
    red.tramos.forEach(({ desde, hasta }) => {
        if (vistos.has(clave(desde, hasta))) return;
        vistos.add(clave(desde, hasta));
        pares.push([desde, hasta, metros(E[desde], E[hasta])]);
    });
    pares.sort((x, y) => x[2] - y[2]);

    const via = E.map(() => []);
    const dibujados = [];
    pares.forEach(([a, c, largo]) => {
        if (conParadasEnMedio.has(clave(a, c))) return;                         // regla 1
        const tope = (1 + DESVIO_MAXIMO) * largo;
        if (dijkstra(via, a, c, tope).distancia <= tope) return;                // regla 2
        via[a].push([c, largo]);
        via[c].push([a, largo]);
        dibujados.push([a, c]);
    });
    return { dibujados, via };
}

export function crearCapaRed(vista, { alElegir }) {
    const { mapa } = vista;

    mapa.createPane("red").style.zIndex = 380;
    const paneResalte = mapa.createPane("resalte");
    paneResalte.style.zIndex = 450;
    paneResalte.style.pointerEvents = "none";        // no estorba los clics del FB28
    const paneInsignias = mapa.createPane("insignias");
    paneInsignias.style.zIndex = 640;
    paneInsignias.style.pointerEvents = "none";

    const lienzo = L.canvas({ pane: "red", padding: 0.3 });
    const trazoResalte = L.svg({ pane: "resalte" });

    const capaBase = L.layerGroup().addTo(mapa);
    const capaServicio = L.layerGroup().addTo(mapa);
    const capaAlcance = L.layerGroup().addTo(mapa);
    const capaViaje = L.layerGroup().addTo(mapa);
    let datos = null;
    let via = [];              // por estación: lista de [vecina, metros] de los tramos dibujados
    let figuras = [];          // { capa, zona, tipo } de cada línea y estación, para atenuarlas
    let porNombre = new Map(); // nombre -> estación (para ubicar los andenes del FB28)
    let troncalElegida = null;
    const caminos = new Map(); // caminos ya calculados, "a-b" -> lista de ids

    // --- La red base ----------------------------------------------------------------
    function dibujar(red) {
        datos = red;
        capaBase.clearLayers();
        figuras = [];
        caminos.clear();
        porNombre = new Map(red.estaciones.map((e) => [e.nombre, e]));
        const vias = tramosDeLaVia(red);
        via = vias.via;
        const punto = (e) => L.latLng(e.lat, e.lon);

        // Cada tramo se dibuja en el color de su troncal. Si une dos troncales, cada
        // mitad lleva el color de la suya, como los empalmes del plano de TransMilenio.
        const piezas = [];
        vias.dibujados.forEach(([a, b]) => {
            const A = red.estaciones[a];
            const B = red.estaciones[b];
            if (A.zona === B.zona) {
                piezas.push({ zona: A.zona, color: A.color, puntos: [punto(A), punto(B)] });
            } else {
                const medio = L.latLng((A.lat + B.lat) / 2, (A.lon + B.lon) / 2);
                piezas.push({ zona: A.zona, color: A.color, puntos: [punto(A), medio] });
                piezas.push({ zona: B.zona, color: B.color, puntos: [medio, punto(B)] });
            }
        });

        // Primero un borde oscuro tenue (así el amarillo de Suba o el rosa del Eje
        // Ambiental se ven sobre el mapa claro) y encima la línea de color.
        piezas.forEach(({ zona, puntos }) => {
            const capa = L.polyline(puntos, {
                renderer: lienzo, color: TINTA, weight: 7, opacity: OPACIDAD.borde.normal, interactive: false,
            }).addTo(capaBase);
            figuras.push({ capa, zona, tipo: "borde" });
        });
        piezas.forEach(({ zona, color, puntos }) => {
            const capa = L.polyline(puntos, {
                renderer: lienzo, color, weight: 4, opacity: OPACIDAD.linea.normal, interactive: false,
            }).addTo(capaBase);
            figuras.push({ capa, zona, tipo: "linea" });
        });

        red.estaciones.forEach((estacion) => {
            const capa = L.circleMarker([estacion.lat, estacion.lon], {
                renderer: lienzo,
                radius: estacion.es_portal ? 6 : 4,
                color: estacion.es_portal ? TINTA : estacion.color,
                weight: estacion.es_portal ? 2.5 : 2,
                fillColor: BLANCO,
                fillOpacity: 1,
            }).addTo(capaBase);
            capa.bindTooltip(enTexto(estacion.nombre), { direction: "top", offset: [0, -6] });
            capa.on("click", () => alElegir(estacion.id));
            figuras.push({ capa, zona: estacion.zona, tipo: "estacion" });
        });

        // Al recargar (cambio de escenario) se conserva la troncal elegida
        elegirTroncal(troncalElegida, { volar: false });

        // Encuadre inicial: toda la red (el FB28 queda adentro)
        if (!vista.encuadrado) {
            mapa.fitBounds(L.latLngBounds(red.estaciones.map((e) => [e.lat, e.lon])), { padding: [24, 24] });
            vista.encuadrado = true;
        }
    }

    // --- Elegir una troncal ------------------------------------------------------------
    // Las figuras de las demás troncales se vuelven casi transparentes (setStyle hace
    // que el canvas se vuelva a pintar). Con zona = null todas vuelven a la normalidad.
    function elegirTroncal(zona, { volar = true } = {}) {
        troncalElegida = zona;
        figuras.forEach(({ capa, zona: suya, tipo }) => {
            const nivel = zona === null || suya === zona ? "normal" : "tenue";
            const opacidad = OPACIDAD[tipo][nivel];
            capa.setStyle(tipo === "estacion" ? { opacity: opacidad, fillOpacity: opacidad } : { opacity: opacidad });
        });
        if (zona !== null && volar && datos) {
            const puntos = datos.estaciones.filter((e) => e.zona === zona).map((e) => [e.lat, e.lon]);
            // Arriba a la izquierda quedan el buscador y el selector: se deja ese espacio
            mapa.flyToBounds(L.latLngBounds(puntos), {
                paddingTopLeft: [40, 170], paddingBottomRight: [40, 40], maxZoom: 15, duration: 0.9,
            });
        }
    }

    // --- El trazo sobre la vía ---------------------------------------------------------
    // El FB28 también se salta estaciones: de CDS Carrera 32 va directo a La Castellana.
    // Para que su bus (o un viaje planeado) vaya por la troncal, y no cortando la ciudad
    // en línea recta, se toma el camino MÁS CORTO en metros por los tramos dibujados.
    // viaEntre devuelve los ids de las estaciones por las que pasa, con las dos puntas.
    // El de ida y el de vuelta son el mismo, al revés, y se guardan para no repetirlos.
    function viaEntre(a, b) {
        const k = clave(a, b);
        if (!caminos.has(k)) {
            const origen = Math.min(a, b);
            const destino = Math.max(a, b);
            const { distancia, anterior } = dijkstra(via, origen, destino);
            const camino = [];
            if (distancia === Infinity) {
                camino.push(destino, origen);                    // no hay vía: línea recta
            } else {
                for (let x = destino; x !== null; x = anterior[x]) camino.push(x);
            }
            caminos.set(k, camino.reverse());
        }
        return a < b ? caminos.get(k) : [...caminos.get(k)].reverse();
    }

    // Lo mismo con las estaciones dadas por nombre (los andenes del FB28 traen el
    // nombre, no el id de la red). Devuelve las estaciones, o null si alguna no está.
    function trazo(nombreA, nombreB) {
        const a = porNombre.get(nombreA);
        const b = porNombre.get(nombreB);
        if (!a || !b || !datos) return null;
        return viaEntre(a.id, b.id).map((id) => datos.estaciones[id]);
    }

    // Cuando hay algo resaltado, lo demás se atenúa (lo hace el CSS con esta clase)
    function enfocar() {
        const algo = [capaServicio, capaAlcance, capaViaje].some((capa) => capa.getLayers().length > 0);
        mapa.getContainer().classList.toggle("mapa--enfocado", algo);
    }

    // --- El recorrido de un servicio (al tocar su ficha) ------------------------------
    // Una línea gruesa por sus paradas, en el color del servicio, con un borde blanco.
    function resaltarServicio(servicio, margenDerecho = 0) {
        capaServicio.clearLayers();
        if (servicio && datos) {
            const puntos = servicio.paradas.map((id) => [datos.estaciones[id].lat, datos.estaciones[id].lon]);
            L.polyline(puntos, { renderer: trazoResalte, color: BLANCO, weight: 11, opacity: 0.95, interactive: false })
                .addTo(capaServicio);
            L.polyline(puntos, { renderer: trazoResalte, color: servicio.color, weight: 6, interactive: false })
                .addTo(capaServicio);
            puntos.forEach((p) => {
                L.circleMarker(p, {
                    renderer: trazoResalte, radius: 4.5, color: servicio.color, weight: 2.5,
                    fillColor: BLANCO, fillOpacity: 1, interactive: false,
                }).addTo(capaServicio);
            });
            // Encuadra el recorrido completo, dejando libre el espacio de la ficha
            mapa.flyToBounds(L.latLngBounds(puntos), {
                paddingTopLeft: [40, 40], paddingBottomRight: [margenDerecho + 40, 40], duration: 0.9,
            });
        }
        enfocar();
    }

    // --- El alcance (pestaña Alcance) -------------------------------------------------
    // Cada estación alcanzada muestra un número: a cuántas paradas queda del origen.
    // El origen va con un "0" en blanco. Con resultado = null se borra.
    function mostrarAlcance(resultado) {
        capaAlcance.clearLayers();
        if (resultado && datos) {
            const puntos = [];
            resultado.estaciones.forEach(({ id, tramos }) => {
                const estacion = datos.estaciones[id];
                // El número se crea como elemento y se escribe con textContent (nunca innerHTML)
                const numero = document.createElement("span");
                numero.textContent = String(tramos);
                const esOrigen = tramos === 0;
                L.marker([estacion.lat, estacion.lon], {
                    pane: "insignias",
                    interactive: false,
                    keyboard: false,
                    icon: L.divIcon({
                        className: esOrigen ? "insignia-alcance insignia-alcance--origen" : "insignia-alcance",
                        html: numero,
                        iconSize: esOrigen ? [28, 28] : [22, 22],
                    }),
                }).addTo(capaAlcance);
                puntos.push([estacion.lat, estacion.lon]);
            });
            if (puntos.length > 1) {
                mapa.flyToBounds(L.latLngBounds(puntos), { padding: [60, 60], maxZoom: 15, duration: 0.9 });
            }
        }
        enfocar();
    }

    // --- El viaje planeado (pestaña Viaje) -----------------------------------------------
    // La API dice de cada tramo del viaje el CÓDIGO del servicio, pero el código se
    // repite: cada sentido de una ruta es un servicio aparte. El del tramo es el que
    // para en 'desde' y, más adelante, en 'hasta'. Devuelve el servicio y sus paradas
    // de 'desde' a 'hasta', o null si no lo encuentra.
    function tramoDeViaje(codigo, desde, hasta) {
        if (!datos) return null;
        for (const servicio of datos.servicios) {
            if (servicio.codigo !== codigo) continue;
            const i = servicio.paradas.indexOf(desde);
            const j = i === -1 ? -1 : servicio.paradas.indexOf(hasta, i + 1);
            if (j !== -1) return { servicio, paradas: servicio.paradas.slice(i, j + 1) };
        }
        return null;
    }

    // Dibuja el viaje: cada tramo en el color de su servicio y por la vía (como los
    // buses del FB28), con un círculo donde se cambia de bus y los nombres de la
    // salida, los cambios y la llegada. Con tramos = null se borra.
    function mostrarViaje(tramos) {
        capaViaje.clearLayers();
        if (tramos && tramos.length > 0 && datos) {
            const todos = [];
            const lugar = (id) => [datos.estaciones[id].lat, datos.estaciones[id].lon];
            tramos.forEach(({ paradas, color }) => {
                const puntos = [];
                paradas.forEach((id, k) => {
                    const via = k === 0 ? [id] : viaEntre(paradas[k - 1], id).slice(1);
                    via.forEach((v) => puntos.push(lugar(v)));
                });
                todos.push(...puntos);
                L.polyline(puntos, { renderer: trazoResalte, color: BLANCO, weight: 12, interactive: false })
                    .addTo(capaViaje);
                L.polyline(puntos, { renderer: trazoResalte, color, weight: 7, interactive: false })
                    .addTo(capaViaje);
                // Las paradas donde se detiene el bus (sin las dos puntas, que van aparte)
                paradas.slice(1, -1).forEach((id) => {
                    L.circleMarker(lugar(id), {
                        renderer: trazoResalte, radius: 3.5, color, weight: 2,
                        fillColor: BLANCO, fillOpacity: 1, interactive: false,
                    }).addTo(capaViaje);
                });
            });

            // Salida, cambios de bus y llegada, con su nombre siempre visible
            const puntas = [tramos[0].paradas[0], ...tramos.map((t) => t.paradas[t.paradas.length - 1])];
            puntas.forEach((id, k) => {
                const salida = k === 0;
                const llegada = k === puntas.length - 1;
                L.circleMarker(lugar(id), {
                    renderer: trazoResalte,
                    radius: salida || llegada ? 8 : 7,
                    color: llegada ? BLANCO : TINTA,
                    weight: llegada ? 3 : 4,
                    fillColor: llegada ? TINTA : BLANCO,
                    fillOpacity: 1,
                    interactive: false,
                }).addTo(capaViaje);
                // El nombre es una etiqueta más de la capa del viaje: clearLayers la borra con
                // todo lo demás (Leaflet la desvanece en 0,2 s antes de quitarla)
                L.tooltip({
                    permanent: true,
                    direction: "right",
                    offset: [10, 0],
                    className: salida || llegada
                        ? "etiqueta-estacion etiqueta-estacion--portal etiqueta-viaje"
                        : "etiqueta-estacion etiqueta-estacion--cambio etiqueta-viaje",
                })
                    .setLatLng(lugar(id))
                    .setContent(enTexto(datos.estaciones[id].nombre))
                    .addTo(capaViaje);
            });

            // Arriba a la izquierda quedan el buscador y el selector de troncales
            mapa.flyToBounds(L.latLngBounds(todos), {
                paddingTopLeft: [60, 190], paddingBottomRight: [160, 50], maxZoom: 15, duration: 0.9,
            });
        }
        enfocar();
    }

    return {
        dibujar,
        elegirTroncal,
        tramoDeViaje,
        mostrarViaje,
        trazo,
        resaltarServicio,
        mostrarAlcance,
        estacion: (id) => datos.estaciones[id],
        porNombre: (nombre) => porNombre.get(nombre) || null,
    };
}
