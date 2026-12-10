// =============================================================================
// servicios.js — los dos servicios de la ruta que se está simulando: B28 y F28,
// C17 y H17, la fácil 2 en sus dos sentidos...
//
// En el anillo de andenes, la primera mitad es el sentido "B" (ida) y la segunda
// el "F" (regreso). Esas dos letras son solo los nombres INTERNOS de los sentidos;
// lo que se muestra es el código real de cada servicio, que llega en
// ruta.andenes[i].servicio (GET /api/ruta), y su color, que llega en /api/rutas.
//
// Todos los módulos piden aquí el código, el destino y el color de un sentido, en
// vez de tener "B28" escrito a mano. Al cambiar de ruta basta con llamar usarRuta.
// =============================================================================

// Mientras carga la primera vez: los del FB28, la ruta con la que arranca la API
const actual = {
    B: { codigo: "B28", destino: "Portal Norte", color: "#80ba27", texto: "#000000" },
    F: { codigo: "F28", destino: "Portal Américas", color: "#dd0615", texto: "#ffffff" },
};
let rutaActual = null;   // la entrada de /api/rutas de la ruta que corre (o null)

// "Portal Norte - Unicervantes" -> "Portal Norte". Los nombres oficiales suman el
// patrocinador tras un guion; para botones y leyendas basta la primera parte.
export function nombreCorto(nombre) {
    return nombre.split(/\s[-–]\s/)[0];
}

// Se llama cada vez que llega una ruta nueva (al cargar, al reiniciar o al cambiar
// de ruta). entrada = su fila de GET /api/rutas, con los colores de los servicios.
export function usarRuta(ruta, entrada) {
    const total = ruta.andenes.length;
    const mitad = total / 2;
    // Primer y último andén de cada sentido: el código sale del primero y el destino
    // es el último (la llegada)
    const lados = { B: [0, mitad - 1], F: [mitad, total - 1] };
    Object.entries(lados).forEach(([sentido, [primero, ultimo]], k) => {
        const codigo = ruta.andenes[primero].servicio ?? `${sentido}${ruta.numero_ruta}`;
        const datos = entrada ? entrada.servicios[k] : null;
        actual[sentido] = {
            codigo,
            destino: nombreCorto(ruta.andenes[ultimo].nombre),
            color: datos ? datos.color : actual[sentido].color,
            texto: datos ? datos.color_texto : actual[sentido].texto,
        };
    });
    rutaActual = entrada;

    // Los colores van a variables de CSS: todo lo que use .codigo--b, .bus--b,
    // .muestra-bus--b... cambia de color solo, sin tocar cada elemento
    const raiz = document.documentElement.style;
    raiz.setProperty("--servicio-b", actual.B.color);
    raiz.setProperty("--servicio-b-texto", actual.B.texto);
    raiz.setProperty("--servicio-f", actual.F.color);
    raiz.setProperty("--servicio-f-texto", actual.F.texto);
    pintarTextos(ruta);
}

export const servicio = (sentido) => actual[sentido === "F" ? "F" : "B"];
export const codigo = (sentido) => servicio(sentido).codigo;
export const destino = (sentido) => servicio(sentido).destino;
export const entradaActual = () => rutaActual;

// "C17/H17"; en las rutas fáciles el código es el mismo en los dos sentidos: "Fácil 2"
export function nombreServicios() {
    return actual.B.codigo === actual.F.codigo ? `Fácil ${actual.B.codigo}` : `${actual.B.codigo}/${actual.F.codigo}`;
}

// Ficha de servicio de un sentido (como en los ruteros): el código en su color.
export function crearCodigo(sentido) {
    const ficha = document.createElement("span");
    ficha.className = sentido === "F" ? "codigo codigo--f" : "codigo codigo--b";
    ficha.textContent = codigo(sentido);
    return ficha;
}

// Ficha con los colores que manda el dato (para las listas de rutas de la red)
export function crearCodigoCon(datos) {
    const ficha = document.createElement("span");
    ficha.className = "codigo";
    ficha.textContent = datos.codigo;
    ficha.style.background = datos.color;
    ficha.style.color = datos.color_texto;
    return ficha;
}

// Los textos fijos de la página que nombran la ruta: título, leyenda, ficha de la
// estación, panorama por sector y cabecera del Recorrido. Siempre con textContent.
function pintarTextos(ruta) {
    const etiqueta = nombreServicios();
    document.title = `Simulador TransMilenio: ruta ${etiqueta} y red troncal`;
    escribir("marca-sub", `Ruta ${etiqueta} en vivo y red troncal`);

    for (const sentido of ["B", "F"]) {
        const letra = sentido.toLowerCase();
        escribir(`leyenda-bus-${letra}`, `Bus ${codigo(sentido)}, hacia ${destino(sentido)}`);
        escribir(`ficha-codigo-${letra}`, codigo(sentido));
        escribir(`ficha-destino-${letra}`, `hacia ${destino(sentido)}`);
        escribir(`sector-codigo-${letra}`, codigo(sentido));
        escribir(`sector-destino-${letra}`, `hacia ${destino(sentido)}`);
        const boton = document.querySelector(`[data-sentido="${sentido}"]`);
        if (boton) boton.title = `Sector del ${codigo(sentido)}, hacia ${destino(sentido)}`;
    }

    // Cabecera del Recorrido: las fichas de los dos servicios y de dónde a dónde va
    const fichas = document.getElementById("ruta-codigos");
    if (fichas) {
        fichas.replaceChildren(crearCodigo("B"));
        if (actual.F.codigo !== actual.B.codigo) fichas.append(crearCodigo("F"));
    }
    const mitad = ruta.andenes.length / 2;
    escribir("ruta-nombre", `${nombreCorto(ruta.andenes[0].nombre)} – ${nombreCorto(ruta.andenes[mitad - 1].nombre)}`);
    escribir("recorrido-sub", `Sus ${mitad} estaciones, con un andén por sentido. Toca una para ver su detalle.`);
}

function escribir(id, texto) {
    const elemento = document.getElementById(id);
    if (elemento) elemento.textContent = texto;
}
