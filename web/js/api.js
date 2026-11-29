// =============================================================================
// api.js — la ÚNICA puerta del navegador hacia el servidor.
// Cada función pide un endpoint de api/main.py y devuelve su JSON. Si el
// servidor responde con error (400, 409…), se lanza un Error con el mensaje
// que escribió el Simulador (campo "detail"), para mostrarlo tal cual.
// =============================================================================

async function pedir(metodo, ruta, cuerpo) {
    const opciones = { method: metodo, headers: {} };
    if (cuerpo !== undefined) {
        opciones.headers["Content-Type"] = "application/json";
        opciones.body = JSON.stringify(cuerpo);
    }
    const respuesta = await fetch(ruta, opciones);
    const datos = await respuesta.json().catch(() => null);
    if (!respuesta.ok) {
        const mensaje = datos && typeof datos.detail === "string"
            ? datos.detail
            : `El servidor respondió ${respuesta.status}`;
        const error = new Error(mensaje);
        error.status = respuesta.status;
        throw error;
    }
    return datos;
}

// --- Consultas (GET): no cambian la simulación ---
export const obtenerEstado = () => pedir("GET", "/api/estado");
export const obtenerReporte = () => pedir("GET", "/api/reporte");
export const obtenerRuta = () => pedir("GET", "/api/ruta");
export const obtenerAlertas = (limite = 5) => pedir("GET", `/api/alertas?limite=${limite}`);
export const obtenerEsperas = (minimo, limite = 10) =>
    pedir("GET", `/api/esperas?minimo=${minimo}&limite=${limite}`);
export const obtenerSector = (desde, hasta) => pedir("GET", `/api/sector?desde=${desde}&hasta=${hasta}`);

// --- Órdenes (POST): cambian la simulación ---
// ticks = cuántos ticks avanzar de una vez (1 por defecto; 90 = 15 minutos)
export const avanzar = (ticks = 1) => pedir("POST", `/api/avanzar?ticks=${ticks}`);
export const pausar = () => pedir("POST", "/api/pausar");
export const reanudar = () => pedir("POST", "/api/reanudar");
export const atender = () => pedir("POST", "/api/atender");
export const deshacer = () => pedir("POST", "/api/deshacer");
// porcentaje_flota < 100 = simulacro de colapso (por ejemplo 50 = la mitad de la flota)
export const reiniciar = (escenario, porcentajeFlota = 100) =>
    pedir("POST", "/api/reiniciar", { escenario, porcentaje_flota: porcentajeFlota });
