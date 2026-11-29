"""Pruebas del cargador de la ruta real (simulador/ruta.py)."""
import copy
import json

import pytest

from simulador.ruta import ARCHIVO_RUTA_FB28, cargar_ruta, validar_ruta


@pytest.fixture(scope="module")
def ruta():
    return cargar_ruta()


def test_carga_el_archivo_real_del_fb28(ruta):
    assert ruta["ruta"] == "28"
    assert ruta["num_andenes"] == 26 and len(ruta["andenes"]) == 26


def test_primera_mitad_b_y_segunda_f(ruta):
    sentidos = [a["sentido"] for a in ruta["andenes"]]
    assert sentidos == ["B"] * 13 + ["F"] * 13


def test_los_portales_aparecen_dos_veces_como_llegada_y_salida(ruta):
    a = ruta["andenes"]
    assert (a[0]["nombre"], a[0]["tipo"]) == ("Portal Américas", "salida_portal")
    assert a[12]["tipo"] == "llegada_portal" and a[12]["nombre"].startswith("Portal Norte")
    assert a[13]["tipo"] == "salida_portal" and a[13]["nombre"] == a[12]["nombre"]
    assert (a[25]["nombre"], a[25]["tipo"]) == ("Portal Américas", "llegada_portal")


def test_el_sentido_f_recorre_las_estaciones_al_reves(ruta):
    nombres = [a["nombre"] for a in ruta["andenes"]]
    assert nombres[13:] == nombres[:13][::-1]


def test_global_trae_capacidad_y_prioritarios(ruta):
    assert ruta["global"]["capacidad_bus"] == 250
    assert ruta["global"]["probabilidad_prioritario"] == 0.08


def test_archivo_inexistente_lanza_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        cargar_ruta(str(tmp_path / "no_existe.json"))


def test_carga_un_archivo_valido_cualquiera(tmp_path, ruta):
    archivo = tmp_path / "ruta.json"
    archivo.write_text(json.dumps(ruta), encoding="utf-8")
    assert cargar_ruta(str(archivo)) == ruta


def _danar(ruta, cambio):
    r = copy.deepcopy(ruta)
    cambio(r)
    return r


@pytest.mark.parametrize("cambio", [
    lambda r: r.pop("andenes"),
    lambda r: r.pop("global"),
    lambda r: r.update(num_andenes=24),                                  # no coincide
    lambda r: r["andenes"].pop(),                                        # no coincide
    lambda r: r["andenes"][3].update(id=7),                              # ids fuera de orden
    lambda r: r["andenes"][2].update(sentido="X"),                       # sentido inválido
    lambda r: r["andenes"][2].update(sentido="F"),                       # F en la mitad de B
    lambda r: r["andenes"][20].update(sentido="B"),                      # B en la mitad de F
    lambda r: r["andenes"][5].update(tipo="otro"),                       # tipo inválido
    lambda r: r["andenes"][0].update(tipo="intermedio"),                 # B no empieza en portal
    lambda r: r["andenes"][25].update(tipo="intermedio"),                # F no termina en portal
    lambda r: r["andenes"][4].pop("nombre"),
    lambda r: r["global"].pop("capacidad_bus"),
], ids=["sin_andenes", "sin_global", "num_andenes", "falta_anden", "id_desordenado",
        "sentido_invalido", "f_en_mitad_b", "b_en_mitad_f", "tipo_invalido",
        "b_sin_salida", "f_sin_llegada", "sin_nombre", "sin_capacidad"])
def test_rutas_mal_formadas_lanzan_error(ruta, cambio):
    with pytest.raises(ValueError):
        validar_ruta(_danar(ruta, cambio))


def test_ruta_impar_lanza_error(ruta):
    r = copy.deepcopy(ruta)
    r["andenes"] = r["andenes"][:3]
    r["num_andenes"] = 3
    with pytest.raises(ValueError):
        validar_ruta(r)


def test_la_ruta_por_defecto_es_la_del_repositorio():
    assert ARCHIVO_RUTA_FB28.replace("\\", "/").endswith("datos/ruta_fb28.json")


# ---------------------------- escenarios (bloque C) ----------------------------
from simulador.ruta import segundos_inicio


def test_la_ruta_real_trae_los_dos_escenarios(ruta):
    assert set(ruta["escenarios"]) == {"manana", "tarde"}
    assert ruta["escenarios"]["manana"]["flota_base"] == 46
    assert ruta["escenarios"]["tarde"]["tope_flota"] == 58


@pytest.mark.parametrize("hora, segundos", [("05:30", 19800), ("17:00", 61200), ("00:00", 0), ("23:59", 86340)])
def test_segundos_inicio(hora, segundos):
    assert segundos_inicio(hora) == segundos


@pytest.mark.parametrize("hora", ["5h30", "24:00", "12:60", "", "12:3a", None, "1:2:3"])
def test_hora_invalida_lanza_error(hora):
    with pytest.raises(ValueError):
        segundos_inicio(hora)


@pytest.mark.parametrize("cambio", [
    lambda r: r.pop("escenarios"),
    lambda r: r.update(escenarios={}),
    lambda r: r["escenarios"]["manana"].pop("tramos"),
    lambda r: r["escenarios"]["manana"]["tramos"].pop(),
    lambda r: r["escenarios"]["manana"]["tramos"][4].update(hasta=9),
    lambda r: r["escenarios"]["manana"]["tramos"][4].update(segundos=0),
    lambda r: r["escenarios"]["manana"]["tramos"][4].update(segundos=12.5),
    lambda r: r["escenarios"]["tarde"]["tasas_llegada"].pop(),
    lambda r: r["escenarios"]["tarde"]["tasas_llegada"][3].update(anden=5),
    lambda r: r["escenarios"]["tarde"]["tasas_llegada"][3].update(pasajeros_por_hora=-1),
    lambda r: r["escenarios"]["tarde"].update(hora_inicio="7 pm"),
    lambda r: r["escenarios"]["tarde"].update(flota_base=0),
    lambda r: r["escenarios"]["tarde"].update(flota_base=53),           # no suma por sentido
    lambda r: r["escenarios"]["tarde"].update(tope_flota=10),
], ids=["sin_escenarios", "escenarios_vacios", "sin_tramos", "falta_tramo", "tramo_mal_enlazado",
        "tramo_cero", "tramo_decimal", "falta_tasa", "tasa_desordenada", "tasa_negativa",
        "hora_invalida", "flota_cero", "flota_no_suma", "tope_menor"])
def test_escenarios_mal_formados_lanzan_error(ruta, cambio):
    with pytest.raises(ValueError):
        validar_ruta(_danar(ruta, cambio))
