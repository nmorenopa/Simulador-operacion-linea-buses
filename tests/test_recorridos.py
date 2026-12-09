import pytest

from estructuras.arreglo_dinamico import ArregloDinamico
from estructuras.recorridos import bfs, reconstruir_camino, INFINITO

ARISTAS_EJEMPLO = [
    (0, 1, 4), (0, 2, 2), (1, 3, 5), (2, 1, 1), (2, 3, 8),
    (2, 4, 10), (3, 4, 2), (3, 5, 6), (4, 5, 2)
]


class GrafoFalso:
    """Grafo mínimo para probar BFS sin depender de estructuras.grafo."""

    def __init__(self, n, aristas):
        self._ady = ArregloDinamico()
        for _ in range(n):
            self._ady.agregaralfinal(ArregloDinamico())
        for u, v, peso in aristas:
            self._ady.posicion(u).agregaralfinal((v, peso))

    def cantidad_vertices(self):
        return self._ady.tamano()

    def vecinos(self, u):
        return self._ady.posicion(u)


def test_bfs_desde_cero():
    grafo = GrafoFalso(6, ARISTAS_EJEMPLO)
    distancia, pred = bfs(grafo, 0)

    assert distancia.mostrar() == [0, 1, 1, 2, 2, 3]
    assert pred.mostrar() == [-1, 0, 0, 1, 2, 3]


def test_reconstruir_camino_hasta_f():
    grafo = GrafoFalso(6, ARISTAS_EJEMPLO)
    distancia, pred = bfs(grafo, 0)

    camino = reconstruir_camino(pred, distancia, 5)
    assert camino.mostrar() == [0, 1, 3, 5]


def test_bfs_con_limite_uno():
    grafo = GrafoFalso(6, ARISTAS_EJEMPLO)
    distancia, pred = bfs(grafo, 0, limite=1)

    assert distancia.mostrar() == [0, 1, 1, INFINITO, INFINITO, INFINITO]
    assert pred.mostrar() == [-1, 0, 0, -1, -1, -1]


def test_reconstruir_camino_al_propio_origen():
    grafo = GrafoFalso(6, ARISTAS_EJEMPLO)
    distancia, pred = bfs(grafo, 0)

    assert reconstruir_camino(pred, distancia, 0).mostrar() == [0]


def test_vertice_aislado_no_es_alcanzable():
    grafo = GrafoFalso(7, ARISTAS_EJEMPLO)
    distancia, pred = bfs(grafo, 0)

    assert distancia.posicion(6) == INFINITO
    assert reconstruir_camino(pred, distancia, 6).mostrar() == []


def test_origen_inexistente_lanza_index_error():
    grafo = GrafoFalso(6, ARISTAS_EJEMPLO)

    with pytest.raises(IndexError):
        bfs(grafo, 6)
