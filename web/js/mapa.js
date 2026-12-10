// =============================================================================
// mapa.js — dibuja la ruta simulada sobre el mapa de Bogotá (Leaflet): el FB28 al
// arrancar, o la que se elija (rutas.js). Solo DIBUJA: las posiciones, nombres y
// sentidos llegan de GET /api/ruta.
//
// La ruta va sobre las troncales de la red (red.js), que ya están pintadas en el
// color de su zona (en el FB28: Américas en rojo, NQS en ocre y AutoNorte en verde).
// Por eso aquí no se pinta una línea propia: se dibujan sus andenes y se calcula por
// dónde pasan sus buses.
//
// Idea de los dos carriles: cada estación tiene un andén por sentido, en la
// MISMA coordenada. Para que no queden encimados, cada sentido va desplazado unos
// píxeles a su derecha (como el tráfico). El desplazamiento se recalcula al hacer
// zoom, así siempre se ven separados.
// =============================================================================

/* global L */  // Leaflet llega por <script> en index.html como la variable global L

import { andenesConExpreso, estadoAnden } from "./estaciones.js";
import { enTexto } from "./texto.js";

const CARRIL_PX = 5;          // separación de cada carril respecto al eje del corredor
const ZOOM_ETIQUETAS = 13;    // desde este zoom se ven los nombres de todas las estaciones

// Colores (los mismos de las variables de estilos.css). Leaflet dibuja en SVG y
// necesita el color escrito aquí: no lee las variables del CSS.
const TINTA = "#1f2933";
const BLANCO = "#ffffff";
const ROJO = "#dd0615";
const COLOR_ESTADO = {
    libre: BLANCO,          // holgado
    medio: "#e89f0c",       // llenándose (ámbar)
    saturado: TINTA,        // saturado
    camino: "#6d3fd1",      // con un expreso en camino (violeta, como el bus expreso)
};

export function crearMapa(elemento) {
    const mapa = L.map(elemento, {
        zoomControl: false,
        preferCanvas: false,
        minZoom: 11,
        maxZoom: 18,
    });
    // Abajo a la derecha: arriba a la derecha se abre la ficha de la estación
    L.control.zoom({ position: "bottomright" }).addTo(mapa);
    L.control.scale({ position: "bottomright", imperial: false }).addTo(mapa);

    // Mapa base de OpenStreetMap (gratuito con atribución; su política de uso pide
    // no hacer descargas masivas, y este proyecto solo pide lo que se ve en pantalla).
    // La clase "mosaico-suave" lo pasa a tonos grises en el CSS para que la ruta resalte.
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">colaboradores de OpenStreetMap</a>',
        maxZoom: 19,
        className: "mosaico-suave",
    }).addTo(mapa);

    return {
        mapa,
        ruta: null,
        capas: {},
        posiciones: [],     // posición dibujada (con carril) de cada andén, por id
        alCambiarZoom: [],  // funciones que se vuelven a llamar al hacer zoom (p. ej. buses)
    };
}

// Desplaza una línea `px` píxeles a su derecha, en coordenadas de pantalla.
function desplazar(mapa, puntos, px) {
    const pantalla = puntos.map((p) => mapa.latLngToLayerPoint(p));
    return pantalla.map((p, i) => {
        const a = pantalla[Math.max(i - 1, 0)];
        const b = pantalla[Math.min(i + 1, pantalla.length - 1)];
        let dx = b.x - a.x;
        let dy = b.y - a.y;
        const largo = Math.hypot(dx, dy) || 1;
        dx /= largo;
        dy /= largo;
        // Normal a la derecha en pantalla (el eje y crece hacia abajo): (-dy, dx)
        return mapa.layerPointToLatLng(L.point(p.x - dy * px, p.y + dx * px));
    });
}

// Dibuja (o redibuja) la ruta completa: andenes, nombres y el trazo de cada tramo.
// trazo(andenA, andenB) devuelve las estaciones de la red por las que pasa el bus
// entre dos andenes seguidos (red.js), o null: entonces el tramo va en línea recta.
export function dibujarRuta(vista, ruta, trazo = null) {
    const { mapa } = vista;
    vista.ruta = ruta;
    // Al redibujar (por ejemplo, al reiniciar) se quitan las capas viejas una por una:
    // las etiquetas permanentes no siempre se van solo con quitar su grupo.
    Object.values(vista.capas).forEach((capa) => {
        capa.eachLayer((elemento) => elemento.remove());
        capa.remove();
    });
    vista.capas = {};

    const andenes = ruta.andenes;
    const mitad = andenes.length / 2;
    const ladoB = andenes.slice(0, mitad);
    const ladoF = andenes.slice(mitad);

    // El eje de cada sentido: sus andenes y, entre cada par, las estaciones de la
    // red por las que pasa sin parar. "vertice" dice en qué punto del eje queda
    // cada andén.
    function eje(lado) {
        const puntos = [];
        const vertice = [];
        lado.forEach((anden, k) => {
            if (k > 0 && trazo) {
                const estaciones = trazo(lado[k - 1], anden);
                if (estaciones) estaciones.slice(1, -1).forEach((e) => puntos.push(L.latLng(e.lat, e.lon)));
            }
            vertice.push(puntos.length);
            puntos.push(L.latLng(anden.lat, anden.lon));
        });
        return { puntos, vertice };
    }
    const ejes = [eje(ladoB), eje(ladoF)];

    // Encuadre inicial: toda la ruta, con margen para el panel y la leyenda.
    if (!vista.encuadrado) {
        mapa.fitBounds(L.latLngBounds(ejes[0].puntos), { padding: [40, 40] });
        vista.encuadrado = true;
    }

    vista.capas.andenes = L.layerGroup().addTo(mapa);
    vista.capas.nombres = L.layerGroup().addTo(mapa);

    const marcadores = [];

    // Calcula, para el zoom actual, la posición de cada andén y el trazo de cada
    // tramo (andén i -> andén i + 1) ya desplazado a su carril. Los buses avanzan
    // por esos trazos (puntoEnRecorrido).
    function trazar() {
        const carriles = ejes.map(({ puntos }) => desplazar(mapa, puntos, CARRIL_PX));
        vista.posiciones = [];
        ejes.forEach(({ vertice }, lado) => vertice.forEach((v) => vista.posiciones.push(carriles[lado][v])));

        vista.trazos = andenes.map((anden, i) => {
            const siguiente = (i + 1) % andenes.length;
            const lado = i < mitad ? 0 : 1;
            const mismoLado = (siguiente < mitad ? 0 : 1) === lado && siguiente > i;
            if (!mismoLado) {
                // Vuelta en el portal (cambia de carril): un trazo corto y recto
                return medir([vista.posiciones[i], vista.posiciones[siguiente]]);
            }
            const desde = ejes[lado].vertice[i - lado * mitad];
            const hasta = ejes[lado].vertice[siguiente - lado * mitad];
            return medir(carriles[lado].slice(desde, hasta + 1));
        });

        marcadores.forEach((m, i) => m.setLatLng(vista.posiciones[i]));
        vista.alCambiarZoom.forEach((funcion) => funcion());
    }

    trazar();

    // Un círculo por andén (26 en el FB28), como las estaciones de un plano de metro.
    // Su color lo pinta pintarAndenes() según el estado.
    andenes.forEach((anden) => {
        const marcador = L.circleMarker(vista.posiciones[anden.id], {
            radius: anden.es_portal ? 7 : 5,
            color: TINTA,
            weight: 1.5,
            fillColor: BLANCO,
            fillOpacity: 1,
        }).addTo(vista.capas.andenes);
        marcador.bindTooltip(enTexto(`${anden.nombre}, ${anden.servicio}`), { direction: "top", offset: [0, -6] });
        // Clic en un andén = abrir la ficha de su estación (lo decide main.js)
        marcador.on("click", () => vista.alElegirAnden && vista.alElegirAnden(anden.id));
        marcadores.push(marcador);
    });
    vista.marcadoresAnden = marcadores;

    // Un nombre por estación (las del sentido B): el de los extremos siempre visible.
    ladoB.forEach((anden) => {
        L.tooltip({
            permanent: true,
            direction: anden.id % 2 === 0 ? "left" : "right",
            offset: anden.id % 2 === 0 ? [-10, 0] : [10, 0],
            className: anden.es_portal ? "etiqueta-estacion etiqueta-estacion--portal" : "etiqueta-estacion",
        })
            .setLatLng([anden.lat, anden.lon])
            .setContent(enTexto(anden.nombre))
            .addTo(vista.capas.nombres);
    });

    // Los nombres de estaciones intermedias solo con zoom suficiente (evita amontonar)
    function mostrarNombres() {
        const visibles = mapa.getZoom() >= ZOOM_ETIQUETAS;
        mapa.getContainer().classList.toggle("mapa--sin-nombres", !visibles);
    }
    mostrarNombres();

    // La primera vez todavía no hay función que quitar (Leaflet avisaría en la consola)
    if (vista.retrazar) mapa.off("zoomend", vista.retrazar);
    vista.retrazar = () => {
        trazar();
        mostrarNombres();
    };
    mapa.on("zoomend", vista.retrazar);
}

// Un trazo con sus distancias acumuladas en metros: acumulado[k] = largo hasta el punto k.
function medir(puntos) {
    const acumulado = [0];
    for (let k = 1; k < puntos.length; k++) {
        acumulado.push(acumulado[k - 1] + puntos[k - 1].distanceTo(puntos[k]));
    }
    return { puntos, acumulado, largo: acumulado[acumulado.length - 1] };
}

// --- Dónde dibujar un bus -----------------------------------------------------------
// "posicion" cuenta en andenes a lo largo de todo el recorrido: 3 = en el andén 3;
// 3,25 = un cuarto del camino entre el andén 3 y el 4 (y después del último andén
// se vuelve al 0). El punto se busca sobre el trazo de ese tramo, que sigue la vía:
// así el bus va por la troncal aunque el tramo pase por varias estaciones sin parar.
export function puntoEnRecorrido(vista, posicion) {
    const n = vista.trazos.length;
    const x = ((posicion % n) + n) % n;          // siempre entre 0 y n
    const i = Math.min(Math.floor(x), n - 1);
    const { puntos, acumulado, largo } = vista.trazos[i];
    const meta = (x - i) * largo;                // metros recorridos dentro del tramo
    let k = 1;
    while (k < puntos.length - 1 && acumulado[k] < meta) k++;
    const pedazo = acumulado[k] - acumulado[k - 1] || 1;
    const t = Math.min(1, Math.max(0, (meta - acumulado[k - 1]) / pedazo));
    const a = puntos[k - 1];
    const b = puntos[k];
    return L.latLng(a.lat + (b.lat - a.lat) * t, a.lng + (b.lng - a.lng) * t);
}

// --- Andenes vivos ------------------------------------------------------------
// El estado sale de la severidad que calcula Python (esperando / capacidad del
// bus), con la misma regla del recorrido (estadoAnden): blanco = holgado,
// ámbar = llenándose, tinta = saturado, violeta = ya va un expreso.
// El tamaño crece con la gente esperando. Los andenes que están en "Atender
// ahora" llevan borde rojo, y el primero de la lista (la raíz del montículo),
// además, un pulso rojo.
const formato = new Intl.NumberFormat("es-CO", { maximumFractionDigits: 1 });

export function pintarAndenes(vista, estado, andenesConAlerta, andenUrgente = null) {
    if (!vista.marcadoresAnden || !vista.ruta) return;
    const umbral = vista.ruta.umbral_saturacion;
    const expresos = andenesConExpreso(estado);
    estado.paradas.forEach((parada) => {
        const marcador = vista.marcadoresAnden[parada.id];
        const anden = vista.ruta.andenes[parada.id];
        const relativo = parada.severidad / umbral;          // 1 = justo en el umbral
        const { clase } = estadoAnden(parada, umbral, expresos.has(parada.id));
        const conAlerta = andenesConAlerta.has(parada.id);
        let borde = TINTA;
        if (conAlerta) borde = ROJO;
        else if (clase === "saturado") borde = BLANCO;     // tinta sobre tinta no se vería
        marcador.setStyle({
            fillColor: COLOR_ESTADO[clase],
            radius: (anden.es_portal ? 6 : 4.5) + Math.min(relativo, 3) * 3,
            color: borde,
            weight: conAlerta ? 3 : 1.5,
        });
        marcador.setTooltipContent(enTexto(
            `${anden.nombre}, ${anden.servicio}: ` +
            `${parada.esperando} esperando (${formato.format(parada.severidad)} buses llenos)`,
        ));
    });
    marcarUrgente(vista, andenUrgente);
}

// Pulso rojo alrededor del andén que se atiende primero. Es el único movimiento
// de la página que busca llamar la atención (se quita con "reducir movimiento").
// Con id = null no hay alertas y el pulso desaparece.
function marcarUrgente(vista, id) {
    if (!vista.pulso) {
        vista.pulso = L.marker([0, 0], {
            // html fijo (dos aros vacíos), nunca texto que llegue de la API
            icon: L.divIcon({ className: "pulso-urgente", html: "<span></span><span></span>", iconSize: [40, 40] }),
            interactive: false,
            keyboard: false,
        });
        // Al hacer zoom el carril se mueve: el pulso se mueve con él
        vista.alCambiarZoom.push(() => {
            if (vista.idUrgente !== null) vista.pulso.setLatLng(vista.posiciones[vista.idUrgente]);
        });
    }
    vista.idUrgente = id;
    if (id === null) {
        vista.pulso.remove();
        return;
    }
    vista.pulso.setLatLng(vista.posiciones[id]).addTo(vista.mapa);
}

// Centra el mapa en un andén (al hacer clic en una alerta).
export function irAlAnden(vista, id) {
    vista.mapa.flyTo(vista.posiciones[id], Math.max(vista.mapa.getZoom(), 14), { duration: 0.8 });
}

// --- Sector resaltado ----------------------------------------------------------
// Dibuja una franja gris translúcida sobre el carril entre dos andenes del mismo
// sentido, siguiendo la vía (el ámbar quedó para "llenándose").
export function resaltarSector(vista, desde, hasta) {
    vista.sector = { desde, hasta };
    // Capa propia, creada una sola vez (no se borra al redibujar la ruta)
    if (!vista.capaSector) {
        vista.capaSector = L.layerGroup().addTo(vista.mapa);
        vista.alCambiarZoom.push(() => vista.sector && resaltarSector(vista, vista.sector.desde, vista.sector.hasta));
    }
    vista.capaSector.clearLayers();
    const puntos = [vista.posiciones[desde]];
    for (let k = desde; k < hasta; k++) puntos.push(...vista.trazos[k].puntos.slice(1));
    L.polyline(puntos, { color: TINTA, weight: 18, opacity: 0.14, lineCap: "round", interactive: false })
        .addTo(vista.capaSector);
}

// Al cambiar de ruta: vuela a la ruta nueva completa. Arriba a la izquierda queda
// espacio para el buscador y el selector de troncales.
export function encuadrarRuta(vista) {
    const puntos = vista.ruta.andenes.map((a) => [a.lat, a.lon]);
    vista.mapa.flyToBounds(L.latLngBounds(puntos), {
        paddingTopLeft: [60, 170], paddingBottomRight: [60, 40], maxZoom: 14, duration: 1.2,
    });
}

// --- Estación elegida (ficha) ---------------------------------------------------
// Vuela a la estación como en un mapa de navegación (flyTo: aleja, desplaza y
// acerca con una curva suave) y la deja a la izquierda, porque a la derecha se
// abre la ficha. Un anillo oscuro marca la estación.
export function volarAEstacion(vista, lat, lon, anchoFicha, zoom = 16) {
    const mapa = vista.mapa;
    const punto = mapa.project([lat, lon], zoom).add([anchoFicha / 2, 0]);
    mapa.flyTo(mapa.unproject(punto, zoom), zoom, { duration: 1.4, easeLinearity: 0.2 });
    marcarEstacion(vista, lat, lon);
}

export function marcarEstacion(vista, lat, lon) {
    if (!vista.anillo) {
        vista.anillo = L.marker([lat, lon], {
            // El <span> interno es el que se anima (Leaflet usa el transform del marcador)
            icon: L.divIcon({ className: "anillo-estacion", html: "<span></span>", iconSize: [46, 46] }),
            interactive: false,
            keyboard: false,
        });
    }
    vista.anillo.setLatLng([lat, lon]).addTo(vista.mapa);
}

export function quitarMarcaEstacion(vista) {
    if (vista.anillo) vista.anillo.remove();
}

