"""
Pruebas de simulador/red.py (Fase 3, etapa 3).

Red de juguete (resultados calculados a mano):

    0 Portal Alfa ──A1──> 1 Beta ──A1──> 2 Gamma        A1: 0,1,2   (100 s, 100 s; cada 120 s)
    0 <──A2── 1 <──A2── 2                               A2: 2,1,0   (100 s, 100 s; cada 120 s)
    1 ──D1──> 3 Portal Delta,  3 ──D2──> 1              D1, D2: 50 s; cada 60 s
    0 ──E1──> 2  (expreso sin parar en Beta)            E1: 160 s; cada 600 s

Abordar cuesta medio intervalo: A1/A2 60 s, D1/D2 30 s, E1 300 s.
"""

import copy

import pytest

from estructuras.recorridos import INFINITO, bfs
from simulador.red import SIN_SERVICIO, Red, cargar_red, crear_red, normalizar, validar_forma


def _juguete():
    """Datos con la misma forma que red_troncal.json."""
    servicios = [("A1", [0, 1, 2], [100, 100], 120), ("A2", [2, 1, 0], [100, 100], 120),
                 ("D1", [1, 3], [50], 60), ("D2", [3, 1], [50], 60), ("E1", [0, 2], [160], 600)]
    return {
        "estaciones": [
            {"id": 0, "nombre": "Portal Alfa", "es_portal": True},
            {"id": 1, "nombre": "Beta", "es_portal": False},
            {"id": 2, "nombre": "Gamma", "es_portal": False},
            {"id": 3, "nombre": "Portal Délta", "es_portal": True},
        ],
        "servicios": [{"id": i, "codigo": c, "paradas": p} for i, (c, p, _, _) in enumerate(servicios)],
        "escenarios": {"manana": {"servicios": [
            {"servicio": i, "activo": True, "intervalo_s": iv, "segundos_tramos": seg}
            for i, (_, _, seg, iv) in enumerate(servicios)]}},
    }


def _juguete_sin_d2():
    """Igual, pero D2 inactivo: de Portal Délta no sale nada (la red NO es fuertemente conexa)."""
    datos = _juguete()
    datos["escenarios"]["manana"]["servicios"][3] = {
        "servicio": 3, "activo": False, "intervalo_s": None, "segundos_tramos": None}
    return datos


def _lista(cola):
    """Vacía una Cola de tramos en una lista (solo para comparar en la prueba)."""
    resultado = []
    while not cola.esta_vacio():
        resultado.append(cola.borrar())
    return resultado


@pytest.fixture
def juguete():
    return Red(_juguete())


@pytest.fixture(scope="module")
def red_manana():
    return Red(cargar_red(), "manana")


@pytest.fixture(scope="module")
def red_tarde():
    return Red(cargar_red(), "tarde")


# ==================================================
# PARTE DE LA IA (pasan desde ya)
# ==================================================

def test_normalizar_quita_tildes_mayusculas_y_espacios():
    assert normalizar("  Portal  Américas ") == "portal americas"


def test_forma_del_json():
    with pytest.raises(ValueError):
        validar_forma({"estaciones": [], "servicios": []})
    datos = _juguete()
    datos["estaciones"][1]["id"] = 7
    with pytest.raises(ValueError):
        validar_forma(datos)
    with pytest.raises(ValueError):
        Red(_juguete(), "noche")


def test_grafo_fisico_del_juguete(juguete):
    g = juguete.grafo_fisico
    assert g.cantidad_vertices() == 4 and g.cantidad_aristas() == 7
    assert g.vecinos(0).mostrar() == [(1, 100), (2, 160)]
    assert g.vecinos(1).mostrar() == [(2, 100), (0, 100), (3, 50)]


def test_grafo_servicios_del_juguete(juguete):
    g = juguete.grafo_servicios
    # 4 estaciones + 3 + 3 + 2 + 2 + 2 paradas; 3 aristas por tramo (viajar, abordar, bajar)
    assert g.cantidad_vertices() == 16 and g.cantidad_aristas() == 21
    assert juguete.info_vertice.posicion(2) == (2, SIN_SERVICIO)
    assert juguete.info_vertice.posicion(4) == (0, 0)          # (Portal Alfa, A1)
    assert g.vecinos(0).mostrar()[0] == (4, 60)                 # abordar A1: medio intervalo
    assert g.existe_arista(5, 1)                                # bajar de A1 en Beta: peso 0


def test_grafo_transbordos_sin_parejas_repetidas(juguete):
    g = juguete.grafo_transbordos
    assert g.cantidad_aristas() == 8                            # 0 -> 2 está en A1 y en E1: una sola
    assert g.existe_arista(0, 2) and not g.existe_arista(3, 0)


def test_inactivos_no_entran(juguete):
    red = Red(_juguete_sin_d2())
    assert red.activos.mostrar() == [0, 1, 2, 4]
    assert red.grafo_fisico.grado_salida(3) == 0


def test_buscar_por_prefijo(juguete):
    assert juguete.buscar("portal").mostrar() == [0, 3]
    assert juguete.buscar("PORTAL DEL").mostrar() == [3]       # sin tildes ni mayúsculas
    assert juguete.buscar("gam").mostrar() == [2]
    assert juguete.buscar("zeta").mostrar() == []


def test_alcance_con_limite(juguete):
    assert juguete.alcance(0, 0).mostrar() == [(0, 0)]
    assert juguete.alcance(0, 1).mostrar() == [(0, 0), (1, 1), (2, 1)]
    assert juguete.alcance(0, 2).mostrar() == [(0, 0), (1, 1), (2, 1), (3, 2)]


def test_menos_buses(juguete):
    segundos, tramos = juguete.menos_buses(0, 2)
    assert (segundos, _lista(tramos)) == (260, [(0, 2)])        # A1 (260 s) le gana a E1 (460 s)
    segundos, tramos = juguete.menos_buses(0, 3)
    assert (segundos, _lista(tramos)) == (240, [(0, 1), (2, 3)])
    segundos, tramos = juguete.menos_buses(3, 2)
    assert (segundos, _lista(tramos)) == (240, [(3, 1), (0, 2)])


def test_menos_buses_sin_camino():
    red = Red(_juguete_sin_d2())
    segundos, tramos = red.menos_buses(3, 0)
    assert segundos == INFINITO and tramos.esta_vacio()


def test_tamanos_reales_de_e2_1(red_manana, red_tarde):
    for red, activos, fisico, servicios, transbordos in (
            (red_manana, 88, 687, (1448, 3660), 6449),
            (red_tarde, 84, 686, (1400, 3528), 6442)):
        assert red.activos.tamano() == activos
        assert red.grafo_fisico.cantidad_vertices() == 140
        assert red.grafo_fisico.cantidad_aristas() == fisico
        assert (red.grafo_servicios.cantidad_vertices(),
                red.grafo_servicios.cantidad_aristas()) == servicios
        assert red.grafo_transbordos.cantidad_aristas() == transbordos
        assert red.portales.tamano() == 9


def test_indice_de_nombres_real(red_manana):
    assert red_manana._indice_nombres.tamano() == 140           # ningún nombre repetido
    assert red_manana.buscar("portal").tamano() == 9
    assert red_manana.buscar("portal amer").mostrar() == [44]


def test_maximo_tres_buses_en_la_red_real(red_manana, red_tarde):
    # E2.2: entre cualquier par de estaciones bastan 3 buses (2 transbordos)
    for red in (red_manana, red_tarde):
        peor = 0
        for origen in range(140):
            distancia, _ = bfs(red.grafo_transbordos, origen)
            peor = max(peor, max(distancia.mostrar()))
        assert peor == 3


# ==================================================
# TE TOCA (Nicolás): fallan con NotImplementedError hasta que llenes cada paso
# ==================================================

# ---------- Paso 3.2: validar (DFS) ----------

def test_32_red_conexa_pasa(juguete):
    juguete.validar()                                           # no lanza nada


def test_32_red_no_conexa_dice_quien_falla():
    with pytest.raises(ValueError, match="Portal Délta") as error:
        Red(_juguete_sin_d2()).validar()
    assert "Beta" not in str(error.value)


def test_32_red_real_es_valida():
    assert crear_red("manana").grafo_fisico.cantidad_vertices() == 140
    crear_red("tarde")


# ---------- Paso 3.3: itinerario (Dijkstra + reconstruir camino) ----------

def test_33_itinerario_con_transbordo(juguete):
    segundos, tramos = juguete.itinerario(0, 3)
    assert segundos == 240                                      # 60 + 100 | 30 + 50
    assert _lista(tramos) == [(0, 1), (2, 3)]                   # A1 hasta Beta, D1 hasta Delta


def test_33_itinerario_sin_bajarse_en_medio(juguete):
    segundos, tramos = juguete.itinerario(0, 2)
    assert (segundos, _lista(tramos)) == (260, [(0, 2)])        # A1 sigue derecho por Beta
    segundos, tramos = juguete.itinerario(3, 2)
    assert (segundos, _lista(tramos)) == (240, [(3, 1), (0, 2)])


def test_33_itinerario_al_mismo_origen(juguete):
    segundos, tramos = juguete.itinerario(1, 1)
    assert segundos == 0 and tramos.esta_vacio()


def test_33_sin_camino():
    segundos, tramos = Red(_juguete_sin_d2()).itinerario(3, 0)
    assert segundos == INFINITO and tramos.esta_vacio()


def test_33_d4_guarda_un_arbol_por_origen(juguete):
    assert juguete._arboles.posicion(0) is None
    juguete.itinerario(0, 3)
    arbol = juguete._arboles.posicion(0)
    assert arbol is not None
    juguete.itinerario(0, 2)
    assert juguete._arboles.posicion(0) is arbol                # se reutilizó, no se recalculó
    assert juguete._arboles.posicion(1) is None


def test_33_menor_tiempo_nunca_pierde_con_menos_buses(red_manana):
    # La opción de BFS también es un camino de grafo_servicios: Dijkstra debe igualarla o ganarle
    for origen, destino in ((44, 0), (0, 44), (54, 100), (121, 17), (68, 31)):
        tiempo, tramos = red_manana.itinerario(origen, destino)
        tiempo_bfs, _ = red_manana.menos_buses(origen, destino)
        assert tiempo <= tiempo_bfs
        ultimo = _lista(tramos)[-1]
        assert ultimo[1] == destino                             # el último tramo baja en el destino


# ---------- Paso 3.4: despacho (Dijkstra con varias fuentes) ----------

def test_34_despacho_del_juguete(juguete):
    assert juguete.despacho(2) == (3, 150)                      # Delta -> Beta -> Gamma (50 + 100)
    assert juguete.despacho(1) == (3, 50)
    assert juguete.despacho(0) == (0, 0)                        # un portal sale de sí mismo


def test_34_despacho_se_calcula_una_vez(juguete):
    juguete.despacho(2)
    guardado = juguete._despacho
    juguete.despacho(1)
    assert juguete._despacho is guardado


def test_34_despacho_real(red_manana):
    for i in range(red_manana.portales.tamano()):
        portal = red_manana.portales.posicion(i)
        assert red_manana.despacho(portal) == (portal, 0)
    for estacion in range(140):
        portal, segundos = red_manana.despacho(estacion)
        assert red_manana.portales.contiene(portal) and segundos != INFINITO
