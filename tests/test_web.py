"""
Pruebas de humo de la interfaz web (capa 3) con Playwright.

Playwright abre un navegador de verdad (Chromium, sin ventana) controlado por
código. Estas pruebas solo comprueban que lo principal enciende y responde; el
comportamiento del simulador ya lo prueban test_simulador.py y test_api.py.

Necesitan una vez:  python -m playwright install chromium
Si Playwright o Chromium no están, se SALTAN (no hacen fallar las demás pruebas).
"""

import json
import socket
import subprocess
import sys
import time
import urllib.request

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

PUERTO = 8765
URL = f"http://127.0.0.1:{PUERTO}/"


def _libre(puerto):
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", puerto)) != 0


@pytest.fixture(scope="module")
def servidor():
    """Levanta la app con uvicorn en otro proceso (un Simulador propio) y la apaga al final."""
    if not _libre(PUERTO):
        pytest.skip(f"El puerto {PUERTO} está ocupado")
    proceso = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "api.main:app", "--port", str(PUERTO)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    for _ in range(60):
        try:
            urllib.request.urlopen(URL + "api/salud", timeout=1)
            break
        except OSError:
            time.sleep(0.25)
    else:
        proceso.kill()
        pytest.fail("El servidor no arrancó")
    yield URL
    proceso.kill()
    proceso.wait()


@pytest.fixture(scope="module")
def navegador():
    with sync_api.sync_playwright() as p:
        try:
            nav = p.chromium.launch()
        except Exception as error:          # Chromium no descargado
            pytest.skip(f"Chromium no disponible: {error}")
        yield nav
        nav.close()


@pytest.fixture
def pagina(servidor, navegador):
    """Página nueva, con la simulación reiniciada (mañana, flota completa)."""
    urllib.request.urlopen(urllib.request.Request(servidor + "api/reiniciar", data=b"", method="POST"))
    contexto = navegador.new_context(viewport={"width": 1600, "height": 900})
    pag = contexto.new_page()
    errores = []
    pag.on("pageerror", lambda e: errores.append(str(e)))
    pag.goto(servidor)
    pag.wait_for_function("document.querySelectorAll('#lista-estaciones li').length === 13")
    pag.errores = errores
    yield pag
    contexto.close()


def test_carga_mapa_andenes_y_recorrido_sin_errores(pagina):
    assert pagina.locator("#reloj-hora").inner_text() == "05:30:00"
    assert pagina.locator(".leaflet-tile").count() > 0                        # mapa base
    assert pagina.locator("path.leaflet-interactive").count() == 26           # andenes
    assert pagina.locator(".bus").count() == 46                               # flota de la mañana
    assert pagina.locator(".leaflet-red-pane canvas").count() == 1            # la red troncal (Fase 3)
    assert pagina.errores == []


def test_reproducir_avanza_el_reloj_y_pausar_lo_detiene(pagina):
    pagina.click("#boton-reproducir")
    pagina.wait_for_function("document.getElementById('reloj-hora').textContent !== '05:30:00'")
    pagina.click("#boton-reproducir")
    pagina.wait_for_timeout(600)
    hora = pagina.locator("#reloj-hora").inner_text()
    pagina.wait_for_timeout(800)
    assert pagina.locator("#reloj-hora").inner_text() == hora


def test_simulacro_de_colapso_y_atender(pagina):
    pagina.click("#boton-simulacro")
    pagina.wait_for_function("document.getElementById('kpi-buses').textContent === '23'")
    for _ in range(4):
        hora = pagina.locator("#reloj-hora").inner_text()
        pagina.click("#boton-saltar")
        pagina.wait_for_function(f"document.getElementById('reloj-hora').textContent !== '{hora}'")
    assert pagina.locator("#reloj-hora").inner_text() == "06:30:00"
    assert pagina.locator("#lista-alertas li").count() >= 2
    # Jerarquía de alertas: solo la raíz del montículo va en rojo y lleva el pulso en el mapa
    assert pagina.locator(".alerta--raiz").count() == 1
    assert pagina.locator(".pulso-urgente").count() == 1
    pagina.click("#boton-atender")
    pagina.wait_for_selector(".aviso:has-text('Expreso despachado')")
    assert pagina.locator(".pastilla--camino").count() == 1
    assert pagina.locator(".bus--expreso").count() == 1


def test_clic_en_una_estacion_abre_su_ficha_y_esc_la_cierra(pagina):
    pagina.locator(".estacion__boton").nth(2).click()
    pagina.wait_for_selector("#ficha:not([hidden])")
    assert pagina.locator("#ficha-nombre").inner_text() == "Banderas"
    assert pagina.locator(".estacion--elegida").count() == 1
    pagina.keyboard.press("Escape")
    pagina.wait_for_selector("#ficha", state="hidden")


def test_modo_presentacion_oculta_los_paneles(pagina):
    pagina.click("#boton-presentacion")
    assert not pagina.locator(".panel").is_visible()
    assert not pagina.locator(".recorrido").is_visible()
    # El atajo P solo actúa con el foco en la página (no en un botón o un control)
    pagina.evaluate("document.activeElement.blur()")
    pagina.keyboard.press("p")
    assert pagina.locator(".panel").is_visible()


def test_pestanas_de_la_columna_izquierda(pagina):
    assert pagina.locator("#recorrido").is_visible()
    pagina.click("#pestana-viaje")
    assert pagina.locator("#viaje").is_visible()
    assert not pagina.locator("#recorrido").is_visible()
    assert pagina.get_attribute("#pestana-viaje", "aria-selected") == "true"
    # Con el teclado: la flecha derecha pasa a la siguiente pestaña
    pagina.keyboard.press("ArrowRight")
    assert pagina.locator("#alcance").is_visible()
    assert pagina.evaluate("document.activeElement.id") == "pestana-alcance"
    pagina.click("#pestana-recorrido")
    assert pagina.locator("#lista-estaciones").is_visible()


def _api(servidor, ruta):
    """GET a la API del servidor de prueba, como JSON."""
    with urllib.request.urlopen(servidor + ruta) as respuesta:
        return json.loads(respuesta.read())


def _elegir_en_buscador(pagina, selector, texto):
    pagina.fill(selector, texto)
    pagina.wait_for_selector(f"{selector}-sugerencias [role=option]")
    pagina.keyboard.press("Enter")


def _servicios_en(red, nombre):
    """Cuántas fichas de servicio debe mostrar la ficha de la estación 'nombre'."""
    estacion = next(e["id"] for e in red["estaciones"] if e["nombre"] == nombre)
    return sum(1 for s in red["servicios"] if estacion in s["paradas"])


def test_buscar_una_estacion_abre_su_ficha_y_resalta_un_servicio(pagina, servidor):
    _elegir_en_buscador(pagina, "#buscar-estacion", "portal a")
    pagina.wait_for_selector("#ficha-red:not([hidden])")
    assert pagina.locator("#ficha-red-nombre").inner_text() == "Portal Américas"
    red = _api(servidor, "api/red")
    fichas = pagina.locator("#ficha-red-servicios button")
    assert fichas.count() == _servicios_en(red, "Portal Américas")
    fichas.first.click()
    assert fichas.first.get_attribute("aria-pressed") == "true"
    assert "paradas" in pagina.locator("#ficha-red-servicio").inner_text()
    assert pagina.locator(".leaflet-resalte-pane path").count() > 0       # recorrido dibujado
    pagina.keyboard.press("Escape")
    pagina.wait_for_selector("#ficha-red", state="hidden")
    assert pagina.locator(".leaflet-resalte-pane path").count() == 0


def test_alcance_muestra_lo_mismo_que_la_api(pagina, servidor):
    pagina.click("#pestana-alcance")
    _elegir_en_buscador(pagina, "#alcance-origen", "portal norte")
    pagina.wait_for_selector(".insignia-alcance")
    # Mover el control a 2 paradas (fill no sirve en un range: se cambia y se avisa)
    pagina.eval_on_selector("#alcance-paradas",
                            "(c) => { c.value = 2; c.dispatchEvent(new Event('input')); }")
    origen = next(e["id"] for e in _api(servidor, "api/estaciones?buscar=portal%20norte"))
    esperado = _api(servidor, f"api/alcance?origen={origen}&paradas=2")["estaciones"]
    pagina.wait_for_function(f"document.querySelectorAll('.insignia-alcance').length === {len(esperado)}")
    assert pagina.locator(".alcance__estacion").count() == len(esperado) - 1   # sin la de salida
    # Un solo grupo por número de paradas, de menor a mayor, aunque la API las entregue por id.
    # Se mira con 3 paradas: desde Portal Norte, Calle 100 (a 2) llega después de las de 3.
    pagina.eval_on_selector("#alcance-paradas",
                            "(c) => { c.value = 3; c.dispatchEvent(new Event('input')); }")
    con_tres = _api(servidor, f"api/alcance?origen={origen}&paradas=3")["estaciones"]
    pagina.wait_for_function(f"document.querySelectorAll('.insignia-alcance').length === {len(con_tres)}")
    grupos = [int(g) for g in pagina.eval_on_selector_all(".alcance__grupo", "(gs) => gs.map((g) => g.dataset.tramos)")]
    assert grupos == sorted({e["tramos"] for e in con_tres if e["tramos"] > 0})
    # Al volver al Recorrido, los números se quitan del mapa
    pagina.click("#pestana-recorrido")
    assert pagina.locator(".insignia-alcance").count() == 0


def test_cambiar_a_la_tarde_recarga_la_red(pagina, servidor):
    pagina.click("[data-escenario=tarde]")
    pagina.wait_for_selector(".aviso:has-text('pico de la tarde')")
    _elegir_en_buscador(pagina, "#buscar-estacion", "portal a")
    pagina.wait_for_selector("#ficha-red:not([hidden])")
    red_tarde = _api(servidor, "api/red")
    assert red_tarde["escenario"] == "tarde"
    assert pagina.locator("#ficha-red-servicios button").count() == _servicios_en(red_tarde, "Portal Américas")


def test_elegir_una_troncal_dice_si_corre_la_simulacion(pagina, servidor):
    red = _api(servidor, "api/red")
    zonas = sorted({e["zona"] for e in red["estaciones"]})
    fichas = pagina.locator("#troncales-fichas button")
    assert [fichas.nth(i).inner_text() for i in range(fichas.count())] == zonas

    # Américas (F): el FB28 para en 6 de sus estaciones
    pagina.click("#troncales-fichas [data-zona=F]")
    assert pagina.get_attribute("#troncales-fichas [data-zona=F]", "aria-pressed") == "true"
    en_f = sum(1 for e in red["estaciones"] if e["zona"] == "F")
    assert f"{en_f} estaciones" in pagina.locator("#troncales-nombre").inner_text()
    assert "para en 6 de sus estaciones" in pagina.locator("#troncales-nota").inner_text()

    # Suba (C): el FB28 no pasa por ahí; la nota dice cuántas rutas de esa troncal se pueden simular
    pagina.click("#troncales-fichas [data-zona=C]")
    assert pagina.get_attribute("#troncales-fichas [data-zona=F]", "aria-pressed") == "false"
    en_c = sum(1 for r in _api(servidor, "api/rutas")["rutas"] if "C" in r["zonas"])
    assert f"Aquí paran {en_c} rutas que se pueden simular" in pagina.locator("#troncales-nota").inner_text()

    pagina.click("#troncales-todas")
    assert pagina.locator("#troncales-detalle").is_hidden()
    assert pagina.locator("#troncales-fichas [aria-pressed=true]").count() == 0
    assert pagina.errores == []


def test_la_linea_del_recorrido_va_en_el_color_de_cada_troncal(pagina, servidor):
    color = {e["nombre"]: e["color"] for e in _api(servidor, "api/red")["estaciones"]}
    nombres = pagina.locator(".estacion__nombre")
    lineas = pagina.locator(".estacion__linea")
    for i in range(nombres.count()):
        pintado = lineas.nth(i).evaluate("(e) => e.style.getPropertyValue('--troncal')")
        assert pintado.lower() == color[nombres.nth(i).inner_text()].lower()


def _codigos_del_rutero(pagina):
    return [c.inner_text() for c in pagina.locator("#viaje-rutero .codigo").all()]


def _esperar_etiquetas_del_viaje(pagina, cuantas):
    # Leaflet desvanece en 0,2 s las etiquetas que quita: se espera a que terminen
    pagina.wait_for_function(f"document.querySelectorAll('.etiqueta-viaje').length === {cuantas}")


def test_viaje_muestra_las_dos_opciones_de_la_api(pagina, servidor):
    pagina.click("#pestana-viaje")
    pagina.click("#viaje-ejemplo")                      # Portal Usme -> Portal Suba
    pagina.wait_for_selector("#viaje-rutero li")
    red = _api(servidor, "api/red")
    ids = {e["nombre"]: e["id"] for e in red["estaciones"]}
    for criterio in ("tiempo", "transbordos"):
        camino = _api(servidor, f"api/camino?origen={ids['Portal Usme']}&destino={ids['Portal Suba']}&criterio={criterio}")
        opcion = pagina.locator(f".opcion[data-criterio={criterio}]")
        assert f"{round(camino['minutos'])} min" in opcion.inner_text()
        opcion.click()
        assert opcion.get_attribute("aria-pressed") == "true"
        assert _codigos_del_rutero(pagina) == [t["servicio"] for t in camino["tramos"]]
        # En el mapa: el trazo del viaje y un nombre por salida, cambio y llegada
        assert pagina.locator(".leaflet-resalte-pane path").count() > 0
        _esperar_etiquetas_del_viaje(pagina, camino["buses"] + 1)
    # Otra pestaña: el viaje sale del mapa
    pagina.click("#pestana-recorrido")
    _esperar_etiquetas_del_viaje(pagina, 0)
    assert pagina.errores == []


def test_viajar_desde_la_ficha_y_misma_estacion(pagina):
    _elegir_en_buscador(pagina, "#buscar-estacion", "portal norte")
    pagina.wait_for_selector("#ficha-red:not([hidden])")
    nombre = pagina.locator("#ficha-red-nombre").inner_text()
    pagina.click("#ficha-red-viaje")
    assert pagina.get_attribute("#pestana-viaje", "aria-selected") == "true"
    assert pagina.input_value("#viaje-origen") == nombre
    assert pagina.evaluate("document.activeElement.id") == "viaje-destino"
    # Llegar a la misma estación de salida: no hay viaje
    _elegir_en_buscador(pagina, "#viaje-destino", "portal norte")
    pagina.wait_for_selector("#viaje-resultado .vacio:has-text('no hay viaje que planear')")
    assert "no hay viaje que planear" in pagina.locator("#viaje-anuncio").inner_text()


def _esperar_ruta(pagina, estaciones):
    pagina.wait_for_function(f"document.querySelectorAll('#lista-estaciones li').length === {estaciones}")


def test_cambiar_la_ruta_simulada_desde_el_selector(pagina, servidor):
    pagina.click("#boton-rutas")
    assert pagina.locator("#rutas").is_visible()
    assert pagina.locator(".ruta").count() == 38
    assert pagina.get_attribute(".ruta[data-ruta='B28-F28']", "aria-current") == "true"
    # El buscador filtra sin importar tildes ni mayúsculas
    pagina.fill("#rutas-buscar", "USME")
    assert pagina.locator(".ruta[data-ruta='C17-H17']").is_visible()
    assert not pagina.locator(".ruta[data-ruta='B28-F28']").is_visible()
    pagina.click(".ruta[data-ruta='C17-H17']")
    _esperar_ruta(pagina, 22)
    assert not pagina.locator("#rutas").is_visible()

    # La API dice que corre la C17/H17 y la página lo muestra en todos lados
    assert _api(servidor, "api/rutas")["actual"] == "C17-H17"
    assert pagina.inner_text("#ruta-codigos").split() == ["C17", "H17"]
    assert "C17/H17" in pagina.title()
    assert pagina.inner_text("#leyenda-bus-b") == "Bus C17, hacia Portal Suba"
    assert pagina.inner_text("#sector-destino-f") == "hacia Portal Usme"
    assert pagina.locator("#lista-estaciones .codigo--b").first.inner_text() == "C17"
    assert pagina.locator(".bus").count() == len(_api(servidor, "api/estado")["buses"])

    # Cambiar de franja conserva la ruta elegida
    pagina.click("[data-escenario=tarde]")
    pagina.wait_for_function("document.getElementById('reloj-escenario').textContent.includes('tarde')")
    _esperar_ruta(pagina, 22)
    assert _api(servidor, "api/ruta")["id"] == "C17-H17"
    assert pagina.errores == []


def test_simular_desde_la_troncal_y_desde_la_ficha_de_la_red(pagina, servidor):
    # Desde el selector de troncales: el selector de rutas abre filtrado por esa troncal
    pagina.click("#troncales-fichas [data-zona=K]")
    pagina.click("#troncales-rutas")
    en_k = [r["id"] for r in _api(servidor, "api/rutas")["rutas"] if "K" in r["zonas"]]
    assert pagina.locator(".ruta").count() == len(en_k)
    assert "troncal K" in pagina.inner_text("#rutas-filtro-texto")
    pagina.click("#rutas-todas")
    assert pagina.locator(".ruta").count() == 38
    pagina.keyboard.press("Escape")
    assert not pagina.locator("#rutas").is_visible()

    # Desde la ficha de una estación de la red: tocar un servicio y "Simular la ruta"
    _elegir_en_buscador(pagina, "#buscar-estacion", "portal usme")
    pagina.wait_for_selector("#ficha-red:not([hidden])")
    assert pagina.locator("#ficha-red-simular").is_hidden()
    pagina.click("#ficha-red-servicios button:has-text('H17')")
    assert pagina.inner_text("#ficha-red-simular") == "Simular la ruta C17/H17"
    pagina.click("#ficha-red-simular")
    _esperar_ruta(pagina, 22)
    assert _api(servidor, "api/ruta")["id"] == "C17-H17"
    assert pagina.locator("#ficha-red").is_hidden()
    assert pagina.errores == []


def test_letras_propias_cargan_desde_web_fuentes(pagina):
    cargadas = pagina.evaluate(
        "document.fonts.ready.then(() => [...document.fonts]"
        ".filter((f) => f.status === 'loaded').map((f) => f.family.replaceAll('\"', '')))"
    )
    assert "Barlow Semi Condensed" in cargadas
    assert "Atkinson Hyperlegible Next" in cargadas
