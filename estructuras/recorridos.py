from estructuras.arreglo_dinamico import ArregloDinamico
from estructuras.cola import Cola
from estructuras.pila import Pila

INFINITO = float("inf")


def _crear_arreglo(n, valor):
    """Crea un ArregloDinamico de n posiciones inicializadas con valor."""
    arreglo = ArregloDinamico()
    for _ in range(n):
        arreglo.agregaralfinal(valor)
    return arreglo


def bfs(grafo, origen, limite=None):
    """Recorre el grafo por anchura y devuelve (distancia, predecesor).

    La distancia cuenta aristas, no pesos. Si se indica limite, no expande
    vértices cuya distancia desde el origen sea igual o mayor al límite.

    Complejidad: O(V + E).
    """
    vertices = grafo.cantidad_vertices()
    distancia = _crear_arreglo(vertices, INFINITO)
    predecesor = _crear_arreglo(vertices, -1)

    # Si el origen no existe, cambiarposicion lanza IndexError.
    distancia.cambiarposicion(origen, 0)

    cola = Cola()
    cola.agregar(origen)

    while not cola.esta_vacio():
        u = cola.borrar()

        if limite is not None and distancia.posicion(u) >= limite:
            continue

        vecinos = grafo.vecinos(u)
        for i in range(vecinos.tamano()):
            v, peso = vecinos.posicion(i)

            # Se marca al encolar para evitar descubrirlo más de una vez.
            if distancia.posicion(v) == INFINITO:
                distancia.cambiarposicion(v, distancia.posicion(u) + 1)
                predecesor.cambiarposicion(v, u)
                cola.agregar(v)

    return distancia, predecesor


def reconstruir_camino(pred, dist, destino):
    """Reconstruye el camino desde el origen hasta destino.

    Devuelve un ArregloDinamico vacío si destino no es alcanzable.
    Complejidad: O(longitud del camino).
    """
    if dist.posicion(destino) == INFINITO:
        return ArregloDinamico()

    pila = Pila()
    vertice = destino

    while vertice != -1:
        pila.apilar(vertice)
        vertice = pred.posicion(vertice)

    camino = ArregloDinamico()
    while not pila.esta_vacio():
        camino.agregaralfinal(pila.desapilar())

    return camino
