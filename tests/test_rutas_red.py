"""
Pruebas de las rutas que se pueden simular (Fase 3, etapa 5.4): datos/rutas/ y su índice,
el cargador por id y que el Simulador corra cualquiera de ellas con los códigos reales
de sus servicios (C17, H17...) sin cambiar nada del FB28.
"""

import importlib.util
import json
from pathlib import Path

import pytest

from simulador.bus import Bus
from simulador.parada import Parada
from simulador.ruta import RUTA_INICIAL, cargar_ruta, cargar_ruta_por_id, rutas_disponibles
from simulador.simulador import Simulador
from estructuras.cola_circular import ColaCircular

RAIZ = Path(__file__).resolve().parent.parent
RUTAS = rutas_disponibles()


def _generador():
    """Importa datos/investigacion/generar_rutas_json.py (no es un paquete de Python)."""
    archivo = RAIZ / "datos" / "investigacion" / "generar_rutas_json.py"
    spec = importlib.util.spec_from_file_location("generar_rutas_json", archivo)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


# ---------------------------- el índice ----------------------------

def test_el_indice_trae_38_rutas_con_el_fb28_primero():
    assert len(RUTAS) == 38
    assert RUTAS[0]["id"] == RUTA_INICIAL == "B28-F28"
    assert RUTAS[0]["archivo"] == "ruta_fb28.json"          # el FB28 usa su archivo real
    ids = [r["id"] for r in RUTAS]
    assert len(ids) == len(set(ids))
    assert sum(1 for r in RUTAS if r["tipo"] == "facil") == 7


def test_cada_entrada_del_indice_tiene_lo_que_la_web_necesita():
    for r in RUTAS:
        assert set(r) == {"id", "tipo", "desde", "hasta", "num_estaciones", "servicios", "zonas", "archivo"}
        assert len(r["servicios"]) == 2
        for s in r["servicios"]:
            assert s["color"].startswith("#") and s["color_texto"].startswith("#")
        assert r["zonas"] and (RAIZ / "datos" / r["archivo"]).exists()


# ---------------------------- el cargador ----------------------------

@pytest.mark.parametrize("entrada", RUTAS, ids=lambda r: r["id"])
def test_cada_ruta_carga_y_sus_andenes_dicen_su_servicio(entrada):
    ruta = cargar_ruta_por_id(entrada["id"])
    assert ruta["id"] == entrada["id"]
    mitad = ruta["num_andenes"] // 2
    ida, regreso = (s["codigo"] for s in entrada["servicios"])
    assert {a["servicio"] for a in ruta["andenes"][:mitad]} == {ida}
    assert {a["servicio"] for a in ruta["andenes"][mitad:]} == {regreso}
    assert ruta["num_estaciones"] == entrada["num_estaciones"]
    assert ruta["andenes"][0]["nombre"] == entrada["desde"]
    assert ruta["andenes"][mitad - 1]["nombre"] == entrada["hasta"]


def test_ruta_desconocida_lanza_value_error():
    with pytest.raises(ValueError, match="desconocida"):
        cargar_ruta_por_id("Z99-Z98")


# ---------------------------- el Simulador con cualquier ruta ----------------------------

@pytest.mark.parametrize("entrada", RUTAS, ids=lambda r: r["id"])
def test_cada_ruta_corre_en_las_dos_franjas_con_sus_codigos(entrada):
    ruta = cargar_ruta_por_id(entrada["id"])
    codigos = {s["codigo"] for s in entrada["servicios"]}
    for escenario in ("manana", "tarde"):
        sim = Simulador.desde_ruta(ruta, escenario, semilla=42)
        sim.avanzar_ticks(60)                                # 10 minutos simulados
        estado = sim.estado()
        assert len(estado["buses"]) == ruta["escenarios"][escenario]["flota_base"]
        assert {b["servicio"] for b in estado["buses"]} <= codigos
        assert sim.ruta()["id"] == entrada["id"]


def test_la_ruta_de_la_api_dice_id_nombre_y_servicio_de_cada_anden():
    sim = Simulador.desde_ruta(cargar_ruta_por_id("C17-H17"), "manana", semilla=1)
    r = sim.ruta()
    assert r["id"] == "C17-H17"
    assert r["nombre"] == "Portal Usme ↔ Portal Suba (C17 / H17)"
    assert r["andenes"][0]["servicio"] == "C17"
    assert r["andenes"][-1]["servicio"] == "H17"


def test_el_fb28_sigue_igual_con_el_cargador_nuevo():
    por_id = Simulador.desde_ruta(cargar_ruta_por_id("B28-F28"), "manana", semilla=42)
    directo = Simulador.desde_ruta(cargar_ruta(), "manana", semilla=42)
    por_id.avanzar_ticks(120)
    directo.avanzar_ticks(120)
    assert por_id.estado() == directo.estado()
    assert por_id.reporte() == directo.reporte()
    assert directo.ruta()["id"] is None                      # cargado a mano: sin id


def test_el_bus_usa_el_codigo_del_anden_si_lo_trae():
    ruta = ColaCircular()
    ruta.encolar(Parada(0, "A", 0.5, "B", servicio="C17"))
    ruta.encolar(Parada(1, "B", 0.5, "F", servicio="H17"))
    bus = Bus(0, ruta, 10, "17")
    assert bus.servicio() == "C17"
    bus.avanzar()
    assert bus.servicio() == "H17"


# ---------------------------- el generador ----------------------------

def test_el_generador_reproduce_tramos_y_flota_del_fb28_real():
    gen = _generador()
    red = json.loads((RAIZ / "datos" / "red_troncal.json").read_text(encoding="utf-8"))
    real = cargar_ruta()
    ida = next(s for s in red["servicios"] if s["codigo"] == "B28")
    regreso = next(s for s in red["servicios"] if s["codigo"] == "F28")
    factores = gen.factores_calibracion(red, real)
    armada = gen.armar_ruta(red, ida, regreso, factores)
    gen.verificar(armada)
    assert [a["nombre"] for a in armada["andenes"]] == [a["nombre"] for a in real["andenes"]]
    m_armada, m_real = armada["escenarios"]["manana"], real["escenarios"]["manana"]
    assert [t["segundos"] for t in m_armada["tramos"]] == [t["segundos"] for t in m_real["tramos"]]
    for escenario in ("manana", "tarde"):
        a, r = armada["escenarios"][escenario], real["escenarios"][escenario]
        assert a["flota_base"] == r["flota_base"]
        assert a["flota_base_por_sentido"] == r["flota_base_por_sentido"]
        # Calibrada con el propio FB28, la demanda total es la misma (salvo redondeos)
        total = sum(t["pasajeros_por_hora"] for t in a["tasas_llegada"])
        assert total == pytest.approx(sum(t["pasajeros_por_hora"] for t in r["tasas_llegada"]), rel=0.002)


def test_el_indice_anota_las_parejas_que_no_se_pueden_simular():
    indice = json.loads((RAIZ / "datos" / "rutas" / "indice.json").read_text(encoding="utf-8"))
    assert len(indice["descartadas"]) == 6
    assert any("mismas estaciones" in d for d in indice["descartadas"])
    assert 0.5 < indice["factores_calibracion"]["manana"] < 1
