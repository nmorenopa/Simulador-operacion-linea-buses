import pytest

from estructuras.arreglo_dinamico import ArregloDinamico
from estructuras.caminos_minimos import INFINITO, dijkstra


# --------------------------------------------------
# GRAFO FALSO (contrato mínimo, copiado de la guía A.6)
# --------------------------------------------------

ARISTAS_EJEMPLO = [(0,1,4),(0,2,2),(1,3,5),(2,1,1),(2,3,8),(2,4,10),(3,4,2),(3,5,6),(4,5,2)]
# A=0, B=1, C=2, D=3, E=4, F=5


class GrafoFalso:
    """Solo para pruebas: cumple el contrato mínimo."""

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


# --------------------------------------------------
# AYUDAS DE LOS TESTS (no usan código de Santiago)
# --------------------------------------------------

def _fuentes(*vertices):
    """Arma el ArregloDinamico de fuentes que pide dijkstra."""
    fuentes = ArregloDinamico()
    for v in vertices:
        fuentes.agregaralfinal(v)
    return fuentes


def _camino_a_mano(pred, destino):
    """Sigue pred desde el destino hasta un -1 y lo voltea: fuente -> destino."""
    camino = []
    v = destino
    while v != -1:                 # No "while v:": el 0 es un vértice válido
        camino.insert(0, v)
        v = pred.posicion(v)
    return camino


# --------------------------------------------------
# CASOS DE LA GUÍA (B.3)
# --------------------------------------------------

def test_ejemplo_una_fuente():
    dist, pred = dijkstra(GrafoFalso(6, ARISTAS_EJEMPLO), _fuentes(0))
    assert dist.mostrar() == [0, 3, 2, 8, 10, 12]
    assert pred.mostrar() == [-1, 2, 0, 1, 3, 4]


def test_camino_a_f_siguiendo_pred():
    dist, pred = dijkstra(GrafoFalso(6, ARISTAS_EJEMPLO), _fuentes(0))
    assert _camino_a_mano(pred, 5) == [0, 2, 1, 3, 4, 5]   # A C B D E F
    assert dist.posicion(5) == 12                          # 12 minutos


def test_varias_fuentes():
    dist, pred = dijkstra(GrafoFalso(6, ARISTAS_EJEMPLO), _fuentes(0, 3))
    assert dist.mostrar() == [0, 3, 2, 0, 2, 4]
    assert pred.mostrar() == [-1, 2, 0, -1, 3, 4]


def test_vertice_aislado():
    # Mismo ejemplo con un vértice 6 que no tiene aristas
    dist, pred = dijkstra(GrafoFalso(7, ARISTAS_EJEMPLO), _fuentes(0))
    assert dist.posicion(6) == INFINITO
    assert pred.posicion(6) == -1


def test_aristas_paralelas_queda_la_menor():
    dist, pred = dijkstra(GrafoFalso(2, [(0, 1, 5), (0, 1, 2)]), _fuentes(0))
    assert dist.posicion(1) == 2
    assert pred.posicion(1) == 0


def test_arista_peso_cero():
    dist, pred = dijkstra(GrafoFalso(3, [(0, 1, 0), (1, 2, 3)]), _fuentes(0))
    assert dist.mostrar() == [0, 0, 3]
    assert pred.mostrar() == [-1, 0, 1]


def test_un_solo_vertice_sin_aristas():
    dist, pred = dijkstra(GrafoFalso(1, []), _fuentes(0))
    assert dist.mostrar() == [0]
    assert pred.mostrar() == [-1]


def test_fuente_inexistente_lanza_index_error():
    grafo = GrafoFalso(6, ARISTAS_EJEMPLO)
    with pytest.raises(IndexError):
        dijkstra(grafo, _fuentes(99))
    with pytest.raises(IndexError):
        dijkstra(grafo, _fuentes(-1))   # -1 no es vértice (es el "sin predecesor")


# --------------------------------------------------
# CASOS EXTRA
# --------------------------------------------------

def test_sin_fuentes_lanza_value_error():
    with pytest.raises(ValueError):
        dijkstra(GrafoFalso(6, ARISTAS_EJEMPLO), _fuentes())


def test_varias_fuentes_saber_de_que_portal_viene():
    # Siguiendo pred hasta el -1 se llega a la fuente (portal) más cercana
    dist, pred = dijkstra(GrafoFalso(6, ARISTAS_EJEMPLO), _fuentes(0, 3))
    assert _camino_a_mano(pred, 5)[0] == 3     # F sale desde D
    assert _camino_a_mano(pred, 1)[0] == 0     # B sale desde A


def test_destinos_inalcanzables_desde_un_sumidero():
    # Desde F (5) no sale ninguna arista: todos los demás quedan en INFINITO
    dist, pred = dijkstra(GrafoFalso(6, ARISTAS_EJEMPLO), _fuentes(5))
    assert dist.mostrar() == [INFINITO] * 5 + [0]
    assert pred.mostrar() == [-1] * 6


def test_fuente_repetida_no_cambia_el_resultado():
    dist, pred = dijkstra(GrafoFalso(6, ARISTAS_EJEMPLO), _fuentes(0, 0))
    assert dist.mostrar() == [0, 3, 2, 8, 10, 12]
    assert pred.mostrar() == [-1, 2, 0, 1, 3, 4]


def test_no_modifica_los_vecinos_del_grafo():
    grafo = GrafoFalso(6, ARISTAS_EJEMPLO)
    antes = [grafo.vecinos(u).mostrar() for u in range(6)]
    dijkstra(grafo, _fuentes(0))
    assert [grafo.vecinos(u).mostrar() for u in range(6)] == antes
