"""
Pruebas de la API (capa 2).

TestClient simula un navegador: hace peticiones a la app SIN arrancar el
servidor, así que estas pruebas corren con un simple "python -m pytest".
(TestClient necesita la librería httpx, que está en requirements.txt.)

Cada prueba empieza con un simulador NUEVO (fixture reiniciar, abajo), así
ninguna depende de lo que dejó la anterior.
"""

import pytest
from fastapi.testclient import TestClient

# Se importa el MÓDULO y no la variable "simulador": /api/reiniciar reemplaza
# esa variable por un objeto nuevo, y api.simulador siempre da el actual.
import api.main as api

# Un solo cliente para todas las pruebas del archivo.
client = TestClient(api.app)


@pytest.fixture(autouse=True)
def reiniciar():
    """Antes de cada prueba: mañana, tick 0, semilla 42."""
    assert client.post("/api/reiniciar").status_code == 200


def avanzar(ticks):
    """Prepara el escenario avanzando el Simulador de la API directamente (rápido).
    El endpoint POST /api/avanzar tiene sus propias pruebas más abajo."""
    for _ in range(ticks):
        api.simulador.avanzar_tick()


# --- La app y la web ----------------------------------------------------------

def test_salud_responde_ok():
    """GET /api/salud devuelve código 200 y estado "ok"."""
    respuesta = client.get("/api/salud")

    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "ok"


def test_pagina_principal():
    """GET / entrega web/index.html (gracias a html=True en el mount)."""
    respuesta = client.get("/")

    assert respuesta.status_code == 200
    assert "Simulador TransMilenio" in respuesta.text


def test_archivos_web_se_revalidan_siempre():
    """
    Los archivos de web/ llevan "Cache-Control: no-cache": el navegador puede
    guardarlos, pero pregunta si cambiaron antes de usarlos. Si no cambiaron,
    el servidor responde 304 (sin cuerpo) gracias a la etiqueta ETag.
    """
    for ruta in ("/", "/js/main.js", "/css/estilos.css"):
        respuesta = client.get(ruta)
        assert respuesta.status_code == 200
        assert respuesta.headers["cache-control"] == "no-cache"

    etiqueta = client.get("/js/api.js").headers["etag"]
    otra_vez = client.get("/js/api.js", headers={"If-None-Match": etiqueta})
    assert otra_vez.status_code == 304
    assert otra_vez.headers["cache-control"] == "no-cache"


def test_api_no_la_tapa_la_web():
    """
    La web está montada en "/", que atrapa cualquier dirección. Si el mount
    se hubiera registrado ANTES que el endpoint, /api/salud devolvería un 404
    o un HTML en vez de nuestro JSON. Esta prueba confirma el orden correcto.
    """
    respuesta = client.get("/api/salud")

    assert respuesta.headers["content-type"].startswith("application/json")
    assert set(respuesta.json()) == {"estado", "mensaje", "version_python"}


# --- Consultas (GET) ---------------------------------------------------------

def test_estado_responde_con_las_claves_esperadas():
    """GET /api/estado devuelve las claves que la web usa para dibujar."""
    respuesta = client.get("/api/estado")

    assert respuesta.status_code == 200
    assert set(respuesta.json()) == {
        "minuto", "hora", "escenario", "en_pausa", "paradas", "buses",
        "eventos", "andenes_pendientes", "historial", "ultima_accion",
    }


def test_el_simulador_de_la_api_es_la_ruta_real_de_la_manana():
    e = client.get("/api/estado").json()
    assert (e["escenario"], e["hora"], e["minuto"]) == ("manana", "05:30:00", 0)
    assert len(e["paradas"]) == 26 and len(e["buses"]) == 46


def test_estado_es_el_mismo_del_simulador():
    """La API no inventa ni calcula nada: entrega exactamente Simulador.estado()."""
    avanzar(5)
    assert client.get("/api/estado").json() == api.simulador.estado()


def test_reporte_es_el_mismo_del_simulador():
    avanzar(5)
    respuesta = client.get("/api/reporte")
    assert respuesta.status_code == 200
    assert respuesta.json() == api.simulador.reporte()


def test_consultar_no_cambia_nada():
    """Un GET solo consulta: pedir dos veces da lo mismo y el reloj no avanza."""
    avanzar(3)
    primera = client.get("/api/estado").json()
    for ruta in ("/api/reporte", "/api/ruta", "/api/alertas", "/api/esperas?minimo=0",
                 "/api/sector?desde=0&hasta=12"):
        assert client.get(ruta).status_code == 200
    assert client.get("/api/estado").json() == primera


def test_ruta_trae_andenes_con_coordenadas_y_tramos():
    r = client.get("/api/ruta").json()
    assert r == api.simulador.ruta()
    assert (r["numero_ruta"], r["escenario"], r["segundos_por_tick"]) == ("28", "manana", 10)
    assert len(r["andenes"]) == 26 and len(r["tramos"]) == 26
    portal = r["andenes"][0]
    assert portal["nombre"] == "Portal Américas" and portal["es_portal"] is True and portal["sentido"] == "B"
    assert 4.5 < portal["lat"] < 4.8 and -74.3 < portal["lon"] < -74.0
    assert r["tramos"][12] == {"desde": 12, "hasta": 13, "ticks": 6, "segundos": 60}   # retorno en el portal


def test_alertas_es_lo_mismo_que_el_simulador():
    avanzar(530)                                   # pico de Banderas (06:58)
    respuesta = client.get("/api/alertas?limite=3")
    assert respuesta.status_code == 200
    alertas = respuesta.json()
    assert alertas and alertas[0]["anden"] == 2
    assert alertas == api.simulador.alertas_urgentes(3)


def test_esperas_es_lo_mismo_que_el_simulador():
    avanzar(200)
    r = client.get("/api/esperas?minimo=1&limite=5").json()
    assert r == api.simulador.consultar_esperas(1, 5)
    assert r["minimo_minutos"] == 1 and len(r["registros"]) <= 5


def test_sector_es_lo_mismo_que_el_simulador():
    avanzar(530)
    r = client.get("/api/sector?desde=0&hasta=12").json()
    assert r == api.simulador.consultar_sector(0, 12)
    assert r["andenes_pendientes"] >= 1 and r["mas_critico"]["anden"] == 2
    assert client.get("/api/estado").json()["andenes_pendientes"] >= 1


@pytest.mark.parametrize("ruta", [
    "/api/alertas?limite=-1",
    "/api/esperas?minimo=-5",
    "/api/esperas?minimo=1&limite=-1",
    "/api/sector?desde=8&hasta=3",                 # invertido
    "/api/sector?desde=5&hasta=20",                # sentidos distintos
    "/api/sector?desde=0&hasta=40",                # andén que no existe
])
def test_parametros_invalidos_responden_400_con_el_mensaje_del_simulador(ruta):
    respuesta = client.get(ruta)
    assert respuesta.status_code == 400
    assert respuesta.json()["detail"]                 # el texto viene del ValueError


@pytest.mark.parametrize("ruta", ["/api/alertas?limite=abc", "/api/esperas?minimo=dos", "/api/sector?desde=0"])
def test_parametros_que_no_son_enteros_los_rechaza_fastapi(ruta):
    assert client.get(ruta).status_code == 422


# --- Órdenes (POST) ----------------------------------------------------------

def test_avanzar_suma_un_tick_de_10_segundos():
    respuesta = client.post("/api/avanzar")
    assert respuesta.status_code == 200
    assert (respuesta.json()["minuto"], respuesta.json()["hora"]) == (1, "05:30:10")
    assert respuesta.json() == api.simulador.estado()


def test_pausar_detiene_el_reloj_y_reanudar_lo_mueve():
    assert client.post("/api/pausar").json()["en_pausa"] is True
    assert client.post("/api/avanzar").json()["minuto"] == 0
    assert client.post("/api/reanudar").json()["en_pausa"] is False
    assert client.post("/api/avanzar").json()["minuto"] == 1


def test_atender_sin_alertas_responde_409():
    respuesta = client.post("/api/atender")
    assert respuesta.status_code == 409
    assert "alertas" in respuesta.json()["detail"]
    assert len(client.get("/api/estado").json()["buses"]) == 46


def test_atender_despacha_un_expreso_hacia_la_alerta_mas_urgente():
    avanzar(530)
    respuesta = client.post("/api/atender")
    assert respuesta.status_code == 200
    r = respuesta.json()
    assert set(r) == {"bus", "anden_destino", "estado"}
    assert r["anden_destino"] == 2 and r["bus"] == 46
    bus = r["estado"]["buses"][46]
    assert bus["expreso"] is True and bus["anden_destino"] == 2 and bus["en_transito"] is True
    assert r["estado"]["ultima_accion"] == "despachar_bus"


def test_atender_y_deshacer_quita_el_expreso():
    avanzar(530)
    client.post("/api/atender")
    respuesta = client.post("/api/deshacer")
    assert respuesta.status_code == 200
    assert set(respuesta.json()) == {"mensaje", "estado"}
    assert respuesta.json()["mensaje"] == "Se deshizo el último despacho"
    assert len(respuesta.json()["estado"]["buses"]) == 46


def test_deshacer_devuelve_el_mensaje_del_simulador():
    client.post("/api/pausar")
    respuesta = client.post("/api/deshacer").json()
    assert respuesta["mensaje"] == "Se reanudó la simulación"
    assert respuesta["estado"]["en_pausa"] is False


def test_deshacer_sin_acciones_devuelve_null():
    assert client.post("/api/deshacer").json()["mensaje"] is None


def test_reiniciar_la_tarde():
    avanzar(10)
    respuesta = client.post("/api/reiniciar", json={"escenario": "tarde"})
    assert respuesta.status_code == 200
    e = respuesta.json()
    assert (e["escenario"], e["hora"], e["minuto"], len(e["buses"])) == ("tarde", "17:00:00", 0, 52)
    assert client.get("/api/ruta").json()["escenario"] == "tarde"


def test_reiniciar_crea_un_simulador_nuevo_y_reproducible():
    viejo = api.simulador
    avanzar(20)
    a = client.get("/api/estado").json()
    client.post("/api/reiniciar")
    assert api.simulador is not viejo and api.simulador.esperas.esta_vacio()
    avanzar(20)
    assert client.get("/api/estado").json() == a          # misma semilla, misma simulación


def test_reiniciar_con_escenario_desconocido_responde_400_y_no_cambia_nada():
    avanzar(3)
    antes = api.simulador
    respuesta = client.post("/api/reiniciar", json={"escenario": "noche"})
    assert respuesta.status_code == 400
    assert api.simulador is antes and client.get("/api/estado").json()["minuto"] == 3


def test_agregar_bus_ya_no_existe():
    """Se reemplazó por /api/atender (el despacho desde el portal más cercano)."""
    assert client.post("/api/agregar-bus").status_code in (404, 405)


def test_get_a_una_ruta_post_no_hace_nada():
    """
    La barra del navegador siempre pide con GET. Como /api/avanzar solo acepta
    POST, la petición la atiende la web montada en "/", que responde 404 sin
    ejecutar nada: el reloj no se mueve.
    """
    respuesta = client.get("/api/avanzar")
    assert respuesta.status_code == 404
    assert client.get("/api/estado").json()["minuto"] == 0


# --- Simulacro de colapso y saltos de tiempo ------------------------------------

def test_avanzar_varios_ticks_de_una_vez():
    r = client.post("/api/avanzar?ticks=90")
    assert r.status_code == 200 and (r.json()["minuto"], r.json()["hora"]) == (90, "05:45:00")


@pytest.mark.parametrize("ticks", [0, -3, 1081])
def test_avanzar_con_ticks_invalidos_responde_400(ticks):
    assert client.post(f"/api/avanzar?ticks={ticks}").status_code == 400
    assert client.get("/api/estado").json()["minuto"] == 0


def test_reiniciar_con_la_mitad_de_la_flota():
    r = client.post("/api/reiniciar", json={"escenario": "manana", "porcentaje_flota": 50})
    assert r.status_code == 200 and len(r.json()["buses"]) == 23
    assert client.get("/api/ruta").json()["porcentaje_flota"] == 50


def test_reiniciar_con_porcentaje_invalido_responde_400():
    antes = api.simulador
    assert client.post("/api/reiniciar", json={"porcentaje_flota": 0}).status_code == 400
    assert api.simulador is antes



# ---------------------------- elegir la ruta (Fase 3, etapa 5.4) ----------------------------

def test_rutas_lista_las_38_y_dice_cual_corre():
    r = client.get("/api/rutas").json()
    assert r["actual"] == "B28-F28"
    assert len(r["rutas"]) == 38
    assert r["rutas"][0]["servicios"][0]["codigo"] == "B28"


def test_reiniciar_con_otra_ruta_la_simula_y_la_conserva():
    r = client.post("/api/reiniciar", json={"ruta": "C17-H17"})
    assert r.status_code == 200
    assert {b["servicio"] for b in r.json()["buses"]} <= {"C17", "H17"}
    ruta = client.get("/api/ruta").json()
    assert ruta["id"] == "C17-H17" and ruta["andenes"][0]["servicio"] == "C17"
    assert client.get("/api/rutas").json()["actual"] == "C17-H17"
    # Cambiar de escenario (o la flota) sin decir la ruta conserva la que corre
    client.post("/api/reiniciar", json={"escenario": "tarde"})
    assert client.get("/api/ruta").json()["id"] == "C17-H17"
    # Sin cuerpo todo vuelve al inicio: B28/F28 en la mañana
    client.post("/api/reiniciar")
    ruta = client.get("/api/ruta").json()
    assert (ruta["id"], ruta["escenario"]) == ("B28-F28", "manana")


def test_reiniciar_con_ruta_desconocida_responde_400_y_no_cambia_nada():
    antes = client.get("/api/estado").json()
    r = client.post("/api/reiniciar", json={"ruta": "Z99-Z98"})
    assert r.status_code == 400
    assert "desconocida" in r.json()["detail"]
    assert client.get("/api/estado").json() == antes
