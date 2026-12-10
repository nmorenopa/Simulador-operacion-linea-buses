// =============================================================================
// troncales.js — selector de troncales sobre el mapa.
//
// Una ficha por troncal: la letra de su zona en su color, como en los planos de
// TransMilenio. Al elegir una, las demás se vuelven casi transparentes (red.js) y
// el mapa se acerca a ella. Tocar otra vez la misma, o "Ver todas", las devuelve.
//
// La simulación en vivo es la del B28/F28: sus buses se ven siempre. La nota dice
// si pasa por la troncal elegida y en cuántas de sus estaciones para.
// =============================================================================

// Nombre y color de texto de cada zona, copiados de datos/red_troncal.json ("zonas").
// La API manda de cada estación solo la letra y el color de su zona, no el nombre.
const ZONAS = {
    A: { nombre: "Caracas", texto: "#ffffff" },
    B: { nombre: "AutoNorte", texto: "#000000" },
    C: { nombre: "Avenida Suba", texto: "#000000" },
    D: { nombre: "Calle 80", texto: "#ffffff" },
    E: { nombre: "NQS Central", texto: "#000000" },
    F: { nombre: "Américas y Calle 13", texto: "#ffffff" },
    G: { nombre: "NQS Sur", texto: "#000000" },
    H: { nombre: "Caracas Sur", texto: "#000000" },
    J: { nombre: "Eje Ambiental", texto: "#000000" },
    K: { nombre: "Calle 26", texto: "#000000" },
    L: { nombre: "Carrera 10", texto: "#000000" },
};

export const nombreDe = (zona) => (ZONAS[zona] ? ZONAS[zona].nombre : `Zona ${zona}`);

// Une una lista como en español: "A, B y C" (Intl.ListFormat lo trae el navegador)
const enLista = new Intl.ListFormat("es", { type: "conjunction" });

export function crearTroncales({ capaRed, alVerRutas = () => {}, codigos = () => "B28/F28", cuantasRutas = () => 0 }) {
    const caja = document.getElementById("troncales");
    const fichas = document.getElementById("troncales-fichas");
    const detalle = document.getElementById("troncales-detalle");
    const titulo = document.getElementById("troncales-nombre");
    const nota = document.getElementById("troncales-nota");
    document.getElementById("troncales-todas").addEventListener("click", () => elegir(null));
    // "Simular una ruta de aquí": abre el selector de rutas filtrado por esta troncal
    document.getElementById("troncales-rutas").addEventListener("click", () => alVerRutas(elegida));

    let porZona = new Map();       // zona -> { color, estaciones, paradasFB28 }
    let zonasFB28 = new Set();     // troncales por las que pasa el FB28 (pare o no)
    let elegida = null;

    // Se llama al cargar y al cambiar de escenario, con la red y la ruta nuevas.
    function usar(red, ruta) {
        porZona = new Map();
        red.estaciones.forEach((e) => {
            if (!porZona.has(e.zona)) porZona.set(e.zona, { color: e.color, estaciones: 0, paradasFB28: 0 });
            porZona.get(e.zona).estaciones += 1;
        });

        // Dónde corre la simulación: las 13 paradas del FB28 (un sentido basta) y las
        // estaciones por las que pasa entre una y otra (el mismo trazo de los buses)
        const paradas = ruta.andenes.slice(0, ruta.andenes.length / 2);
        zonasFB28 = new Set();
        paradas.forEach((anden, k) => {
            const estacion = capaRed.porNombre(anden.nombre);
            if (estacion) porZona.get(estacion.zona).paradasFB28 += 1;
            if (k > 0) (capaRed.trazo(paradas[k - 1].nombre, anden.nombre) || []).forEach((e) => zonasFB28.add(e.zona));
        });

        fichas.replaceChildren();
        [...porZona.keys()].sort().forEach((zona) => {
            const boton = document.createElement("button");
            boton.type = "button";
            boton.className = "codigo codigo--boton codigo--zona";
            boton.dataset.zona = zona;
            boton.textContent = zona;
            boton.style.background = porZona.get(zona).color;
            boton.style.color = ZONAS[zona] ? ZONAS[zona].texto : "#000000";
            boton.title = `Troncal ${zona}, ${nombreDe(zona)}`;
            boton.setAttribute("aria-label", boton.title);
            boton.setAttribute("aria-pressed", "false");
            boton.addEventListener("click", () => elegir(elegida === zona ? null : zona));
            fichas.append(boton);
        });

        // Si la troncal elegida ya no existe en el escenario nuevo, se vuelve a ver todo
        if (elegida !== null && !porZona.has(elegida)) elegida = null;
        pintar();
    }

    function elegir(zona) {
        elegida = zona;
        capaRed.elegirTroncal(zona);
        pintar();
    }

    function pintar() {
        fichas.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.zona === elegida)));
        caja.classList.toggle("troncales--eligiendo", elegida !== null);
        detalle.hidden = elegida === null;
        if (elegida === null) return;

        const datos = porZona.get(elegida);
        titulo.textContent = `${nombreDe(elegida)}: ${datos.estaciones} estaciones`;
        // zonasFB28 y paradasFB28 son de la ruta que se simula ahora (el FB28 o la elegida)
        const ruta = codigos();
        const por = enLista.format([...zonasFB28].map(nombreDe));
        const otras = cuantasRutas(elegida);
        if (datos.paradasFB28 > 0) {
            const cuantas = datos.paradasFB28 === 1 ? "1 de sus estaciones" : `${datos.paradasFB28} de sus estaciones`;
            nota.textContent = `Aquí corre la simulación en vivo: el ${ruta} para en ${cuantas}.`;
        } else if (zonasFB28.has(elegida)) {
            nota.textContent = `El ${ruta} pasa por aquí sin parar: sus buses se ven en el mapa.`;
        } else {
            nota.textContent = `La simulación en vivo (${ruta}) va por ${por}. Aquí paran ${otras} rutas que se pueden simular.`;
        }
    }

    return { usar, elegir };
}
