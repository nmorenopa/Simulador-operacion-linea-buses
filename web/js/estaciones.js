// =============================================================================
// estaciones.js — la barra izquierda "Recorrido": las 13 estaciones en orden y el
// estado de sus dos andenes (B28 hacia el norte, F28 hacia el sur).
//
// Cada estación física tiene dos andenes en el anillo de la ruta: el de la
// posición k (sentido B) y el de la posición 25 - k (sentido F), porque el sentido
// F recorre las mismas estaciones al revés. El estado de cada andén (holgado,
// llenándose, saturado, bus en camino) es solo una forma de PINTAR lo que manda
// Python: la severidad y los buses despachados.
// =============================================================================

const formatoEntero = new Intl.NumberFormat("es-CO");

// Estaciones a partir de la ruta: [{ indice, nombre, b: id andén B, f: id andén F }]
export function estacionesDe(ruta) {
    const total = ruta.andenes.length;
    const mitad = total / 2;
    return ruta.andenes.slice(0, mitad).map((anden, k) => ({
        indice: k,
        nombre: anden.nombre,
        b: anden.id,
        f: total - 1 - k,
    }));
}

// Estado de un andén para pintarlo. "camino" gana: ya se está atendiendo.
export function estadoAnden(parada, umbral, conBusEnCamino) {
    if (conBusEnCamino) return { clase: "camino", texto: "Bus en camino" };
    const relativo = parada.severidad / umbral;
    if (relativo >= 1) return { clase: "saturado", texto: "Saturado" };
    if (relativo >= 0.5) return { clase: "medio", texto: "Llenándose" };
    return { clase: "libre", texto: "Holgado" };
}

// Ids de los andenes hacia los que va un expreso (dato de estado().buses).
export function andenesConExpreso(estado) {
    return new Set(estado.buses.filter((b) => b.expreso).map((b) => b.anden_destino));
}

export function crearRecorrido(alElegir) {
    const lista = document.getElementById("lista-estaciones");
    let filas = [];

    // Se arma UNA vez por ruta; después solo se actualizan los números y colores.
    function armar(ruta) {
        lista.replaceChildren();
        filas = estacionesDe(ruta).map((estacion) => {
            const fila = document.createElement("li");
            fila.className = "estacion";
            const boton = document.createElement("button");
            boton.type = "button";
            boton.className = "estacion__boton";

            const linea = document.createElement("span");
            linea.className = "estacion__linea";
            linea.setAttribute("aria-hidden", "true");
            const numero = document.createElement("span");
            numero.className = "estacion__numero";
            numero.textContent = String(estacion.indice + 1);
            linea.append(numero);

            const textos = document.createElement("span");
            textos.className = "estacion__textos";
            const nombre = document.createElement("span");
            nombre.className = "estacion__nombre";
            nombre.textContent = estacion.nombre;
            const andenes = document.createElement("span");
            andenes.className = "estacion__andenes";
            const pastillaB = document.createElement("span");
            const pastillaF = document.createElement("span");
            andenes.append(pastillaB, pastillaF);
            textos.append(nombre, andenes);

            boton.append(linea, textos);
            boton.addEventListener("click", () => alElegir(estacion.indice));
            fila.append(boton);
            lista.append(fila);
            return { fila, pastillaB, pastillaF, estacion };
        });
    }

    function pastilla(elemento, servicio, parada, ruta, expresos) {
        const anden = ruta.andenes[parada.id];
        const estado = estadoAnden(parada, ruta.umbral_saturacion, expresos.has(parada.id));
        elemento.className = `pastilla pastilla--${estado.clase}`;
        // Los andenes de llegada de los portales no reciben pasajeros (supuesto S12)
        const cifra = anden.tipo === "llegada_portal" ? "llegada" : formatoEntero.format(parada.esperando);
        elemento.textContent = `${servicio} · ${cifra}`;
        elemento.title = `${servicio}: ${estado.texto} (${parada.esperando} esperando)`;
    }

    function actualizar(estado, ruta, seleccionada) {
        if (!filas.length) return;
        const expresos = andenesConExpreso(estado);
        filas.forEach(({ fila, pastillaB, pastillaF, estacion }) => {
            pastilla(pastillaB, "B28", estado.paradas[estacion.b], ruta, expresos);
            pastilla(pastillaF, "F28", estado.paradas[estacion.f], ruta, expresos);
            const peor = Math.max(estado.paradas[estacion.b].severidad, estado.paradas[estacion.f].severidad);
            fila.classList.toggle("estacion--saturada", peor >= ruta.umbral_saturacion);
            fila.classList.toggle("estacion--elegida", estacion.indice === seleccionada);
        });
    }

    return { armar, actualizar };
}
