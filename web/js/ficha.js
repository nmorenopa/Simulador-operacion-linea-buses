// =============================================================================
// ficha.js — la ficha de UNA estación: datos de sus dos andenes y una animación
// (canvas) de los pasajeros, como en la Fase 1: gris = normal, azul = prioritario.
//
// Todo lo que se anima sale de lo que manda Python en cada tick:
//   - estado.paradas[id]: cuántos esperan y cuántos son prioritarios (la cola);
//   - estado.eventos: cuando un bus ATENDIÓ el andén en este tick, cuántos bajaron,
//     cuántos subieron y cuántos de esos eran prioritarios.
// El JS no decide quién sube: solo dibuja. Como la ColaPrioridad deja subir primero
// a los prioritarios, la cola se dibuja con los azules adelante (junto a la puerta).
// =============================================================================

import * as api from "./api.js";
import { estadoAnden } from "./estaciones.js";
import { codigo, destino, servicio } from "./servicios.js";

const ANCHO = 620;
const ALTO = 300;
const COLOR_NORMAL = "#B9B9B9";        // los mismos colores de la Fase 1 (legacy/app.py)
const COLOR_PRIORITARIO = "#286EFF";
// El bus va del color de su servicio y su texto en negro o blanco para que se lea
// (R12): los dos salen de servicios.js, porque cambian con la ruta simulada.
// Paleta y letras de estilos.css (el canvas no lee las variables del CSS)
const TINTA = "#1f2933";
const GRIS_SENAL = "#5e6a75";
const CONCRETO = "#e6e9ec";
const LETRA_TEXTO = '"Atkinson Hyperlegible Next", "Segoe UI", sans-serif';
const LETRA_SENAL = '"Barlow Semi Condensed", "Segoe UI", sans-serif';
const RADIO = 4.6;
const PASO = 13;                        // separación entre personas en la cola
const FILAS = 4;                        // filas de la cola en cada andén
const X_INICIO_COLA = 46;               // frente de la cola (junto a la puerta del bus)
const COLUMNAS = Math.floor((ANCHO - 40 - X_INICIO_COLA) / PASO);
const CAPACIDAD_VISUAL = FILAS * COLUMNAS;   // máximo de personas dibujadas por andén
const X_PUERTA = 118;
const ANCHO_BUS = 160;
const ALTO_BUS = 32;

const formatoEntero = new Intl.NumberFormat("es-CO");
const formatoDecimal = new Intl.NumberFormat("es-CO", { maximumFractionDigits: 1 });

// Geometría de cada lado. El sentido F es el espejo horizontal del B.
const LADOS = {
    B: { yCola: 38, yCarril: 129, yPuerta: 113, espejo: false },
    F: { yCola: 222, yCarril: 171, yPuerta: 187, espejo: true },
};
// "Andén C17, hacia Portal Suba": se arma al dibujar, con la ruta que corre
const tituloLado = (lado) => `Andén ${codigo(lado)}, hacia ${destino(lado)}`;

const x = (lado, valor) => (LADOS[lado].espejo ? ANCHO - valor : valor);
const facil = (t) => 1 - (1 - t) ** 3;      // frenado suave (ease-out)

function crearLado() {
    return { cola: [], efimeras: [], buses: [], azules: 0, sobrantes: 0, idAnden: null, soloLlegada: false };
}

export function crearFicha({ alCerrar }) {
    const tarjeta = document.getElementById("ficha");
    const lienzo = document.getElementById("ficha-lienzo");
    const ctx = lienzo.getContext("2d");

    // Lienzo nítido en pantallas de alta densidad (retina): más píxeles, mismo tamaño
    const densidad = window.devicePixelRatio || 1;
    lienzo.width = ANCHO * densidad;
    lienzo.height = ALTO * densidad;
    ctx.scale(densidad, densidad);

    const lados = { B: crearLado(), F: crearLado() };
    let estacion = null;
    let ticksDesdeAvl = 0;

    // --- Posición de la persona i de la cola (columna por columna, desde la puerta) ---
    function puesto(lado, i) {
        const columna = Math.floor(i / FILAS);
        const fila = i % FILAS;
        return { x: x(lado, X_INICIO_COLA + columna * PASO), y: LADOS[lado].yCola + fila * PASO };
    }

    function nuevaPersona(lado, prioritario) {
        // Llega caminando desde el fondo del andén
        const inicio = puesto(lado, Math.min(lados[lado].cola.length + 6, CAPACIDAD_VISUAL - 1));
        return { prioritario, x: x(lado, ANCHO - 20), y: inicio.y, alfa: 0 };
    }

    // --- Un tick nuevo para un andén ------------------------------------------------
    function actualizarLado(lado, parada, evento, anden) {
        const datos = lados[lado];
        datos.soloLlegada = anden.tipo === "llegada_portal";

        if (evento) {
            // 1) Llega el bus del tick: entra, se detiene y sale
            datos.buses.push({ inicio: performance.now() });
            // 2) Suben: salen del FRENTE de la cola (primero los azules) hacia la puerta
            const azulesSuben = Math.min(evento.prioritarios_subieron, datos.azules);
            const grisesSuben = Math.min(evento.subieron - evento.prioritarios_subieron,
                                         datos.cola.length - datos.azules);
            const suben = [
                ...datos.cola.splice(0, azulesSuben),
                ...datos.cola.splice(datos.azules - azulesSuben, grisesSuben),
            ];
            datos.azules -= azulesSuben;
            suben.forEach((p, k) => datos.efimeras.push({
                ...p, desdeX: p.x, desdeY: p.y,
                haciaX: x(lado, X_PUERTA + (k % 6) * 6), haciaY: LADOS[lado].yPuerta,
                inicio: performance.now() + 420 + (k % 25) * 18, duracion: 520, tipo: "sube",
            }));
            // 3) Bajan: aparecen en la puerta y se van hacia el andén, desvaneciéndose
            for (let k = 0; k < Math.min(evento.bajaron, 30); k += 1) {
                const desdeX = x(lado, X_PUERTA + (k % 5) * 5);
                datos.efimeras.push({
                    prioritario: false, desdeX, desdeY: LADOS[lado].yPuerta,
                    haciaX: x(lado, 30 + Math.random() * 120), haciaY: LADOS[lado].yCola + Math.random() * 40,
                    inicio: performance.now() + 500 + k * 25, duracion: 900, tipo: "baja",
                });
            }
        }

        // 4) La cola se ajusta a lo que dice Python (llegadas nuevas o salidas)
        const objetivoAzules = Math.min(parada.prioritarios, CAPACIDAD_VISUAL);
        const objetivoGrises = Math.min(parada.esperando - parada.prioritarios, CAPACIDAD_VISUAL - objetivoAzules);
        while (datos.azules < objetivoAzules) {
            datos.cola.splice(datos.azules, 0, nuevaPersona(lado, true));
            datos.azules += 1;
        }
        while (datos.azules > objetivoAzules) {
            datos.cola.splice(datos.azules - 1, 1);
            datos.azules -= 1;
        }
        while (datos.cola.length - datos.azules < objetivoGrises) datos.cola.push(nuevaPersona(lado, false));
        while (datos.cola.length - datos.azules > objetivoGrises) datos.cola.pop();
        datos.sobrantes = parada.esperando - datos.cola.length;
    }

    // --- Dibujo ------------------------------------------------------------------------
    function redondeado(px, py, ancho, alto, radio) {
        ctx.beginPath();
        ctx.roundRect(px, py, ancho, alto, radio);
    }

    function persona(px, py, prioritario, alfa = 1, radio = RADIO) {
        ctx.globalAlpha = alfa;
        ctx.beginPath();
        ctx.arc(px, py, radio, 0, Math.PI * 2);
        ctx.fillStyle = prioritario ? COLOR_PRIORITARIO : COLOR_NORMAL;
        ctx.fill();
        ctx.lineWidth = 1;
        ctx.strokeStyle = "#111";
        ctx.stroke();
        ctx.globalAlpha = 1;
    }

    function fondo() {
        ctx.clearRect(0, 0, ANCHO, ALTO);
        // Vía (carriles exclusivos)
        ctx.fillStyle = TINTA;
        ctx.fillRect(0, 106, ANCHO, 88);
        ctx.setLineDash([16, 12]);
        ctx.strokeStyle = "rgb(255 255 255 / 45%)";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(0, 150);
        ctx.lineTo(ANCHO, 150);
        ctx.stroke();
        ctx.setLineDash([]);
        // Andenes
        for (const lado of ["B", "F"]) {
            const y = lado === "B" ? 12 : 196;
            ctx.fillStyle = CONCRETO;
            redondeado(6, y, ANCHO - 12, 92, 4);
            ctx.fill();
            ctx.fillStyle = "#f2c94c";                       // borde amarillo de seguridad
            ctx.fillRect(6, lado === "B" ? y + 88 : y, ANCHO - 12, 4);
            ctx.fillStyle = GRIS_SENAL;
            ctx.font = `600 12px ${LETRA_TEXTO}`;
            ctx.textAlign = LADOS[lado].espejo ? "right" : "left";
            ctx.fillText(tituloLado(lado), x(lado, 16), lado === "B" ? y + 16 : y + 86);
            // Flecha del sentido en la vía
            ctx.fillStyle = "rgb(255 255 255 / 35%)";
            ctx.font = `700 13px ${LETRA_TEXTO}`;
            ctx.textAlign = "center";
            ctx.fillText(lado === "B" ? "→  →  →" : "←  ←  ←", ANCHO / 2 + 130, LADOS[lado].yCarril + 5);
        }
    }

    function bus(lado, b, ahora) {
        const t = ahora - b.inicio;
        const parada = x(lado, X_PUERTA - 40);
        const entrada = LADOS[lado].espejo ? ANCHO + 40 : -ANCHO_BUS - 40;
        const salida = LADOS[lado].espejo ? -ANCHO_BUS - 40 : ANCHO + 40;
        let pos;
        if (t < 450) pos = entrada + (parada - entrada) * facil(t / 450);
        else if (t < 1500) pos = parada;
        else pos = parada + (salida - parada) * ((t - 1500) / 650) ** 2;
        const izquierda = LADOS[lado].espejo ? pos - ANCHO_BUS : pos;
        const arriba = LADOS[lado].yCarril - ALTO_BUS / 2;
        ctx.fillStyle = "rgb(0 0 0 / 25%)";
        redondeado(izquierda + 2, arriba + 3, ANCHO_BUS, ALTO_BUS, 7);
        ctx.fill();
        ctx.fillStyle = servicio(lado).color;
        redondeado(izquierda, arriba, ANCHO_BUS, ALTO_BUS, 5);
        ctx.fill();
        ctx.fillStyle = "rgb(255 255 255 / 75%)";                // ventanas
        for (let k = 0; k < 7; k += 1) ctx.fillRect(izquierda + 10 + k * 21, arriba + 6, 15, 10);
        ctx.fillStyle = servicio(lado).texto;
        ctx.font = `700 12px ${LETRA_SENAL}`;
        ctx.textAlign = "center";
        ctx.fillText(codigo(lado), izquierda + ANCHO_BUS / 2, arriba + 28);
        return t < 2150;                                         // ¿sigue en pantalla?
    }

    function cuadro(ahora) {
        if (estacion !== null && !tarjeta.hidden) {
            fondo();
            for (const lado of ["B", "F"]) {
                const datos = lados[lado];
                datos.buses = datos.buses.filter((b) => bus(lado, b, ahora));
                // Cola: cada persona se desliza hacia su puesto
                datos.cola.forEach((p, i) => {
                    const destino = puesto(lado, i);
                    p.x += (destino.x - p.x) * 0.16;
                    p.y += (destino.y - p.y) * 0.16;
                    p.alfa = Math.min(1, p.alfa + 0.08);
                    persona(p.x, p.y, p.prioritario, p.alfa);
                });
                // Los que suben o bajan en este momento
                datos.efimeras = datos.efimeras.filter((p) => {
                    const t = (ahora - p.inicio) / p.duracion;
                    if (t < 0) {
                        persona(p.desdeX, p.desdeY, p.prioritario, p.tipo === "sube" ? 1 : 0);
                        return true;
                    }
                    if (t >= 1) return false;
                    const avance = facil(t);
                    const px = p.desdeX + (p.haciaX - p.desdeX) * avance;
                    const py = p.desdeY + (p.haciaY - p.desdeY) * avance;
                    persona(px, py, p.prioritario, p.tipo === "sube" ? 1 - t * 0.6 : 1 - t, RADIO);
                    return true;
                });
                // "+N" cuando hay más personas de las que caben dibujadas
                if (datos.sobrantes > 0) {
                    ctx.fillStyle = TINTA;
                    ctx.font = `700 16px ${LETRA_SENAL}`;
                    ctx.textAlign = LADOS[lado].espejo ? "left" : "right";
                    ctx.fillText(`+${formatoEntero.format(datos.sobrantes)}`, x(lado, ANCHO - 14), LADOS[lado].yCola + 3 * PASO + 4);
                }
                if (datos.soloLlegada) {
                    ctx.fillStyle = GRIS_SENAL;
                    ctx.font = `13px ${LETRA_TEXTO}`;
                    ctx.textAlign = "center";
                    ctx.fillText("Andén de llegada: aquí solo se baja la gente", ANCHO / 2, LADOS[lado].yCola + 22);
                }
            }
        }
        requestAnimationFrame(cuadro);
    }
    requestAnimationFrame(cuadro);

    // --- Datos en texto (tarjetas de cada andén) ------------------------------------
    function escribirAnden(elemento, parada, anden, ruta, expresos) {
        const estado = estadoAnden(parada, ruta.umbral_saturacion, expresos.has(parada.id));
        elemento.dataset.estado = estado.clase;
        elemento.querySelector('[data-campo="esperando"]').textContent =
            anden.tipo === "llegada_portal" ? "—" : `${formatoEntero.format(parada.esperando)} esperando`;
        elemento.querySelector('[data-campo="detalle"]').textContent = anden.tipo === "llegada_portal"
            ? "Solo descenso"
            : `${formatoEntero.format(parada.prioritarios)} prioritarios, ×${formatoDecimal.format(parada.severidad)} buses llenos`;
        elemento.querySelector('[data-campo="estado"]').textContent = estado.texto;
    }

    async function escribirAvl(ruta) {
        // Índice de esperas (AVL): resumen de TODOS los que ya abordaron (umbral 0)
        const resumen = (await api.obtenerEsperas(0, 0)).resumen;
        const b = resumen[estacion.b];
        const f = resumen[estacion.f];
        const peor = (fila) => (fila.peor_espera_minutos === null ? "–" : `${formatoDecimal.format(fila.peor_espera_minutos)} min`);
        document.getElementById("ficha-avl").textContent =
            `Abordaron aquí, según el índice AVL: hacia ${destino("B")}, ${formatoEntero.format(b.total)} (peor espera ${peor(b)}); ` +
            `hacia ${destino("F")}, ${formatoEntero.format(f.total)} (peor espera ${peor(f)}).`;
    }

    function actualizar(estado, ruta) {
        if (estacion === null) return;
        const expresos = new Set(estado.buses.filter((b) => b.expreso).map((b) => b.anden_destino));
        const eventos = new Map(estado.eventos.map((e) => [e.parada, e]));
        for (const [lado, id] of [["B", estacion.b], ["F", estacion.f]]) {
            actualizarLado(lado, estado.paradas[id], eventos.get(id), ruta.andenes[id]);
        }
        escribirAnden(document.getElementById("ficha-anden-b"), estado.paradas[estacion.b], ruta.andenes[estacion.b], ruta, expresos);
        escribirAnden(document.getElementById("ficha-anden-f"), estado.paradas[estacion.f], ruta.andenes[estacion.f], ruta, expresos);
        ticksDesdeAvl += 1;
        if (ticksDesdeAvl >= 6) {
            ticksDesdeAvl = 0;
            escribirAvl(ruta).catch(() => {});
        }
    }

    function abrir(nuevaEstacion, estado, ruta) {
        estacion = nuevaEstacion;
        lados.B = crearLado();
        lados.F = crearLado();
        const anden = ruta.andenes[estacion.b];
        document.getElementById("ficha-nombre").textContent = estacion.nombre;
        document.getElementById("ficha-tipo").textContent =
            // es_portal marca los EXTREMOS de la ruta (en algunas rutas no son portales)
            `${anden.es_portal ? "Extremo de la ruta, estación" : "Estación"} ${estacion.indice + 1} de ${ruta.andenes.length / 2}`;
        tarjeta.hidden = false;
        tarjeta.classList.remove("ficha--entra");
        void tarjeta.offsetWidth;                   // reinicia la animación de entrada del CSS
        tarjeta.classList.add("ficha--entra");
        // La cola inicial aparece de una vez (sin "llegar caminando")
        actualizar(estado, ruta);
        for (const lado of ["B", "F"]) {
            lados[lado].cola.forEach((p, i) => Object.assign(p, puesto(lado, i), { alfa: 1 }));
        }
        ticksDesdeAvl = 0;
        escribirAvl(ruta).catch(() => {});
    }

    function cerrar() {
        estacion = null;
        tarjeta.hidden = true;
        alCerrar();
    }

    document.getElementById("ficha-cerrar").addEventListener("click", cerrar);
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && estacion !== null) cerrar();
    });

    return {
        abrir,
        actualizar,
        cerrar,
        indice: () => (estacion === null ? null : estacion.indice),
    };
}
