from estructuras.arreglo_dinamico import ArregloDinamico
from estructuras.grafo import Grafo
from estructuras.recorridos import bfs, reconstruir_camino
from estructuras.caminos_minimos import dijkstra
from estructuras.conectividad import dfs, es_fuertemente_conexo


ARISTAS_EJEMPLO = [
    (0, 1, 4),
    (0, 2, 2),
    (1, 3, 5),
    (2, 1, 1),
    (2, 3, 8),
    (2, 4, 10),
    (3, 4, 2),
    (3, 5, 6),
    (4, 5, 2),
]


def crear_grafo_ejemplo():
    """Construye el grafo dirigido real usado en la guía.

    Contrato de la guía (§4.1): Grafo(dirigido=True) crea un grafo VACÍO y
    cada agregar_vertice() devuelve el id siguiente (0, 1, 2, ...).
    Después, agregar_arista(origen, destino, peso) agrega cada flecha.
    """
    grafo = Grafo(dirigido=True)

    for _ in range(6):          # vértices A=0 ... F=5
        grafo.agregar_vertice()

    for origen, destino, peso in ARISTAS_EJEMPLO:
        grafo.agregar_arista(origen, destino, peso)

    return grafo


def arreglo_desde(valores):
    arreglo = ArregloDinamico()
    for valor in valores:
        arreglo.agregaralfinal(valor)
    return arreglo


def test_integracion_grafos():
    grafo = crear_grafo_ejemplo()

    # 1 y 2) BFS desde 0 y reconstrucción del camino hasta F (vértice 5).
    dist_bfs, pred_bfs = bfs(grafo, 0)
    camino_bfs = reconstruir_camino(pred_bfs, dist_bfs, 5)

    assert camino_bfs.mostrar() == [0, 1, 3, 5]
    assert dist_bfs.mostrar() == [0, 1, 1, 2, 2, 3]
    assert pred_bfs.mostrar() == [-1, 0, 0, 1, 2, 3]

    # 3) Dijkstra desde la fuente 0 y reconstrucción del camino hasta F.
    fuentes = arreglo_desde([0])
    dist_dijkstra, pred_dijkstra = dijkstra(grafo, fuentes)
    camino_dijkstra = reconstruir_camino(pred_dijkstra, dist_dijkstra, 5)

    assert dist_dijkstra.posicion(5) == 12
    assert camino_dijkstra.mostrar() == [0, 2, 1, 3, 4, 5]

    # 4) BFS minimiza cantidad de aristas; Dijkstra minimiza el peso total.
    assert camino_bfs.tamano() - 1 == 3
    assert camino_dijkstra.tamano() - 1 == 5
    pesos = {(u, v): peso for u, v, peso in ARISTAS_EJEMPLO}
    costo_bfs = sum(pesos[(u, v)] for u, v in zip(camino_bfs.mostrar(), camino_bfs.mostrar()[1:]))
    costo_dijkstra = sum(pesos[(u, v)] for u, v in zip(camino_dijkstra.mostrar(), camino_dijkstra.mostrar()[1:]))
    assert costo_bfs == 15
    assert costo_dijkstra == 12

    # 5) DFS y conectividad fuerte.
    assert dfs(grafo, 0).mostrar() == [0, 2, 4, 5, 3, 1]
    assert es_fuertemente_conexo(grafo) is False

    # 6) Dijkstra con múltiples fuentes [0, 3].
    fuentes = arreglo_desde([0, 3])
    dist_multi, pred_multi = dijkstra(grafo, fuentes)
    assert dist_multi.mostrar() == [0, 3, 2, 0, 2, 4]
    assert pred_multi.mostrar() == [-1, 2, 0, -1, 3, 4]   # tabla A.5 de las guías
