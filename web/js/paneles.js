// =============================================================================
// paneles.js — escribe los datos de la API en la barra superior y en el panel.
// Regla de seguridad: el texto recibido se escribe con textContent, nunca con
// innerHTML (así nunca se interpreta como HTML).
// =============================================================================

import { crearCodigo } from "./servicios.js";

const formatoEntero = new Intl.NumberFormat("es-CO");
const formatoDecimal = new Intl.NumberFormat("es-CO", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

export const NOMBRE_ESCENARIO = { manana: "Pico de la mañana", tarde: "Pico de la tarde" };

export function escribir(id, texto) {
    document.getElementById(id).textContent = texto;
}

// Reloj y escenario de la barra superior, y el botón activo del selector.
export function pintarReloj(estado) {
    escribir("reloj-hora", estado.hora ?? "--:--:--");
    escribir("reloj-escenario", NOMBRE_ESCENARIO[estado.escenario] ?? "Sin escenario");
    document.querySelectorAll("[data-escenario]").forEach((boton) => {
        boton.classList.toggle("activo", boton.dataset.escenario === estado.escenario);
        boton.setAttribute("aria-pressed", String(boton.dataset.escenario === estado.escenario));
    });
}

// Indicadores generales (salen de estado() y reporte(); el JS solo los formatea).
export function pintarIndicadores(estado, reporte) {
    const esperando = estado.paradas.reduce((suma, p) => suma + p.esperando, 0);
    escribir("kpi-esperando", formatoEntero.format(esperando));
    escribir("kpi-espera", `${formatoDecimal.format(reporte.espera_promedio)} min`);
    escribir("kpi-buses", formatoEntero.format(estado.buses.length));
    escribir("kpi-pendientes", formatoEntero.format(estado.andenes_pendientes));
}

// Aviso flotante que desaparece solo.
export function avisar(texto, tipo = "info") {
    const aviso = document.createElement("div");
    aviso.className = tipo === "error" ? "aviso aviso--error" : "aviso";
    aviso.textContent = texto;
    document.getElementById("avisos").append(aviso);
    setTimeout(() => aviso.remove(), 3500);
}

// --- Panel "Atender ahora" (montículo de máximos) -------------------------------
// Recibe la lista de GET /api/alertas: ya viene en orden de urgencia (la raíz
// del montículo primero). Cada fila: puesto, estación, sentido, detalle y, a la
// derecha, la severidad (en columna, para comparar de un vistazo).
export function pintarAlertas(alertas, alElegir) {
    const lista = document.getElementById("lista-alertas");
    lista.replaceChildren();
    document.getElementById("alertas-vacio").hidden = alertas.length > 0;
    document.getElementById("alertas-columnas").hidden = alertas.length === 0;
    document.getElementById("boton-atender").disabled = alertas.length === 0;

    alertas.forEach((alerta, posicion) => {
        const fila = document.createElement("li");
        fila.className = posicion === 0 ? "alerta alerta--raiz" : "alerta";
        fila.tabIndex = 0;
        fila.title = "Ver en el mapa";

        const puesto = document.createElement("span");
        puesto.className = "alerta__puesto";
        puesto.textContent = String(posicion + 1);

        const cuerpo = document.createElement("div");
        cuerpo.className = "alerta__cuerpo";
        const nombre = document.createElement("p");
        nombre.className = "alerta__nombre";
        const estacion = document.createElement("span");
        estacion.className = "alerta__estacion";
        estacion.textContent = alerta.nombre;
        nombre.append(estacion, crearCodigo(alerta.sentido));
        const detalle = document.createElement("p");
        detalle.className = "alerta__detalle";
        detalle.textContent = `${formatoEntero.format(alerta.esperando)} esperando, ${formatoDecimal.format(alerta.minutos_saturado)} min saturado`;
        const barra = document.createElement("div");
        barra.className = "barra-severidad";
        const relleno = document.createElement("span");
        relleno.style.width = `${Math.min(alerta.severidad / 3, 1) * 100}%`;
        barra.append(relleno);
        cuerpo.append(nombre, detalle, barra);

        // Severidad = personas esperando / capacidad del bus ("buses llenos", el
        // título de la columna). Se lee en columna para comparar de un vistazo.
        const valor = document.createElement("span");
        valor.className = "alerta__cifra";
        valor.textContent = `×${formatoDecimal.format(alerta.severidad)}`;
        valor.title = "Severidad: personas esperando / capacidad del bus";

        fila.append(puesto, cuerpo, valor);
        fila.addEventListener("click", () => alElegir(alerta.anden));
        fila.addEventListener("keydown", (e) => { if (e.key === "Enter") alElegir(alerta.anden); });
        lista.append(fila);
    });
}

export function pintarHistorial(estado) {
    document.getElementById("boton-deshacer").disabled = estado.historial === 0;
}

// --- Panel de sector (árbol de segmentos) ----------------------------------------
// Llena los dos selectores con las estaciones del sentido elegido (ids del anillo).
export function llenarSelectoresSector(ruta, sentido) {
    const andenes = ruta.andenes.filter((a) => a.sentido === sentido);
    ["sector-desde", "sector-hasta"].forEach((id, i) => {
        const selector = document.getElementById(id);
        selector.replaceChildren();
        andenes.forEach((anden) => {
            const opcion = document.createElement("option");
            opcion.value = String(anden.id);
            opcion.textContent = anden.nombre;
            selector.append(opcion);
        });
        selector.value = String(i === 0 ? andenes[0].id : andenes[andenes.length - 1].id);
    });
    document.querySelectorAll("[data-sentido]").forEach((boton) => {
        boton.classList.toggle("activo", boton.dataset.sentido === sentido);
    });
}

export function pintarSector(resultado) {
    escribir("sector-pendientes", formatoEntero.format(resultado.andenes_pendientes));
    const critico = resultado.mas_critico;
    escribir("sector-critico", critico
        ? `${critico.nombre} (×${formatoDecimal.format(critico.severidad)})`
        : "Ninguno, el sector está bajo control");
    document.getElementById("sector-critico").classList.toggle("sector-resultado__nombre--alerta", Boolean(critico));
}

// --- Panel de esperas (AVL) -------------------------------------------------------
// Recibe consultar_esperas(): un resumen por andén y prioridad. Muestra los andenes
// con más pasajeros sobre el umbral como barras apiladas (normales + prioritarios).
export function pintarEsperas(resultado, ruta) {
    escribir("umbral-valor", String(resultado.minimo_minutos));
    escribir("esperas-total", formatoEntero.format(resultado.total));
    const filas = resultado.resumen.filter((f) => f.total > 0)
        .sort((a, b) => b.total - a.total)
        .slice(0, 6);
    const maximo = filas.length ? filas[0].total : 1;
    const lista = document.getElementById("esperas-barras");
    lista.replaceChildren();
    document.getElementById("esperas-vacio").hidden = filas.length > 0;

    filas.forEach((fila) => {
        const anden = ruta.andenes[fila.parada];
        const item = document.createElement("li");
        item.className = "barra-espera";

        const nombre = document.createElement("span");
        nombre.className = "barra-espera__nombre";
        const texto = document.createElement("span");
        texto.className = "barra-espera__texto";
        texto.textContent = anden.nombre;
        nombre.append(texto, crearCodigo(anden.sentido));

        const pista = document.createElement("span");
        pista.className = "barra-espera__pista";
        const normales = document.createElement("span");
        normales.className = "barra-espera__normal";
        normales.style.width = `${(fila.normales / maximo) * 100}%`;
        const prioritarios = document.createElement("span");
        prioritarios.className = "barra-espera__prioritario";
        prioritarios.style.width = `${(fila.prioritarios / maximo) * 100}%`;
        pista.append(normales, prioritarios);

        const valor = document.createElement("span");
        valor.className = "barra-espera__valor";
        valor.textContent = formatoEntero.format(fila.total);
        valor.title = `Peor espera: ${formatoDecimal.format(fila.peor_espera_minutos)} min`;

        item.append(nombre, valor, pista);
        lista.append(item);
    });
}
