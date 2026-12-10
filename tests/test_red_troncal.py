"""
Pruebas de los datos de la red troncal (datos/red_troncal.json, Fase 3, etapa 0).

Revisan el archivo que generan datos/investigacion/scripts/paso6_red.py y
datos/investigacion/generar_red_json.py. No necesitan el GTFS completo: leen el JSON del repositorio.
Aquí se usan dict/list de Python porque son pruebas de datos, no código del simulador.
Las "R" son las decisiones del equipo del 8-dic-2026 (docs/plan_fase3.md, etapa 0, en el historial de Git: commit 2f3b53a).
"""
import json
from collections import defaultdict
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVO_RED = RAIZ / "datos" / "red_troncal.json"
ARCHIVO_FB28 = RAIZ / "datos" / "ruta_fb28.json"
ESCENARIOS = ("manana", "tarde")


@pytest.fixture(scope="module")
def red():
    return json.loads(ARCHIVO_RED.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def fb28():
    return json.loads(ARCHIVO_FB28.read_text(encoding="utf-8"))


def servicio(red, codigo):
    """El registro principal (no variante) de un código de servicio."""
    return next(s for s in red["servicios"] if s["codigo"] == codigo and not s["variante"])


def alcanzables(origen, aristas):
    """Recorrido simple (con una lista como pila) para las pruebas de conectividad."""
    ady = defaultdict(set)
    for a, b in aristas:
        ady[a].add(b)
    vistos, pila = {origen}, [origen]
    while pila:
        u = pila.pop()
        for v in ady[u] - vistos:
            vistos.add(v)
            pila.append(v)
    return vistos


def aristas_de(servicios):
    return {(a, b) for s in servicios for a, b in zip(s["paradas"], s["paradas"][1:])}


# --- Forma general ---

def test_tamano_de_la_red(red):
    assert red["num_estaciones"] == len(red["estaciones"]) == 140
    assert red["num_servicios"] == len(red["servicios"]) == 90
    assert len({s["codigo"] for s in red["servicios"]}) == 76


def test_ids_consecutivos(red):
    assert [e["id"] for e in red["estaciones"]] == list(range(red["num_estaciones"]))
    assert [s["id"] for s in red["servicios"]] == list(range(red["num_servicios"]))


def test_no_estan_los_servicios_110_a_117(red):
    codigos = {s["codigo"] for s in red["servicios"]}
    assert not codigos & {str(n) for n in range(110, 118)}


def test_estaciones_en_bogota_y_codigos_unicos(red):
    for e in red["estaciones"]:
        assert 4.45 < e["lat"] < 4.85 and -74.25 < e["lon"] < -74.0, e["nombre"]
    assert len({e["codigo"] for e in red["estaciones"]}) == red["num_estaciones"]


def test_nueve_portales(red):
    portales = sorted(e["nombre"] for e in red["estaciones"] if e["es_portal"])
    assert len(portales) == 9
    assert "Portal Américas" in portales


def test_zonas_de_la_columna_linea_de_las_validaciones(red):
    zonas = {z["codigo"] for z in red["zonas"]}
    assert zonas == set("ABCDEFGHJKL")  # sin la zona Z (R5)
    assert all(e["zona"] in zonas for e in red["estaciones"])
    assert sum(z["num_estaciones"] for z in red["zonas"]) == red["num_estaciones"]


def test_recorridos_validos(red):
    n = red["num_estaciones"]
    usadas = set()
    for s in red["servicios"]:
        p = s["paradas"]
        assert len(p) >= 2 and all(0 <= x < n for x in p), s["codigo"]
        assert all(a != b for a, b in zip(p, p[1:])), s["codigo"]
        assert len(s["metros_tramos"]) == len(p) - 1
        usadas.update(p)
    assert usadas == set(range(n)), "toda estación de la red está en algún recorrido"


def test_sin_zona_z(red):
    """R5: ni estaciones ni servicios de la zona Z (Tibanica, Los Laureles, Islandia)."""
    assert not [e["nombre"] for e in red["estaciones"] if e["zona"] == "Z"]
    assert not [s["codigo"] for s in red["servicios"] if s["zona_destino"] == "Z"]


# --- Colores (R12) ---

def test_colores_por_letra_de_destino(red):
    assert (servicio(red, "B28")["color"], servicio(red, "B28")["color_texto"]) == ("#80BA27", "#000000")
    assert (servicio(red, "F28")["color"], servicio(red, "F28")["color_texto"]) == ("#DD0615", "#FFFFFF")
    color_de_letra = {}
    for s in red["servicios"]:
        letra = "facil" if s["tipo"] == "facil" else s["codigo"][0]
        assert color_de_letra.setdefault(letra, s["color"]) == s["color"], s["codigo"]
    assert color_de_letra["facil"] == "#000000"
    assert color_de_letra["S"] == color_de_letra["G"] == "#009EDF"  # Soacha, como Portal Sur


def test_cada_zona_tiene_el_color_de_su_letra(red):
    por_letra = {s["codigo"][0]: s["color"] for s in red["servicios"] if s["tipo"] == "troncal"}
    for z in red["zonas"]:
        assert z["color"] == por_letra[z["codigo"]], z["codigo"]


# --- Escenarios ---

def test_franjas_reales_de_la_red(red):
    """R2: las 3 horas con más entradas de la red en la mañana y en la tarde."""
    assert red["escenarios"]["manana"]["ventana_datos"] == ["05:30", "08:30"]
    assert red["escenarios"]["tarde"]["ventana_datos"] == ["15:45", "18:45"]
    for e in red["escenarios"].values():
        assert e["hora_inicio"] == e["ventana_datos"][0]


@pytest.mark.parametrize("esc", ESCENARIOS)
def test_servicios_activos_tienen_tiempos_e_intervalo(red, esc):
    for x, s in zip(red["escenarios"][esc]["servicios"], red["servicios"]):
        assert x["servicio"] == s["id"]
        if x["activo"]:
            assert x["salidas"] > 0 and x["intervalo_s"] > 0
            assert len(x["segundos_tramos"]) == len(s["paradas"]) - 1
            assert all(t > 0 for t in x["segundos_tramos"])
        else:
            assert x["salidas"] == 0 and x["segundos_tramos"] is None and x["pareja"] is None


@pytest.mark.parametrize("esc", ESCENARIOS)
def test_todo_servicio_activo_corre_con_su_pareja(red, esc):
    """R4: sin vuelta no hay anillo; en cada escenario, cada servicio activo tiene su pareja activa."""
    srv = red["escenarios"][esc]["servicios"]
    assert not [red["servicios"][x["servicio"]]["codigo"] for x in srv if x["activo"] and x["pareja"] is None]


def test_todo_servicio_tiene_pareja_en_algun_escenario(red):
    con_pareja = {x["servicio"] for e in red["escenarios"].values() for x in e["servicios"] if x["pareja"] is not None}
    assert con_pareja == set(range(red["num_servicios"]))


@pytest.mark.parametrize("esc", ESCENARIOS)
def test_parejas_reciprocas_y_con_el_recorrido_al_reves(red, esc):
    srv = red["escenarios"][esc]["servicios"]
    for x in srv:
        if x["pareja"] is not None:
            a, b = red["servicios"][x["servicio"]], red["servicios"][x["pareja"]]
            assert srv[x["pareja"]]["pareja"] == x["servicio"]
            assert b["paradas"][0] == a["paradas"][-1] and b["paradas"][-1] == a["paradas"][0]


@pytest.mark.parametrize("esc", ESCENARIOS)
def test_cada_servicio_activo_esta_en_un_solo_ciclo(red, esc):
    e = red["escenarios"][esc]
    en_ciclo = [m for c in e["ciclos"] for m in c["servicios"]]
    activos = [x["servicio"] for x in e["servicios"] if x["activo"]]
    assert sorted(en_ciclo) == sorted(activos)
    assert e["flota_base"] == sum(c["flota_base"] for c in e["ciclos"])
    for c in e["ciclos"]:
        assert len(c["servicios"]) == 2  # cada ciclo es una pareja de ida y vuelta
        assert sum(c["flota_por_servicio"]) == c["flota_base"]


@pytest.mark.parametrize("esc", ESCENARIOS)
def test_demanda_con_correccion_por_evasion(red, esc):
    factor = red["global"]["factor_correccion_demanda"]
    otro = "tarde" if esc == "manana" else "manana"
    demanda = red["escenarios"][esc]["demanda"]
    assert [d["estacion"] for d in demanda] == list(range(red["num_estaciones"]))
    for d, o in zip(demanda, red["escenarios"][otro]["demanda"]):
        assert d["entradas_h"] >= 0
        assert d["pasajeros_h"] == pytest.approx(d["entradas_h"] * factor, abs=0.06)
        assert d["peso_destino"] == o["entradas_h"]  # S19 (aprobado, R1): el escenario opuesto


def test_patio_bonito_tiene_demanda_de_octubre(red):
    """R10: estaba cerrada en agosto; sus entradas salen de las validaciones de octubre (F17)."""
    pb = next(e for e in red["estaciones"] if e["nombre"] == "Patio Bonito")
    assert pb["zona"] == "F"
    for esc in ESCENARIOS:
        assert red["escenarios"][esc]["demanda"][pb["id"]]["entradas_h"] > 0


def test_calle_76_no_esta_en_la_red(red):
    """R8: cerrada desde el 22 de agosto y sin servicio en el GTFS."""
    assert not [e for e in red["estaciones"] if "76" in e["nombre"]]


def test_escala_de_demanda_del_sistema_real(red):
    assert red["global"]["escala_demanda"] == 1.0


# --- Conectividad (lo que después comprobará el DFS del equipo) ---

def test_la_red_de_dia_habil_es_fuertemente_conexa(red):
    aristas = aristas_de(red["servicios"])
    todas = set(range(red["num_estaciones"]))
    assert alcanzables(0, aristas) == todas
    assert alcanzables(0, {(b, a) for a, b in aristas}) == todas


@pytest.mark.parametrize("esc", ESCENARIOS)
def test_cada_escenario_es_fuertemente_conexo_con_sus_servicios_activos(red, esc):
    """Con R4 y R5, en cada franja se puede ir de cualquier estación a cualquier otra."""
    activos = [red["servicios"][x["servicio"]] for x in red["escenarios"][esc]["servicios"] if x["activo"]]
    aristas = aristas_de(activos)
    todas = set(range(red["num_estaciones"]))
    assert alcanzables(0, aristas) == todas
    assert alcanzables(0, {(b, a) for a, b in aristas}) == todas


# --- Coincidencia con la Fase 2 (solo la mañana: la tarde de la red es 15:45-18:45, R2) ---

def test_el_fb28_de_la_red_coincide_con_la_fase_2(red, fb28):
    n = fb28["num_estaciones"]
    b28, f28 = servicio(red, "B28"), servicio(red, "F28")
    andenes = fb28["andenes"]
    for srv, inicio in ((b28, 0), (f28, n)):
        coords = [c for i in srv["paradas"] for c in (red["estaciones"][i]["lat"], red["estaciones"][i]["lon"])]
        esperado = [c for a in andenes[inicio:inicio + n] for c in (a["lat"], a["lon"])]
        assert coords == pytest.approx(esperado, abs=1e-5)
        mios = red["escenarios"]["manana"]["servicios"][srv["id"]]["segundos_tramos"]
        suyos = [t["segundos"] for t in fb28["escenarios"]["manana"]["tramos"][inicio:inicio + n - 1]]
        assert mios == suyos


def test_en_la_tarde_el_fb28_corre_en_pareja(red):
    b28, f28 = servicio(red, "B28"), servicio(red, "F28")
    srv = red["escenarios"]["tarde"]["servicios"]
    assert srv[b28["id"]]["activo"] and srv[b28["id"]]["pareja"] == f28["id"]


@pytest.mark.parametrize("esc", ["manana"])
def test_flota_del_fb28_igual_a_la_fase_2(red, fb28, esc):
    b28, f28 = servicio(red, "B28"), servicio(red, "F28")
    ciclo = next(c for c in red["escenarios"][esc]["ciclos"] if b28["id"] in c["servicios"])
    assert sorted(ciclo["servicios"]) == sorted([b28["id"], f28["id"]])
    assert ciclo["flota_base"] == fb28["escenarios"][esc]["flota_base"]
    reparto = dict(zip(ciclo["servicios"], ciclo["flota_por_servicio"]))
    assert reparto[b28["id"]] == fb28["escenarios"][esc]["flota_base_por_sentido"]["B"]
    assert reparto[f28["id"]] == fb28["escenarios"][esc]["flota_base_por_sentido"]["F"]
