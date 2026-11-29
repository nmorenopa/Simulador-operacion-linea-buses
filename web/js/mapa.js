// =============================================================================
// mapa.js — dibuja la ruta sobre el mapa de Bogotá (Leaflet).
// Solo DIBUJA: las posiciones, nombres y sentidos llegan de GET /api/ruta.
//
// Idea de los dos carriles: cada estación tiene un andén por sentido, en la
// MISMA coordenada. Para que no queden encimados, cada sentido se dibuja
// desplazado unos píxeles a su derecha (como el tráfico). El desplazamiento se
// recalcula al hacer zoom, así siempre se ven separados.
// =============================================================================

/* global L */  // Leaflet llega por <script> en index.html como la variable global L

const CARRIL_PX = 5;          // separación de cada carril respecto al eje del corredor
const ZOOM_ETIQUETAS = 13;    // desde este zoom se ven los nombres de todas las estaciones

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

// Dibuja (o redibuja) la ruta completa: carriles, andenes y nombres.
export function dibujarRuta(vista, ruta) {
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
    const coordenadas = (lista) => lista.map((a) => L.latLng(a.lat, a.lon));

    // Encuadre inicial: toda la ruta, con margen para el panel y la leyenda.
    if (!vista.encuadrado) {
        mapa.fitBounds(L.latLngBounds(coordenadas(ladoB)), { padding: [40, 40] });
        vista.encuadrado = true;
    }

    vista.capas.corredor = L.layerGroup().addTo(mapa);
    vista.capas.andenes = L.layerGroup().addTo(mapa);
    vista.capas.nombres = L.layerGroup().addTo(mapa);

    const marcadores = [];

    function trazar() {
        vista.capas.corredor.clearLayers();
        const carrilB = desplazar(mapa, coordenadas(ladoB), CARRIL_PX);
        const carrilF = desplazar(mapa, coordenadas(ladoF), CARRIL_PX);
        vista.posiciones = [...carrilB, ...carrilF];

        // Eje del corredor (borde oscuro) y un carril de color por sentido
        L.polyline(coordenadas(ladoB), { color: "#1c2430", weight: CARRIL_PX * 2 + 8, opacity: 0.18, interactive: false })
            .addTo(vista.capas.corredor);
        L.polyline(carrilB, { color: "#c8102e", weight: 4, opacity: 0.9, interactive: false })
            .addTo(vista.capas.corredor);
        L.polyline(carrilF, { color: "#1f5fbf", weight: 4, opacity: 0.9, interactive: false })
            .addTo(vista.capas.corredor);

        marcadores.forEach((m, i) => m.setLatLng(vista.posiciones[i]));
        vista.alCambiarZoom.forEach((funcion) => funcion());
    }

    trazar();

    // Un círculo por andén (26). Su color lo pinta el paso 3 según la saturación.
    andenes.forEach((anden) => {
        const marcador = L.circleMarker(vista.posiciones[anden.id], {
            radius: anden.es_portal ? 7 : 5,
            color: "#ffffff",
            weight: 2,
            fillColor: anden.sentido === "B" ? "#c8102e" : "#1f5fbf",
            fillOpacity: 1,
        }).addTo(vista.capas.andenes);
        marcador.bindTooltip(`${anden.nombre} · ${anden.sentido}${ruta.numero_ruta}`, { direction: "top", offset: [0, -6] });
        // Clic en un andén = abrir la ficha de su estación (lo decide main.js)
        marcador.on("click", () => vista.alElegirAnden && vista.alElegirAnden(anden.id));
        marcadores.push(marcador);
    });
    vista.marcadoresAnden = marcadores;

    // Un nombre por estación (las 13 del sentido B): el del portal siempre visible.
    ladoB.forEach((anden) => {
        L.tooltip({
            permanent: true,
            direction: anden.id % 2 === 0 ? "left" : "right",
            offset: anden.id % 2 === 0 ? [-10, 0] : [10, 0],
            className: anden.es_portal ? "etiqueta-estacion etiqueta-estacion--portal" : "etiqueta-estacion",
        })
            .setLatLng([anden.lat, anden.lon])
            .setContent(anden.nombre)
            .addTo(vista.capas.nombres);
    });

    // Los nombres de estaciones intermedias solo con zoom suficiente (evita amontonar)
    function mostrarNombres() {
        const visibles = mapa.getZoom() >= ZOOM_ETIQUETAS;
        mapa.getContainer().classList.toggle("mapa--sin-nombres", !visibles);
    }
    mostrarNombres();

    mapa.off("zoomend", vista.retrazar);
    vista.retrazar = () => {
        trazar();
        mostrarNombres();
    };
    mapa.on("zoomend", vista.retrazar);
}

// --- Andenes vivos (paso 3) ---------------------------------------------------
// Color según la severidad que calcula Python (esperando / capacidad del bus):
// verde = holgado, ámbar = se está llenando, rojo = saturado (>= umbral).
// El tamaño crece con la gente esperando, y los andenes con alerta pendiente
// (los del panel "Atender ahora") llevan un borde oscuro.
const COLOR_LIBRE = "#2e9e5b";
const COLOR_MEDIO = "#f2a900";
const COLOR_SATURADO = "#d7263d";
const formato = new Intl.NumberFormat("es-CO", { maximumFractionDigits: 1 });

export function pintarAndenes(vista, estado, andenesConAlerta) {
    if (!vista.marcadoresAnden || !vista.ruta) return;
    const umbral = vista.ruta.umbral_saturacion;
    estado.paradas.forEach((parada) => {
        const marcador = vista.marcadoresAnden[parada.id];
        const anden = vista.ruta.andenes[parada.id];
        const relativo = parada.severidad / umbral;          // 1 = justo en el umbral
        let color = COLOR_LIBRE;
        if (relativo >= 1) color = COLOR_SATURADO;
        else if (relativo >= 0.5) color = COLOR_MEDIO;
        const conAlerta = andenesConAlerta.has(parada.id);
        marcador.setStyle({
            fillColor: color,
            radius: (anden.es_portal ? 6 : 4.5) + Math.min(relativo, 3) * 3,
            color: conAlerta ? "#121821" : "#ffffff",
            weight: conAlerta ? 3 : 1.5,
        });
        marcador.setTooltipContent(
            `${anden.nombre} · ${anden.sentido}${vista.ruta.numero_ruta}: ` +
            `${parada.esperando} esperando (${formato.format(parada.severidad)} buses llenos)`,
        );
    });
}

// Centra el mapa en un andén (al hacer clic en una alerta).
export function irAlAnden(vista, id) {
    vista.mapa.flyTo(vista.posiciones[id], Math.max(vista.mapa.getZoom(), 14), { duration: 0.8 });
}

// --- Sector resaltado (paso 4) ------------------------------------------------
// Dibuja una franja ámbar sobre el carril entre dos andenes del mismo sentido.
export function resaltarSector(vista, desde, hasta) {
    vista.sector = { desde, hasta };
    // Capa propia, creada una sola vez (no se borra al redibujar la ruta)
    if (!vista.capaSector) {
        vista.capaSector = L.layerGroup().addTo(vista.mapa);
        vista.alCambiarZoom.push(() => vista.sector && resaltarSector(vista, vista.sector.desde, vista.sector.hasta));
    }
    vista.capaSector.clearLayers();
    const puntos = vista.posiciones.slice(desde, hasta + 1);
    L.polyline(puntos, { color: "#f2a900", weight: 16, opacity: 0.35, lineCap: "round", interactive: false })
        .addTo(vista.capaSector);
}

// --- Estación elegida (ficha) ---------------------------------------------------
// Vuela a la estación como en un mapa de navegación (flyTo: aleja, desplaza y
// acerca con una curva suave) y la deja a la izquierda, porque a la derecha se
// abre la ficha. Un anillo que late marca la estación.
export function volarAEstacion(vista, lat, lon, anchoFicha) {
    const mapa = vista.mapa;
    const zoom = 16;
    const punto = mapa.project([lat, lon], zoom).add([anchoFicha / 2, 0]);
    mapa.flyTo(mapa.unproject(punto, zoom), zoom, { duration: 1.4, easeLinearity: 0.2 });
    marcarEstacion(vista, lat, lon);
}

export function marcarEstacion(vista, lat, lon) {
    if (!vista.anillo) {
        vista.anillo = L.marker([lat, lon], {
            icon: L.divIcon({ className: "anillo-estacion", iconSize: [46, 46] }),
            interactive: false,
            keyboard: false,
        });
    }
    vista.anillo.setLatLng([lat, lon]).addTo(vista.mapa);
}

export function quitarMarcaEstacion(vista) {
    if (vista.anillo) vista.anillo.remove();
}

