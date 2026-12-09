"""
Pruebas de la conexión Simulador <-> red troncal (Fase 3, etapa 3, paso 3.5).

Los ids son de estación de datos/red_troncal.json: 0 = Portal Norte, 44 = Portal Américas,
54 = Portal El Dorado, 100 = Portal Usme.
"""

import json

import pytest

from simulador.ruta import cargar_ruta
from simulador.simulador import Simulador

RUTA = cargar_ruta()
PORTAL_NORTE, PORTAL_AMERICAS, PORTAL_ELDORADO, PORTAL_USME = 0, 44, 54, 100


@pytest.fixture(scope="module")
def sim():
    return Simulador.desde_ruta(RUTA, "manana", semilla=42)


def test_la_red_se_arma_solo_cuando_se_pide():
    s = Simulador.desde_ruta(RUTA, "manana", semilla=42)
    assert s._red is None                                      # crear el FB28 sigue igual de rápido
    s.buscar_estaciones("portal")
    red = s._red
    assert red is not None
    s.alcance(PORTAL_NORTE, 1)
    assert s._red is red                                       # se reutiliza, no se rearma


def test_la_red_usa_el_escenario_de_la_simulacion():
    assert Simulador.desde_ruta(RUTA, "tarde", semilla=42)._red_troncal().escenario == "tarde"
    generico = Simulador(4, 1, 10, 0.5, 0.1, semilla=42)       # modo genérico de la Fase 1
    assert generico._red_troncal().escenario == "manana"


def test_buscar_estaciones(sim):
    portales = sim.buscar_estaciones("portal", limite=20)
    assert len(portales) == 9
    assert {"id": PORTAL_AMERICAS, "nombre": "Portal Américas"} in portales
    assert sim.buscar_estaciones("PORTAL AMER") == [{"id": PORTAL_AMERICAS, "nombre": "Portal Américas"}]
    assert len(sim.buscar_estaciones("portal", limite=3)) == 3
    assert sim.buscar_estaciones("zzz") == []


def test_camino_menor_tiempo(sim):
    r = sim.camino(PORTAL_AMERICAS, PORTAL_NORTE, "tiempo")
    assert r["origen"]["id"] == PORTAL_AMERICAS and r["destino"]["id"] == PORTAL_NORTE
    assert r["minutos"] is not None and r["minutos"] > 0
    assert r["buses"] == len(r["tramos"]) >= 1
    assert r["transbordos"] == r["buses"] - 1
    # Los tramos se encadenan: el primero sale del origen, cada uno sale donde bajó el
    # anterior y el último llega al destino
    assert r["tramos"][0]["desde"]["id"] == PORTAL_AMERICAS
    assert r["tramos"][-1]["hasta"]["id"] == PORTAL_NORTE
    for a, b in zip(r["tramos"], r["tramos"][1:]):
        assert a["hasta"] == b["desde"]


def test_camino_menos_transbordos_frente_a_menor_tiempo(sim):
    for origen, destino in ((PORTAL_USME, PORTAL_ELDORADO), (PORTAL_AMERICAS, PORTAL_NORTE)):
        tiempo = sim.camino(origen, destino, "tiempo")
        buses = sim.camino(origen, destino, "transbordos")
        assert buses["buses"] <= tiempo["buses"]               # BFS: nadie usa menos buses
        assert tiempo["minutos"] <= buses["minutos"]           # Dijkstra: nadie llega antes
        assert 1 <= buses["buses"] <= 3                        # E2.2: máximo 3 buses en la red


def test_camino_a_la_misma_estacion(sim):
    r = sim.camino(PORTAL_NORTE, PORTAL_NORTE)
    assert (r["minutos"], r["buses"], r["transbordos"], r["tramos"]) == (0, 0, 0, [])


def test_camino_valida_los_datos(sim):
    with pytest.raises(ValueError):
        sim.camino(PORTAL_NORTE, 140)
    with pytest.raises(ValueError):
        sim.camino(-1, PORTAL_NORTE)
    with pytest.raises(ValueError):
        sim.camino(True, PORTAL_NORTE)                         # bool no cuenta como id
    with pytest.raises(ValueError):
        sim.camino(PORTAL_NORTE, PORTAL_AMERICAS, "rapido")


def test_alcance(sim):
    r = sim.alcance(PORTAL_NORTE, 2)
    tramos = {e["id"]: e["tramos"] for e in r["estaciones"]}
    assert tramos[PORTAL_NORTE] == 0
    assert all(0 <= t <= 2 for t in tramos.values())
    assert sim.alcance(PORTAL_NORTE, 0)["estaciones"] == [
        {"id": PORTAL_NORTE, "nombre": "Portal Norte - Unicervantes", "tramos": 0}]
    assert len(sim.alcance(PORTAL_NORTE, 200)["estaciones"]) == 140   # la red es conexa
    with pytest.raises(ValueError):
        sim.alcance(PORTAL_NORTE, -1)
    with pytest.raises(ValueError):
        sim.alcance(PORTAL_NORTE, 1.5)


def test_las_respuestas_se_pueden_enviar_como_json(sim):
    # allow_nan=False falla si se cuela un inf: así lo haría la JSONResponse de la API
    for respuesta in (sim.camino(PORTAL_USME, PORTAL_NORTE),
                      sim.camino(PORTAL_USME, PORTAL_NORTE, "transbordos"),
                      sim.alcance(PORTAL_USME, 3),
                      sim.buscar_estaciones("calle")):
        json.dumps(respuesta, allow_nan=False)


def test_consultar_la_red_no_cambia_la_simulacion_del_fb28():
    a = Simulador.desde_ruta(RUTA, "manana", semilla=42)
    b = Simulador.desde_ruta(RUTA, "manana", semilla=42)
    a.camino(PORTAL_AMERICAS, PORTAL_NORTE)                    # solo a consulta la red
    a.avanzar_ticks(30)
    b.avanzar_ticks(30)
    assert a.estado() == b.estado()
