from typing import Any

from estructuras.arreglo_dinamico import ArregloDinamico
from estructuras.pila import Pila


def _crear_arreglo(n: int, valor: Any) -> ArregloDinamico:
    """Crea un ArregloDinamico de n posiciones, todas con 'valor'. O(n)."""
    arreglo = ArregloDinamico()
    for _ in range(n):
        arreglo.agregaralfinal(valor)
    return arreglo


def dfs(grafo: Any, origen: int) -> ArregloDinamico:
    """
    Recorrido en profundidad (DFS) desde 'origen'. Devuelve un ArregloDinamico
    con los vértices alcanzables, en el orden en que se visitaron.

    La idea (el laberinto con un hilo): se avanza por un camino hasta el fondo
    y, cuando no hay más salida, se devuelve a la última bifurcación. La Pila
    (LIFO) hace justo eso: lo último que se descubrió es lo primero que se
    explora, así que el recorrido "se hunde" antes de abrirse.

    Se usa una Pila y NO recursión: Python corta la recursión cerca de 1.000
    niveles, y el grafo de servicios de la red tiene 1.448 vértices.

    Contrato del grafo (no importa ninguna clase Grafo, solo la usa):
      - cantidad_vertices() y vecinos(u) -> tuplas (destino, peso).
      - El peso no se usa: DFS solo responde "¿a qué puedo llegar?".

    Un origen inexistente lanza IndexError (sale de visitado.posicion).

    Complejidad: O(V + E). Un vértice puede apilarse más de una vez (si lo
    descubren dos vecinos antes de visitarlo), pero cada arista se mira una
    sola vez, cuando su origen se visita: la pila recibe a lo sumo E + 1
    elementos. Crear 'visitado' cuesta O(V).
    """
    visitado = _crear_arreglo(grafo.cantidad_vertices(), False)
    orden = ArregloDinamico()
    pila = Pila()
    pila.apilar(origen)

    while not pila.esta_vacio():
        u = pila.desapilar()
        if visitado.posicion(u):
            continue                        # Ya visitado: se había apilado dos veces
        visitado.cambiarposicion(u, True)
        orden.agregaralfinal(u)

        aristas = grafo.vecinos(u)
        for i in range(aristas.tamano()):
            v, _peso = aristas.posicion(i)
            if not visitado.posicion(v):
                pila.apilar(v)              # Se visitará antes que lo apilado antes

    return orden


def es_fuertemente_conexo(grafo: Any) -> bool:
    """
    True si desde cualquier vértice se puede llegar a cualquier otro.

    Prueba con dos DFS desde el vértice 0:
      1) en el grafo: ¿0 llega a todos?
      2) en el grafo invertido (grafo.invertido()): ¿todos llegan a 0?
    Si las dos se cumplen, cualquier u llega a cualquier v pasando por 0
    (u -> 0 -> v). Si falla una, hay por lo menos un par sin camino.

    Un grafo vacío se considera fuertemente conexo (no hay ningún par que
    falle). Además de cantidad_vertices() y vecinos(u), el grafo debe tener
    invertido().

    Complejidad: O(V + E): dos DFS y construir el invertido, cada uno O(V + E).
    """
    cantidad = grafo.cantidad_vertices()
    if cantidad == 0:
        return True
    if dfs(grafo, 0).tamano() != cantidad:              # 0 no llega a todos
        return False
    if dfs(grafo.invertido(), 0).tamano() != cantidad:  # no todos llegan a 0
        return False
    return True
