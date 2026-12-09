import pytest

from estructuras.conectividad import dfs, es_fuertemente_conexo
from estructuras.grafo import Grafo


# Grafo de ejemplo de las guías (A.5), con A=0, B=1, C=2, D=3, E=4, F=5.
ARISTAS_EJEMPLO = [(0, 1, 4), (0, 2, 2), (1, 3, 5), (2, 1, 1), (2, 3, 8),
                   (2, 4, 10), (3, 4, 2), (3, 5, 6), (4, 5, 2)]


def _grafo(n, aristas, dirigido=True):
    """Crea un Grafo real con n vértices y las aristas dadas (peso del ejemplo)."""
    g = Grafo(dirigido=dirigido)
    for _ in range(n):
        g.agregar_vertice()
    for u, v, peso in aristas:
        g.agregar_arista(u, v, peso)
    return g


# --------------------------------------------------
# CASOS DE LA GUÍA (B.5)
# --------------------------------------------------

def test_dfs_desde_cero_en_el_ejemplo():
    # Traza de la guía (§6.3): A, C, E, F, D, B
    assert dfs(_grafo(6, ARISTAS_EJEMPLO), 0).mostrar() == [0, 2, 4, 5, 3, 1]


def test_ejemplo_no_es_fuertemente_conexo():
    # Desde A se llega a todo, pero a A no le llega ninguna flecha
    assert es_fuertemente_conexo(_grafo(6, ARISTAS_EJEMPLO)) is False


def test_ciclo_es_fuertemente_conexo():
    assert es_fuertemente_conexo(_grafo(3, [(0, 1, 1), (1, 2, 1), (2, 0, 1)])) is True


def test_grafo_vacio_es_fuertemente_conexo():
    assert es_fuertemente_conexo(Grafo()) is True


def test_vertice_aislado_de_mas_rompe_la_conexion():
    assert es_fuertemente_conexo(_grafo(4, [(0, 1, 1), (1, 2, 1), (2, 0, 1)])) is False


# --------------------------------------------------
# CASOS EXTRA
# --------------------------------------------------

def test_dfs_origen_inexistente_lanza_index_error():
    g = _grafo(6, ARISTAS_EJEMPLO)
    with pytest.raises(IndexError):
        dfs(g, 6)
    with pytest.raises(IndexError):
        dfs(g, -1)


def test_dfs_desde_un_sumidero_solo_visita_el_origen():
    # De F (5) no sale ninguna arista
    assert dfs(_grafo(6, ARISTAS_EJEMPLO), 5).mostrar() == [5]


def test_dfs_no_repite_vertices_aunque_se_apilen_dos_veces():
    # B (1) se apila desde A y desde C, pero se visita una sola vez
    orden = dfs(_grafo(6, ARISTAS_EJEMPLO), 0).mostrar()
    assert sorted(orden) == [0, 1, 2, 3, 4, 5]


def test_dfs_en_grafo_no_dirigido_vuelve_por_la_arista():
    g = _grafo(3, [(0, 1, 1), (1, 2, 1)], dirigido=False)
    assert dfs(g, 2).mostrar() == [2, 1, 0]


def test_un_solo_vertice_es_fuertemente_conexo():
    assert es_fuertemente_conexo(_grafo(1, [])) is True


def test_cero_llega_a_todos_pero_no_todos_llegan_a_cero():
    # 0 -> 1, 0 -> 2, 1 -> 0: el primer DFS pasa, pero desde 2 no se vuelve.
    # Lo detecta el segundo DFS, el del grafo invertido.
    assert es_fuertemente_conexo(_grafo(3, [(0, 1, 1), (0, 2, 1), (1, 0, 1)])) is False


def test_todos_llegan_a_cero_pero_cero_no_llega_a_todos():
    # 1 -> 0, 2 -> 0, 0 -> 1: lo detecta el primer DFS
    assert es_fuertemente_conexo(_grafo(3, [(1, 0, 1), (2, 0, 1), (0, 1, 1)])) is False


def test_camino_no_dirigido_es_fuertemente_conexo():
    g = _grafo(4, [(0, 1, 1), (1, 2, 1), (2, 3, 1)], dirigido=False)
    assert es_fuertemente_conexo(g) is True


def test_dfs_sin_recursion_aguanta_un_camino_largo():
    # 3.000 vértices en fila: con recursión Python cortaría cerca de 1.000 niveles
    n = 3000
    g = _grafo(n, [(i, i + 1, 1) for i in range(n - 1)] + [(n - 1, 0, 1)])
    assert dfs(g, 0).tamano() == n
    assert es_fuertemente_conexo(g) is True


def test_dfs_no_modifica_el_grafo():
    g = _grafo(6, ARISTAS_EJEMPLO)
    antes = [g.vecinos(u).mostrar() for u in range(6)]
    dfs(g, 0)
    es_fuertemente_conexo(g)
    assert [g.vecinos(u).mostrar() for u in range(6)] == antes
