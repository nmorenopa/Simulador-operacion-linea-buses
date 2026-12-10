// =============================================================================
// texto.js — texto seguro para las etiquetas de Leaflet.
//
// Si a Leaflet se le pasa una cadena (bindTooltip, setContent...), la mete en la
// página con innerHTML, es decir, como HTML. La regla del proyecto es escribir
// lo que llega de la API con textContent. Por eso a Leaflet se le pasa un
// <span> ya escrito con textContent: así lo agrega como un elemento, sin
// interpretar nada como HTML.
// =============================================================================

export function enTexto(texto) {
    const span = document.createElement("span");
    span.textContent = texto;
    return span;
}
