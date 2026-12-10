// =============================================================================
// rutas.js — el selector de la ruta que se simula (etapa 5.4).
//
// La lista sale de GET /api/rutas: 38 rutas de la red (el B28/F28 de la Fase 2
// y 37 más), cada una con sus dos servicios, sus colores y las troncales donde
// para. Al elegir una, main.js reinicia la simulación con ella
// (POST /api/reiniciar {"ruta": id}). El JS no decide nada: solo filtra la
// lista que ya llegó (por texto o por troncal) y avisa cuál se eligió.
//
// Es un <dialog>: con showModal() el navegador lo pone encima de todo, deja el
// resto de la página inactivo, lleva el foco adentro y lo cierra con Esc.
// =============================================================================

import { crearCodigoCon, nombreCorto } from "./servicios.js";

// Para buscar sin importar tildes ni mayúsculas: "Américas" y "americas" coinciden.
// normalize("NFD") separa la tilde de su letra y la expresión regular la quita.
const simple = (texto) => texto.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

const GRUPOS = [
    { tipo: "troncal", titulo: "Troncales" },
    { tipo: "facil", titulo: "Rutas fáciles (paran en todas las estaciones)" },
];

export function crearSelectorRutas({ alElegir, nombreDeZona }) {
    const dialogo = document.getElementById("rutas");
    const buscar = document.getElementById("rutas-buscar");
    const lista = document.getElementById("rutas-lista");
    const vacio = document.getElementById("rutas-vacio");
    const filtro = document.getElementById("rutas-filtro");
    const filtroTexto = document.getElementById("rutas-filtro-texto");

    let rutas = [];
    let actual = null;
    let zona = null;          // troncal por la que se filtra (o null = todas)

    document.getElementById("rutas-cerrar").addEventListener("click", () => dialogo.close());
    document.getElementById("rutas-todas").addEventListener("click", () => {
        zona = null;
        pintar();
        buscar.focus();
    });
    buscar.addEventListener("input", pintar);
    // Clic en el fondo oscuro (fuera de la caja): el clic llega al propio <dialog>
    dialogo.addEventListener("click", (evento) => {
        if (evento.target === dialogo) dialogo.close();
    });

    // Se llama al cargar con la lista de /api/rutas y el id de la que corre
    function usar(lista, idActual) {
        rutas = lista;
        actual = idActual;
    }

    // zonaInicial: abrir ya filtrado por una troncal (desde el selector de troncales)
    function abrir(zonaInicial = null) {
        zona = zonaInicial;
        buscar.value = "";
        pintar();
        dialogo.showModal();
        buscar.focus();
    }

    const deLaZona = (ruta) => zona === null || ruta.zonas.includes(zona);
    function coincide(ruta, texto) {
        if (!texto) return true;
        const campos = [ruta.desde, ruta.hasta, ...ruta.servicios.map((s) => s.codigo)];
        return campos.some((campo) => simple(campo).includes(texto));
    }

    function pintar() {
        const texto = simple(buscar.value.trim());
        filtro.hidden = zona === null;
        if (zona !== null) filtroTexto.textContent = `Rutas que paran en la troncal ${zona}, ${nombreDeZona(zona)}.`;

        lista.replaceChildren();
        let total = 0;
        GRUPOS.forEach((grupo) => {
            const delGrupo = rutas.filter((r) => r.tipo === grupo.tipo && deLaZona(r) && coincide(r, texto));
            if (delGrupo.length === 0) return;
            total += delGrupo.length;
            const titulo = document.createElement("h3");
            titulo.className = "rutas__grupo";
            titulo.textContent = `${grupo.titulo}: ${delGrupo.length}`;
            const items = document.createElement("ul");
            items.className = "rutas__items";
            delGrupo.forEach((ruta) => items.append(item(ruta)));
            lista.append(titulo, items);
        });
        vacio.hidden = total > 0;
        if (total === 0) {
            vacio.textContent = texto
                ? `Ninguna ruta coincide con «${buscar.value.trim()}».`
                : "Ninguna ruta para en esta troncal.";
        }
    }

    // Una fila: las fichas de los dos servicios, de dónde a dónde va y cuántas estaciones
    function item(ruta) {
        const fila = document.createElement("li");
        const boton = document.createElement("button");
        boton.type = "button";
        boton.className = "ruta";
        boton.dataset.ruta = ruta.id;

        const codigos = document.createElement("span");
        codigos.className = "ruta__codigos";
        const [ida, regreso] = ruta.servicios;
        codigos.append(crearCodigoCon(ida));
        if (regreso.codigo !== ida.codigo) codigos.append(crearCodigoCon(regreso));

        const nombre = document.createElement("span");
        nombre.className = "ruta__nombre";
        nombre.textContent = `${nombreCorto(ruta.desde)} – ${nombreCorto(ruta.hasta)}`;

        const detalle = document.createElement("span");
        detalle.className = "ruta__detalle";
        const esActual = ruta.id === actual;
        detalle.textContent = esActual ? "En simulación ahora" : `${ruta.num_estaciones} estaciones`;
        if (esActual) {
            boton.setAttribute("aria-current", "true");
            boton.classList.add("ruta--actual");
        }

        boton.append(codigos, nombre, detalle);
        boton.addEventListener("click", () => {
            dialogo.close();
            if (!esActual) alElegir(ruta.id);
        });
        fila.append(boton);
        return fila;
    }

    // La ruta de la red que usa un servicio (por su código), para "Simular esta ruta"
    // en la ficha de una estación. null si ese servicio no se puede simular.
    function rutaDelServicio(codigoServicio) {
        return rutas.find((r) => r.servicios.some((s) => s.codigo === codigoServicio)) ?? null;
    }

    const cuantasEnZona = (z) => rutas.filter((r) => r.zonas.includes(z)).length;

    return { usar, abrir, rutaDelServicio, cuantasEnZona, actual: () => actual };
}
