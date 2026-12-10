// =============================================================================
// main.js — punto de entrada de la web (capa 3).
// Regla: el JS solo DIBUJA y MANDA ÓRDENES. No calcula nada del simulador;
// eso lo hace Python y nos llega por la API.
//
// Módulos:
//   api.js         -> peticiones al servidor
//   mapa.js        -> mapa, ruta, andenes, sector y estación elegida (Leaflet)
//   buses.js       -> buses animados
//   estaciones.js  -> pestaña "Recorrido" de la columna izquierda
//   pestanas.js    -> pestañas de la columna izquierda (Recorrido, Viaje, Alcance)
//   ficha.js       -> ficha de una estación del FB28 con la animación de los pasajeros
//   paneles.js     -> reloj, indicadores, alertas, sector, esperas y avisos
//   red.js         -> la red troncal completa en el mapa (Fase 3)
//   troncales.js   -> selector de troncales sobre el mapa
//   ficha_red.js   -> ficha de una estación de la red y sus servicios
//   buscador.js    -> campo con sugerencias para elegir una estación de la red
//   alcance.js     -> pestaña "Alcance" (BFS con límite)
//   planificador.js -> pestaña "Viaje" (más rápido con Dijkstra, menos buses con BFS)
//   servicios.js   -> códigos, destinos y colores de los dos servicios de la ruta simulada
//   rutas.js       -> selector de la ruta que se simula (GET /api/rutas)
// =============================================================================

import { crearAlcance } from "./alcance.js";
import * as api from "./api.js";
import { crearBuscador } from "./buscador.js";
import { crearCapaBuses } from "./buses.js";
import { crearRecorrido, estacionesDe } from "./estaciones.js";
import { crearFicha } from "./ficha.js";
import { crearFichaRed } from "./ficha_red.js";
import { crearPestanas } from "./pestanas.js";
import { crearPlanificador } from "./planificador.js";
import { crearCapaRed } from "./red.js";
import { crearTroncales, nombreDe } from "./troncales.js";
import { crearSelectorRutas } from "./rutas.js";
import { nombreServicios, usarRuta } from "./servicios.js";
import {
    crearMapa, dibujarRuta, encuadrarRuta, pintarAndenes, quitarMarcaEstacion, resaltarSector, volarAEstacion,
} from "./mapa.js";
import {
    avisar, llenarSelectoresSector, pintarAlertas, pintarEsperas, pintarHistorial,
    pintarIndicadores, pintarReloj, pintarSector,
} from "./paneles.js";

const vista = crearMapa(document.getElementById("mapa"));
// La red troncal completa: queda debajo del FB28 (cada capa en su "pane", ver red.js)
const capaRed = crearCapaRed(vista, { alElegir: (id) => abrirEstacionRed(id) });
const capaBuses = crearCapaBuses(vista);
const selectorRutas = crearSelectorRutas({
    alElegir: (id) => cambiarRuta(id),
    nombreDeZona: nombreDe,
});
const troncales = crearTroncales({
    capaRed,
    alVerRutas: (zona) => selectorRutas.abrir(zona),
    codigos: () => nombreServicios(),
    cuantasRutas: (zona) => selectorRutas.cuantasEnZona(zona),
});
const recorrido = crearRecorrido((indice) => abrirEstacion(indice));
const ficha = crearFicha({ alCerrar: () => {
    quitarMarcaEstacion(vista);
    if (pagina.ultimoEstado) recorrido.actualizar(pagina.ultimoEstado, vista.ruta, null);
} });
const fichaRed = crearFichaRed({
    alElegirServicio: (servicio, margen) => capaRed.resaltarServicio(servicio, margen),
    alVerAlcance: (estacion) => {
        fichaRed.cerrar();                  // que la ficha no tape los números del alcance
        mostrarLateral();
        pestanas.elegir("alcance");
        alcance.desde(estacion);
    },
    alPlanearViaje: (estacion) => {
        fichaRed.cerrar();                  // que la ficha no tape el viaje
        mostrarLateral();
        pestanas.elegir("viaje");
        planificador.desde(estacion);
    },
    alCerrar: () => {
        capaRed.resaltarServicio(null);
        quitarMarcaEstacion(vista);
    },
    rutaDelServicio: (codigo) => selectorRutas.rutaDelServicio(codigo),
    rutaActual: () => selectorRutas.actual(),
    alSimular: (id) => cambiarRuta(id),
});
const alcance = crearAlcance({
    capaRed,
    alElegirEstacion: (id) => abrirEstacionRed(id),
    alFallar: (error) => avisar(error.message, "error"),
});
const planificador = crearPlanificador({
    capaRed,
    alElegirEstacion: (id) => abrirEstacionRed(id),
    alFallar: (error) => avisar(error.message, "error"),
});
// Al cambiar de pestaña, el mapa muestra solo lo de la pestaña abierta: los números
// del alcance con "Alcance" y el viaje con "Viaje"
const pestanas = crearPestanas(document.querySelector(".pestanas"), (id) => {
    alcance.mostrar(id === "alcance");
    planificador.mostrar(id === "viaje");
});
crearBuscador(document.getElementById("buscar-estacion"), { alElegir: (estacion) => abrirEstacionRed(estacion.id) });

// En pantallas bajas la leyenda empieza plegada (se abre tocando "Leyenda")
if (window.innerHeight < 820) document.getElementById("leyenda").open = false;

const botonReproducir = document.getElementById("boton-reproducir");
const selectorVelocidad = document.getElementById("selector-velocidad");
const botonSimulacro = document.getElementById("boton-simulacro");

// Estado de la PÁGINA (no del simulador): si el reloj corre, a qué velocidad, etc.
const pagina = {
    reproduciendo: false,
    ticksPorSegundo: Number(selectorVelocidad.value),
    ticksDesdeReporte: 0,
    ticksDesdeAlertas: 0,
    andenesConAlerta: new Set(),   // ids de los andenes que están en "Atender ahora"
    andenUrgente: null,            // el primero de esa lista (raíz del montículo): lleva el pulso rojo
    ocupado: false,                // hay una orden (atender, deshacer, saltar) en curso
    sentidoSector: "B",
    umbralEsperas: 10,
    simulacro: false,              // flota al 50 % (simulacro de colapso)
    ultimoEstado: null,
    generacion: 0,                 // sube al reiniciar: un ciclo viejo que siga vivo se detiene solo
};

const esperar = (ms) => new Promise((resolver) => setTimeout(resolver, ms));

// --- Estación elegida -----------------------------------------------------------
function abrirEstacion(indice) {
    if (!vista.ruta || !pagina.ultimoEstado) return;
    fichaRed.cerrar();                      // una sola ficha abierta a la vez
    const estacion = estacionesDe(vista.ruta)[indice];
    const anden = vista.ruta.andenes[estacion.b];
    const anchoFicha = document.getElementById("ficha").offsetWidth || 640;
    ficha.abrir(estacion, pagina.ultimoEstado, vista.ruta);
    volarAEstacion(vista, anden.lat, anden.lon, document.body.classList.contains("modo-presentacion") ? 0 : anchoFicha);
    recorrido.actualizar(pagina.ultimoEstado, vista.ruta, indice);
}

// Clic en un andén del mapa: su estación es k (sentido B) o 25 - k (sentido F)
vista.alElegirAnden = (id) => {
    const total = vista.ruta.andenes.length;
    abrirEstacion(id < total / 2 ? id : total - 1 - id);
};

// Una estación de la red (clic en el mapa, buscador o lista del alcance)
function abrirEstacionRed(id) {
    ficha.cerrar();                         // una sola ficha abierta a la vez
    const estacion = capaRed.estacion(id);
    fichaRed.abrir(id);
    const margen = document.body.classList.contains("modo-presentacion") ? 0 : fichaRed.ancho;
    volarAEstacion(vista, estacion.lat, estacion.lon, margen, 15);
}

// --- Consultas de los paneles ---------------------------------------------------------
// Alertas más urgentes (montículo), en el panel y en el mapa.
async function refrescarAlertas(estado) {
    const alertas = await api.obtenerAlertas(5);
    pagina.andenesConAlerta = new Set(alertas.map((a) => a.anden));
    pagina.andenUrgente = alertas.length > 0 ? alertas[0].anden : null;
    pintarAlertas(alertas, (id) => vista.alElegirAnden(id));
    pintarAndenes(vista, estado, pagina.andenesConAlerta, pagina.andenUrgente);
}

// Panel de sector (árbol de segmentos): el JS solo ORDENA los dos ids elegidos
// (compara dos números) y pregunta a GET /api/sector.
async function refrescarSector() {
    const a = Number(document.getElementById("sector-desde").value);
    const b = Number(document.getElementById("sector-hasta").value);
    const desde = Math.min(a, b);
    const hasta = Math.max(a, b);
    resaltarSector(vista, desde, hasta);
    pintarSector(await api.obtenerSector(desde, hasta));
}

// Panel de esperas (AVL): GET /api/esperas con el umbral del control deslizante.
async function refrescarEsperas() {
    pintarEsperas(await api.obtenerEsperas(pagina.umbralEsperas, 5), vista.ruta);
}

// Dibuja un estado nuevo: reloj, buses, andenes, recorrido, ficha, alertas e indicadores.
async function pintar(estado, duracionAnimacion) {
    pagina.ultimoEstado = estado;
    pintarReloj(estado);
    pintarHistorial(estado);
    capaBuses.actualizar(estado, duracionAnimacion);
    pintarAndenes(vista, estado, pagina.andenesConAlerta, pagina.andenUrgente);
    recorrido.actualizar(estado, vista.ruta, ficha.indice());
    ficha.actualizar(estado, vista.ruta);
    // Las alertas cambian poco: se consultan cada 2 ticks (y siempre al redibujar)
    pagina.ticksDesdeAlertas += 1;
    if (pagina.ticksDesdeAlertas >= 2 || duracionAnimacion === 0) {
        pagina.ticksDesdeAlertas = 0;
        await refrescarAlertas(estado);
    }
    // El reporte, el sector y las esperas basta con pedirlos cada 6 ticks (1 minuto)
    pagina.ticksDesdeReporte += 1;
    if (pagina.ticksDesdeReporte >= 6 || duracionAnimacion === 0) {
        pagina.ticksDesdeReporte = 0;
        pintarIndicadores(estado, await api.obtenerReporte());
        await Promise.all([refrescarSector(), refrescarEsperas()]);
    }
}

// --- El RELOJ ------------------------------------------------------------------------
// El navegador pide un tick, lo dibuja y espera lo que falte para respetar la
// velocidad elegida. Nunca hay dos peticiones de avanzar a la vez.
async function ciclo(generacion) {
    while (pagina.reproduciendo && generacion === pagina.generacion) {
        const intervalo = 1000 / pagina.ticksPorSegundo;
        const inicio = performance.now();
        try {
            if (!pagina.ocupado) {
                const estado = await api.avanzar();
                if (generacion !== pagina.generacion) return;
                await pintar(estado, intervalo);
            }
        } catch (error) {
            avisar(error.message, "error");
            detener();
            return;
        }
        await esperar(Math.max(0, intervalo - (performance.now() - inicio)));
    }
}

function reproducir() {
    pagina.reproduciendo = true;
    botonReproducir.firstElementChild.textContent = "❚❚";
    botonReproducir.lastElementChild.textContent = "Pausar";
    botonReproducir.classList.add("activo");
    ciclo(pagina.generacion);
}

function detener() {
    pagina.reproduciendo = false;
    botonReproducir.firstElementChild.textContent = "▶";
    botonReproducir.lastElementChild.textContent = "Reproducir";
    botonReproducir.classList.remove("activo");
}

// --- Cargar y reiniciar ----------------------------------------------------------------
async function cargar() {
    try {
        const [ruta, estado, red, rutas] = await Promise.all([
            api.obtenerRuta(), api.obtenerEstado(), api.obtenerRed(), api.obtenerRutas(),
        ]);
        // Primero la ruta simulada: sus códigos y colores los usan todos los demás
        selectorRutas.usar(rutas.rutas, rutas.actual);
        usarRuta(ruta, rutas.rutas.find((r) => r.id === ruta.id) ?? null);
        // La red del escenario actual (cambia al pasar de mañana a tarde)
        capaRed.dibujar(red);
        fichaRed.usarRed(red);
        alcance.refrescar();
        planificador.refrescar();
        // El FB28 va por la vía de la red: entre dos andenes seguidos pasa por las
        // estaciones que diga capaRed.trazo (así sus buses siguen la troncal)
        dibujarRuta(vista, ruta, (a, b) => capaRed.trazo(a.nombre, b.nombre));
        recorrido.armar(ruta, (nombre) => {
            const estacion = capaRed.porNombre(nombre);
            return estacion ? estacion.color : null;
        });
        troncales.usar(red, ruta);
        llenarSelectoresSector(ruta, pagina.sentidoSector);
        capaBuses.vaciar();
        pagina.simulacro = ruta.porcentaje_flota < 100;
        botonSimulacro.setAttribute("aria-pressed", String(pagina.simulacro));
        await pintar(estado, 0);
        for (const id of ["boton-reproducir", "selector-velocidad", "boton-saltar"]) {
            document.getElementById(id).disabled = false;
        }
    } catch (error) {
        // fetch lanza TypeError "Failed to fetch" cuando no hay servidor. Cualquier otro
        // error es de la página; el más común: el navegador usó una copia vieja (caché)
        // de algún archivo .js. Ctrl+Shift+R recarga todo sin usar la caché.
        const sinServidor = error instanceof TypeError && /fetch/i.test(error.message);
        avisar(sinServidor
            ? "No se pudo conectar con la API. ¿Está corriendo fastapi dev?"
            : `La página no terminó de cargar (${error.message}). Recarga con Ctrl+Shift+R.`, "error");
        console.error(error);
    }
}

function escenarioActivo() {
    const activo = document.querySelector("[data-escenario].activo");
    return activo ? activo.dataset.escenario : "manana";
}

// Cambiar de escenario, de flota o reiniciar = POST /api/reiniciar y volver a cargar.
async function reiniciarCon(escenario, simulacro) {
    detener();
    pagina.generacion += 1;
    ficha.cerrar();
    try {
        await api.reiniciar(escenario, simulacro ? 50 : 100);
        await cargar();
        const nombre = escenario === "tarde" ? "pico de la tarde" : "pico de la mañana";
        avisar(simulacro ? `Simulacro de colapso: ${nombre} con la mitad de la flota` : `Simulación reiniciada: ${nombre}`);
    } catch (error) {
        avisar(error.message, "error");
    }
}

// Cambiar la ruta simulada = POST /api/reiniciar con su id (misma franja y flota) y
// volver a cargar; después el mapa vuela a la ruta nueva.
async function cambiarRuta(id) {
    detener();
    pagina.generacion += 1;
    ficha.cerrar();
    fichaRed.cerrar();
    try {
        await api.reiniciar(escenarioActivo(), pagina.simulacro ? 50 : 100, id);
        await cargar();
        troncales.elegir(null);
        pestanas.elegir("recorrido");
        encuadrarRuta(vista);
        avisar(`Ahora se simula la ruta ${nombreServicios()}`);
    } catch (error) {
        avisar(error.message, "error");
    }
}
document.getElementById("boton-rutas").addEventListener("click", () => selectorRutas.abrir());

// --- Órdenes del operador: Atender (montículo), Deshacer (Pila) y saltar ---
async function ordenar(accion) {
    if (pagina.ocupado) return;
    pagina.ocupado = true;
    try {
        await accion();
    } catch (error) {
        avisar(error.message, "error");   // el texto lo escribe el Simulador
    } finally {
        pagina.ocupado = false;
    }
}

document.getElementById("boton-atender").addEventListener("click", () => ordenar(async () => {
    const respuesta = await api.atender();
    const anden = vista.ruta.andenes[respuesta.anden_destino];
    avisar(`Expreso despachado hacia ${anden.nombre} (${anden.servicio})`);
    await pintar(respuesta.estado, 0);
}));

document.getElementById("boton-deshacer").addEventListener("click", () => ordenar(async () => {
    const respuesta = await api.deshacer();
    avisar(respuesta.mensaje ?? "No hay nada que deshacer");
    await pintar(respuesta.estado, 0);
}));

document.getElementById("boton-saltar").addEventListener("click", () => ordenar(async () => {
    const estado = await api.avanzar(90);          // 90 ticks = 15 minutos simulados
    capaBuses.vaciar();                            // tras un salto no se anima el recorrido
    await pintar(estado, 0);
    avisar(`Avance rápido: ahora son las ${estado.hora}`);
}));

// --- Eventos de los paneles de sector y esperas ---
document.querySelectorAll("[data-sentido]").forEach((boton) => {
    boton.addEventListener("click", () => {
        pagina.sentidoSector = boton.dataset.sentido;
        llenarSelectoresSector(vista.ruta, pagina.sentidoSector);
        refrescarSector().catch((error) => avisar(error.message, "error"));
    });
});
["sector-desde", "sector-hasta"].forEach((id) => {
    document.getElementById(id).addEventListener("change", () => {
        refrescarSector().catch((error) => avisar(error.message, "error"));
    });
});
document.getElementById("umbral-esperas").addEventListener("input", (evento) => {
    pagina.umbralEsperas = Number(evento.target.value);
    document.getElementById("umbral-valor").textContent = evento.target.value;
    refrescarEsperas().catch((error) => avisar(error.message, "error"));
});

// --- Eventos de la barra superior ---
botonReproducir.addEventListener("click", () => (pagina.reproduciendo ? detener() : reproducir()));
selectorVelocidad.addEventListener("change", () => {
    pagina.ticksPorSegundo = Number(selectorVelocidad.value);
});
document.querySelectorAll("[data-escenario]").forEach((boton) => {
    boton.addEventListener("click", () => reiniciarCon(boton.dataset.escenario, pagina.simulacro));
});
botonSimulacro.addEventListener("click", () => reiniciarCon(escenarioActivo(), !pagina.simulacro));
document.getElementById("boton-reiniciar").addEventListener("click", () => {
    reiniciarCon(escenarioActivo(), pagina.simulacro);
});

// Paneles laterales: la columna izquierda y el modo presentación (solo el mapa).
// Leaflet necesita invalidateSize() para enterarse de que su contenedor cambió;
// por defecto conserva el centro, así lo que se veía queda en el medio del mapa.
const botonRecorrido = document.getElementById("boton-recorrido");
const botonPresentacion = document.getElementById("boton-presentacion");
function alternar(clase, boton) {
    const activo = document.body.classList.toggle(clase);
    boton.setAttribute("aria-pressed", String(clase === "sin-lateral" ? !activo : activo));
    setTimeout(() => vista.mapa.invalidateSize(), 60);
}
botonRecorrido.addEventListener("click", () => alternar("sin-lateral", botonRecorrido));
botonPresentacion.addEventListener("click", () => alternar("modo-presentacion", botonPresentacion));

// Las pestañas Viaje y Alcance viven en la columna izquierda: si estaba oculta
// (o en modo presentación) y se pide un viaje desde la ficha, se vuelve a mostrar.
function mostrarLateral() {
    if (document.body.classList.contains("modo-presentacion")) alternar("modo-presentacion", botonPresentacion);
    if (document.body.classList.contains("sin-lateral")) alternar("sin-lateral", botonRecorrido);
}

// Atajos de teclado (útiles al grabar el video):
//   barra espaciadora = reproducir o pausar; P = modo presentación;
//   E = mostrar u ocultar la columna izquierda; Esc = cerrar la ficha
document.addEventListener("keydown", (evento) => {
    if (evento.target !== document.body) return;   // no interferir al escribir en un control
    if (evento.code === "Space") {
        evento.preventDefault();
        botonReproducir.click();
    } else if (evento.key === "p" || evento.key === "P") {
        botonPresentacion.click();
    } else if (evento.key === "e" || evento.key === "E") {
        botonRecorrido.click();
    } else if (evento.key === "r" || evento.key === "R") {
        selectorRutas.abrir();
    }
});

cargar();
