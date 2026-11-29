import pytest
from estructuras.cola_circular import ColaCircular
from simulador.bus import Bus
from simulador.parada import Parada
from simulador.pasajero import Pasajero, PRIORIDAD_NORMAL


def ruta_de(n):
    paradas = [Parada(i, f"P{i}", 0.5) for i in range(n)]
    ruta = ColaCircular()
    for p in paradas:
        ruta.encolar(p)
    return paradas, ruta


def pasajero(id, origen, destino):
    return Pasajero(id, origen, destino, PRIORIDAD_NORMAL, 0)


def test_bus_nuevo_empieza_en_el_frente_de_su_ruta():
    paradas, ruta = ruta_de(3)
    bus = Bus(1, ruta, 10)
    assert bus.parada_actual is paradas[0]
    assert bus.cantidad_pasajeros() == 0
    assert bus.cupos_libres() == 10
    assert bus.ocupacion() == 0


def test_validaciones_del_constructor():
    _, ruta = ruta_de(3)
    with pytest.raises(ValueError):
        Bus(1, ruta, 0)
    with pytest.raises(ValueError):
        Bus(1, ColaCircular(), 10)


def test_subir_cupos_y_ocupacion():
    _, ruta = ruta_de(3)
    bus = Bus(1, ruta, 2)
    bus.subir(pasajero(1, 0, 1))
    assert bus.cupos_libres() == 1 and bus.ocupacion() == 0.5
    bus.subir(pasajero(2, 0, 2))
    assert bus.cupos_libres() == 0 and bus.ocupacion() == 1


def test_subir_con_bus_lleno_lanza_error():
    _, ruta = ruta_de(3)
    bus = Bus(1, ruta, 1)
    bus.subir(pasajero(1, 0, 1))
    with pytest.raises(ValueError):
        bus.subir(pasajero(2, 0, 2))


def test_bajar_en_solo_baja_a_los_de_ese_destino():
    _, ruta = ruta_de(4)
    bus = Bus(1, ruta, 10)
    for id, destino in [(1, 1), (2, 2), (3, 1), (4, 3), (5, 1)]:
        bus.subir(pasajero(id, 0, destino))
    assert bus.bajar_en(1) == 3          # consecutivos y separados: ninguno se salta
    assert bus.cantidad_pasajeros() == 2
    assert bus.total_transportados == 3
    assert bus.bajar_en(1) == 0
    # borrarposicion no conserva el orden (trae el último al hueco), por eso
    # se comparan ordenados: lo importante es QUIÉNES quedan a bordo.
    assert sorted(p.id for p in bus.pasajeros.mostrar()) == [2, 4]


def test_avanzar_recorre_la_ruta_y_da_la_vuelta():
    paradas, ruta = ruta_de(3)
    bus = Bus(1, ruta, 10)
    visitadas = []
    for _ in range(4):
        bus.avanzar()
        visitadas.append(bus.parada_actual.id)
    assert visitadas == [1, 2, 0, 1]


def test_dos_buses_con_rutas_propias_no_se_estorban():
    paradas, _ = ruta_de(3)
    rutas = []
    for _ in range(2):
        r = ColaCircular()
        for p in paradas:
            r.encolar(p)
        rutas.append(r)
    rutas[1].siguiente()                 # se rota ANTES de crear el bus
    b1, b2 = Bus(1, rutas[0], 5), Bus(2, rutas[1], 5)
    assert (b1.parada_actual.id, b2.parada_actual.id) == (0, 1)
    b1.avanzar()
    assert (b1.parada_actual.id, b2.parada_actual.id) == (1, 1)

# ---------------------------- servicio (bloque B, pieza B3) ----------------------------
def ruta_con_sentidos(sentidos):
    """ColaCircular de andenes con los sentidos dados, en orden."""
    ruta = ColaCircular()
    for i, s in enumerate(sentidos):
        ruta.encolar(Parada(i, f"A{i}", 0.5, s))
    return ruta


def test_servicio_es_sentido_mas_numero_de_ruta():
    assert Bus(0, ruta_con_sentidos(["B", "F"]), 10, "28").servicio() == "B28"
    assert Bus(0, ruta_con_sentidos(["F", "B"]), 10, "28").servicio() == "F28"


def test_servicio_cambia_solo_al_pasar_a_un_anden_de_otro_sentido():
    bus = Bus(0, ruta_con_sentidos(["B", "B", "F", "F"]), 10, "28")
    vistos = []
    for _ in range(5):
        vistos.append(bus.servicio())
        bus.avanzar()
    assert vistos == ["B28", "B28", "F28", "F28", "B28"]   # el anillo vuelve a B


def test_servicio_es_none_en_el_modo_generico():
    assert Bus(0, ruta_de(3)[1], 10).servicio() is None                  # sin número ni sentido
    assert Bus(0, ruta_con_sentidos(["B", "F"]), 10).servicio() is None   # sin número
    assert Bus(0, ruta_de(3)[1], 10, "28").servicio() is None            # sin sentido


def test_numero_ruta_por_defecto_es_none():
    assert Bus(0, ruta_de(2)[1], 10).numero_ruta is None
    assert Bus(0, ruta_de(2)[1], 10, "28").numero_ruta == "28"


def test_servicio_usa_el_numero_de_ruta_que_recibe():
    # Fase 3: otra ruta, otro número. El servicio no debe tener el "28" escrito a mano.
    assert Bus(0, ruta_con_sentidos(["F", "B"]), 10, "40").servicio() == "F40"


# ---------------------------- en estación / en tránsito (bloque C) ----------------------------
def test_el_bus_nace_en_estacion():
    bus = Bus(0, ruta_de(3)[1], 10)
    assert bus.en_estacion() and bus.ticks_restantes == 0 and bus.duracion_tramo == 0


def test_tramo_de_tres_ticks_llega_en_el_tercero():
    paradas, ruta = ruta_de(3)
    bus = Bus(0, ruta, 10)
    bus.iniciar_tramo(3)
    assert not bus.en_estacion() and (bus.ticks_restantes, bus.duracion_tramo) == (3, 3)
    assert bus.avanzar_en_tramo() is False and bus.parada_actual is paradas[0]
    assert bus.avanzar_en_tramo() is False and bus.ticks_restantes == 1
    assert bus.avanzar_en_tramo() is True                       # llegó
    assert bus.en_estacion() and bus.parada_actual is paradas[1] and bus.duracion_tramo == 0


def test_tramo_de_un_tick_es_el_avanzar_de_la_fase_1():
    paradas, ruta = ruta_de(2)
    bus = Bus(0, ruta, 10)
    bus.iniciar_tramo(1)
    assert bus.avanzar_en_tramo() is True and bus.parada_actual is paradas[1]


def test_avanzar_en_tramo_en_estacion_no_hace_nada():
    paradas, ruta = ruta_de(3)
    bus = Bus(0, ruta, 10)
    assert bus.avanzar_en_tramo() is False and bus.parada_actual is paradas[0]


@pytest.mark.parametrize("duracion", [0, -2, 1.5, "3", True])
def test_duracion_invalida_lanza_error(duracion):
    with pytest.raises(ValueError):
        Bus(0, ruta_de(2)[1], 10).iniciar_tramo(duracion)


def test_no_puede_salir_si_ya_va_en_transito():
    bus = Bus(0, ruta_de(2)[1], 10)
    bus.iniciar_tramo(4)
    with pytest.raises(ValueError):
        bus.iniciar_tramo(2)


def test_iniciar_tramo_a_mitad_de_camino():
    paradas, ruta = ruta_de(3)
    bus = Bus(0, ruta, 10)
    bus.iniciar_tramo(27, 10)                     # ya recorrió 17 de 27 ticks
    assert (bus.duracion_tramo, bus.ticks_restantes) == (27, 10)
    for _ in range(9):
        assert bus.avanzar_en_tramo() is False
    assert bus.avanzar_en_tramo() is True and bus.parada_actual is paradas[1]


@pytest.mark.parametrize("restantes", [0, 28, -1, 2.5, True])
def test_restantes_fuera_de_rango_lanza_error(restantes):
    with pytest.raises(ValueError):
        Bus(0, ruta_de(2)[1], 10).iniciar_tramo(27, restantes)


def test_ningun_bus_nace_despachado():
    assert Bus(0, ruta_de(2)[1], 10).anden_destino is None
