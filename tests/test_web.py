"""
Pruebas de humo de la interfaz web (capa 3) con Playwright.

Playwright abre un navegador de verdad (Chromium, sin ventana) controlado por
código. Estas pruebas solo comprueban que lo principal enciende y responde; el
comportamiento del simulador ya lo prueban test_simulador.py y test_api.py.

Necesitan una vez:  python -m playwright install chromium
Si Playwright o Chromium no están, se SALTAN (no hacen fallar las demás pruebas).
"""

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
