"""
Pruebas de los endpoints de la red troncal (Fase 3, etapa 4).

Igual que tests/test_api.py: TestClient hace las peticiones sin arrancar el servidor, y
cada prueba empieza con un simulador nuevo (mañana, tick 0, semilla 42). Los ids son de
estación de datos/red_troncal.json: 0 = Portal Norte, 44 = Portal Américas, 100 = Portal Usme.
"""

import json

import pytest
from fastapi.testclient import TestClient

import api.main as api

client = TestClient(api.app)
PORTAL_NORTE, PORTAL_AMERICAS, PORTAL_USME = 0, 44, 100


@pytest.fixture(autouse=True)
def reiniciar():
    """Antes de cada prueba: mañana, tick 0, semilla 42."""
    assert client.post("/api/reiniciar").status_code == 200


# --- 4.1: estaciones, camino y alcance ---------------------------------------------

def test_estaciones_es_lo_mismo_que_el_simulador():
    r = client.get("/api/estaciones?buscar=portal&limite=20")
    assert r.status_code == 200
    assert r.json() == api.simulador.buscar_estaciones("portal", 20)
    assert len(r.json()) == 9


def test_estaciones_sin_tildes_ni_mayusculas():
    assert client.get("/api/estaciones?buscar=PORTAL%20AMER").json() == [
        {"id": PORTAL_AMERICAS, "nombre": "Portal Américas"}]
    assert client.get("/api/estaciones?buscar=zzz").json() == []
    assert len(client.get("/api/estaciones").json()) == 10          # sin texto: las 10 primeras


def test_camino_es_lo_mismo_que_el_simulador():
    for criterio in ("tiempo", "transbordos"):
        r = client.get(f"/api/camino?origen={PORTAL_AMERICAS}&destino={PORTAL_NORTE}&criterio={criterio}")
        assert r.status_code == 200
        assert r.json() == api.simulador.camino(PORTAL_AMERICAS, PORTAL_NORTE, criterio)


def test_camino_por_defecto_es_el_de_menor_tiempo():
    r = client.get(f"/api/camino?origen={PORTAL_USME}&destino={PORTAL_NORTE}").json()
    assert r["criterio"] == "tiempo" and r["minutos"] > 0
    assert r["tramos"][0]["desde"]["id"] == PORTAL_USME
    assert r["tramos"][-1]["hasta"]["id"] == PORTAL_NORTE


def test_alcance_es_lo_mismo_que_el_simulador():
    r = client.get(f"/api/alcance?origen={PORTAL_NORTE}&paradas=2")
    assert r.status_code == 200
    assert r.json() == api.simulador.alcance(PORTAL_NORTE, 2)


@pytest.mark.parametrize("ruta", [
    "/api/camino?origen=0&destino=140",                   # estación que no existe
    "/api/camino?origen=-1&destino=0",
    "/api/camino?origen=0&destino=44&criterio=rapido",    # criterio inválido
    "/api/alcance?origen=200",
    "/api/alcance?origen=0&paradas=-1",
])
def test_datos_invalidos_dan_400(ruta):
    r = client.get(ruta)
    assert r.status_code == 400
    assert r.json()["detail"]                             # el mensaje lo pone el Simulador


@pytest.mark.parametrize("ruta", [
    "/api/camino?origen=abc&destino=0",                   # no es un entero: lo rechaza FastAPI
    "/api/camino?origen=0",                               # falta destino
    "/api/alcance?origen=0&paradas=dos",
    "/api/estaciones?limite=muchos",
])
def test_tipos_equivocados_dan_422(ruta):
    assert client.get(ruta).status_code == 422


# --- 4.2: la red para dibujar el mapa ------------------------------------------------

def test_red_para_el_mapa():
    r = client.get("/api/red")
    assert r.status_code == 200
    red = r.json()
    assert red == api.simulador.red()
    assert red["escenario"] == "manana" and red["num_estaciones"] == 140
    assert len(red["estaciones"]) == 140
    assert len(red["servicios"]) == 88                      # activos en la mañana
    assert len(red["tramos"]) == 687                        # aristas del grafo físico (E2.1)
    portal = red["estaciones"][PORTAL_AMERICAS]
    assert portal["es_portal"] and portal["lat"] and portal["lon"] and portal["color"].startswith("#")
    b28 = next(s for s in red["servicios"] if s["codigo"] == "B28")
    assert b28["paradas"][0] == PORTAL_AMERICAS and b28["paradas"][-1] == PORTAL_NORTE
    assert all(t["segundos"] > 0 for t in red["tramos"])


def test_red_cambia_con_el_escenario():
    client.post("/api/reiniciar", json={"escenario": "tarde"})
    red = client.get("/api/red").json()
    assert red["escenario"] == "tarde"
    assert len(red["servicios"]) == 84 and len(red["tramos"]) == 686


# --- Reglas de la API ---------------------------------------------------------------

def test_respuestas_sin_infinito():
    # La JSONResponse de Starlette no acepta inf (E2.5, punto 8); el Simulador lo cambia por None
    for ruta in ("/api/red", f"/api/camino?origen={PORTAL_USME}&destino={PORTAL_NORTE}",
                 f"/api/camino?origen={PORTAL_USME}&destino={PORTAL_NORTE}&criterio=transbordos",
                 f"/api/alcance?origen={PORTAL_USME}&paradas=3", "/api/estaciones?buscar=calle"):
        json.dumps(client.get(ruta).json(), allow_nan=False)


def test_consultar_la_red_no_cambia_la_simulacion():
    antes = client.get("/api/estado").json()
    client.get("/api/red")
    client.get(f"/api/camino?origen={PORTAL_AMERICAS}&destino={PORTAL_NORTE}")
    client.get(f"/api/alcance?origen={PORTAL_NORTE}&paradas=5")
    client.get("/api/estaciones?buscar=portal")
    assert client.get("/api/estado").json() == antes


def test_los_endpoints_de_la_red_aparecen_en_docs():
    rutas = client.get("/openapi.json").json()["paths"]
    for ruta in ("/api/red", "/api/estaciones", "/api/camino", "/api/alcance"):
        assert "get" in rutas[ruta]
