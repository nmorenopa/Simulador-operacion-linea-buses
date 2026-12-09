import pytest

from estructuras.grafo import Grafo


# Grafo de ejemplo de las guías (A.5), con A=0, B=1, C=2, D=3, E=4, F=5.
# Las aristas van en este orden exacto: el orden de vecinos(u) depende de él.
ARISTAS_EJEMPLO = [(0, 1, 4), (0, 2, 2), (1, 3, 5), (2, 1, 1), (2, 3, 8),
                   (2, 4, 10), (3, 4, 2), (3, 5, 6), (4, 5, 2)]


def _grafo(n, aristas, dirigido=True):
    """Crea un Grafo real con n vértices y las aristas dadas."""
    g = Grafo(dirigido=dirigido)
    for _ in range(n):
        g.agregar_vertice()
    for u, v, peso in aristas:
        g.agregar_arista(u, v, peso)
    return g


# --------------------------------------------------
# CASOS DE LA GUÍA (B.3)
# --------------------------------------------------

def test_grafo_nuevo_esta_vacio():
    g = Grafo()
    assert g.esta_vacio()
    assert g.cantidad_vertices() == 0
    assert g.cantidad_aristas() == 0
    assert g.dirigido is True          # por defecto es dirigido


def test_agregar_vertice_devuelve_ids_consecutivos():
    g = Grafo()
    assert [g.agregar_vertice(), g.agregar_vertice(), g.agregar_vertice()] == [0, 1, 2]
    assert g.cantidad_vertices() == 3
    assert not g.esta_vacio()


def test_arista_dirigida_no_crea_la_inversa():
    g = _grafo(2, [(0, 1, 7)])
    assert g.existe_arista(0, 1) is True
    assert g.existe_arista(1, 0) is False
    assert g.cantidad_aristas() == 1


def test_arista_no_dirigida_existe_en_los_dos_sentidos_y_cuenta_una():
    g = _grafo(2, [(0, 1, 7)], dirigido=False)
    assert g.existe_arista(0, 1) and g.existe_arista(1, 0)
    assert g.cantidad_aristas() == 1
    assert g.vecinos(0).mostrar() == [(1, 7)]
    assert g.vecinos(1).mostrar() == [(0, 7)]


def test_vertice_inexistente_lanza_index_error():
    g = _grafo(2, [])
    with pytest.raises(IndexError):
        g.agregar_arista(0, 2)
    with pytest.raises(IndexError):
        g.agregar_arista(-1, 0)        # -1 es "sin predecesor", no un vértice
    with pytest.raises(IndexError):
        g.vecinos(2)
    with pytest.raises(IndexError):
        g.grado_salida(-1)
    with pytest.raises(IndexError):
        g.existe_arista(0, 5)
    with pytest.raises(IndexError):
        Grafo().vecinos(0)             # grafo vacío: no existe ni el 0


def test_peso_negativo_lanza_value_error():
    g = _grafo(2, [])
    with pytest.raises(ValueError):
        g.agregar_arista(0, 1, -3)


def test_invertido_del_ejemplo():
    g = _grafo(6, ARISTAS_EJEMPLO)
    inv = g.invertido()
    assert inv.existe_arista(1, 0) is True
    assert inv.existe_arista(0, 1) is False
    # Todas las aristas al revés, con el mismo peso y la misma cantidad
    assert inv.cantidad_vertices() == 6
    assert inv.cantidad_aristas() == 9
    for u, v, peso in ARISTAS_EJEMPLO:
        assert (u, peso) in inv.vecinos(v).mostrar()


# --------------------------------------------------
# CASOS EXTRA
# --------------------------------------------------

def test_vecinos_son_tuplas_en_orden_de_insercion():
    # Lo necesitan BFS, DFS y Dijkstra (sección D de las guías)
    g = _grafo(6, ARISTAS_EJEMPLO)
    assert g.vecinos(0).mostrar() == [(1, 4), (2, 2)]
    assert g.vecinos(2).mostrar() == [(1, 1), (3, 8), (4, 10)]
    assert g.vecinos(5).mostrar() == []


def test_grado_salida_y_cantidad_de_aristas():
    g = _grafo(6, ARISTAS_EJEMPLO)
    assert [g.grado_salida(u) for u in range(6)] == [2, 1, 3, 2, 1, 0]
    assert g.cantidad_aristas() == 9


def test_peso_por_defecto_es_uno_y_cero_es_valido():
    g = _grafo(3, [])
    g.agregar_arista(0, 1)
    g.agregar_arista(1, 2, 0)          # bajar del bus: peso 0 (grafo de servicios)
    assert g.vecinos(0).mostrar() == [(1, 1)]
    assert g.vecinos(1).mostrar() == [(2, 0)]


def test_arista_con_error_no_deja_nada_a_medias():
    g = _grafo(2, [])
    with pytest.raises(IndexError):
        g.agregar_arista(0, 9)
    with pytest.raises(ValueError):
        g.agregar_arista(0, 1, -1)
    assert g.vecinos(0).mostrar() == []
    assert g.cantidad_aristas() == 0


def test_lazo_no_dirigido_se_guarda_una_vez():
    g = _grafo(1, [(0, 0, 3)], dirigido=False)
    assert g.vecinos(0).mostrar() == [(0, 3)]
    assert g.cantidad_aristas() == 1


def test_aristas_repetidas_se_permiten():
    # El TDA no las prohíbe: Dijkstra se queda sola con la de menor peso
    g = _grafo(2, [(0, 1, 5), (0, 1, 2)])
    assert g.vecinos(0).mostrar() == [(1, 5), (1, 2)]
    assert g.cantidad_aristas() == 2


def test_invertido_no_cambia_el_original():
    g = _grafo(6, ARISTAS_EJEMPLO)
    antes = [g.vecinos(u).mostrar() for u in range(6)]
    g.invertido()
    assert [g.vecinos(u).mostrar() for u in range(6)] == antes
    assert g.cantidad_aristas() == 9


def test_invertido_de_no_dirigido_tiene_las_mismas_conexiones():
    g = _grafo(3, [(0, 1, 4), (1, 2, 6)], dirigido=False)
    inv = g.invertido()
    assert inv.dirigido is True
    for u, v in [(0, 1), (1, 0), (1, 2), (2, 1)]:
        assert inv.existe_arista(u, v)
    assert not inv.existe_arista(0, 2)


def test_invertido_de_grafo_vacio():
    inv = Grafo().invertido()
    assert inv.esta_vacio() and inv.cantidad_aristas() == 0
