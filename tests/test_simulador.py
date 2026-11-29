import pytest
from simulador.simulador import Simulador
from simulador.pasajero import Pasajero, PRIORIDAD_ALTA, PRIORIDAD_NORMAL


def crear(paradas=4, buses=2, capacidad=10, tasa=0.5, prob=0.2, semilla=1):
    return Simulador(paradas, buses, capacidad, tasa, prob, semilla)


def ids_de_parada_de_buses(sim):
    return [sim.buses.posicion(i).parada_actual.id for i in range(sim.buses.tamano())]


def total_en_sistema(sim):
    """Pasajeros esperando + a bordo + que ya bajaron."""
    e = sum(sim.paradas.posicion(i).esperando() for i in range(sim.paradas.tamano()))
    a = sum(sim.buses.posicion(i).cantidad_pasajeros() for i in range(sim.buses.tamano()))
    b = sum(sim.buses.posicion(i).total_transportados for i in range(sim.buses.tamano()))
    return e + a + b


# ---------------------------- constructor ----------------------------
def test_crea_las_paradas_y_buses_pedidos():
    sim = crear(paradas=5, buses=3)
    assert sim.paradas.tamano() == 5 and sim.buses.tamano() == 3
    assert [sim.paradas.posicion(i).id for i in range(5)] == [0, 1, 2, 3, 4]
    assert sim.minuto == 0 and not sim.en_pausa and sim.historial.esta_vacio()


def test_los_buses_arrancan_repartidos_con_la_formula_de_rotaciones():
    assert ids_de_parada_de_buses(crear(paradas=4, buses=2)) == [0, 2]
    assert ids_de_parada_de_buses(crear(paradas=10, buses=4)) == [0, 2, 5, 7]


def test_cada_bus_tiene_su_propia_ruta():
    sim = crear(buses=3)
    rutas = [sim.buses.posicion(i).ruta for i in range(3)]
    assert rutas[0] is not rutas[1] and rutas[1] is not rutas[2]


@pytest.mark.parametrize("kwargs", [
    dict(paradas=1), dict(buses=0), dict(capacidad=0),
    dict(tasa=1.5), dict(tasa=-0.1), dict(prob=2),
])
def test_parametros_invalidos_lanzan_error(kwargs):
    with pytest.raises(ValueError):
        crear(**kwargs)


# ---------------------------- llegadas ----------------------------
def test_con_tasa_1_llega_un_pasajero_por_parada_y_por_tick():
    sim = crear(paradas=3, buses=1, tasa=1)
    sim._generar_llegadas()
    assert [sim.paradas.posicion(i).esperando() for i in range(3)] == [1, 1, 1]


@pytest.mark.parametrize("intentos", [0, -1, 2.5, "3", None])
def test_intentos_llegada_invalidos_lanzan_error(intentos):
    with pytest.raises(ValueError):
        Simulador(4, 2, 10, 0.5, 0.2, 1, intentos_llegada=intentos)


@pytest.mark.parametrize("extra", [{}, {"intentos_llegada": 1}])
def test_con_un_intento_la_simulacion_es_igual_que_antes(extra):
    # Valores tomados con el código ANTES de agregar intentos_llegada (misma semilla).
    sim = Simulador(5, 2, 4, 0.6, 0.3, 123, **extra)
    for _ in range(50):
        sim.avanzar_tick()
    assert sim.reporte() == {
        "minuto": 50, "pasajeros_generados": 143, "pasajeros_abordados": 136,
        "pasajeros_esperando": 7, "espera_promedio": 1.8088235294117647,
        "ocupacion_promedio": 0.845, "buses": 2,
    }
    assert [sim.paradas.posicion(i).esperando() for i in range(5)] == [0, 0, 1, 0, 6]
    assert sim.serie_esperando.mostrar() == [
        2, 3, 3, 1, 2, 5, 4, 3, 4, 3, 2, 2, 3, 4, 3, 4, 5, 6, 5, 8, 6, 6, 4, 5, 8,
        9, 9, 7, 8, 12, 10, 8, 7, 6, 8, 6, 6, 6, 7, 6, 5, 5, 6, 7, 8, 8, 8, 9, 9, 7,
    ]


def test_con_3_intentos_y_tasa_1_llegan_3_por_parada():
    sim = Simulador(4, 1, 10, 1.0, 0.2, 1, intentos_llegada=3)
    sim._generar_llegadas()
    assert [sim.paradas.posicion(i).esperando() for i in range(4)] == [3, 3, 3, 3]


def test_nunca_llegan_mas_de_k_por_parada_en_un_tick():
    k = 3
    sim = Simulador(5, 1, 10, 0.7, 0.2, 7, intentos_llegada=k)
    for _ in range(200):
        antes = [sim.paradas.posicion(i).total_llegados for i in range(5)]
        sim.avanzar_tick()
        despues = [sim.paradas.posicion(i).total_llegados for i in range(5)]
        assert all(0 <= d - a <= k for a, d in zip(antes, despues))


def test_con_tasa_0_no_llega_nadie():
    sim = crear(tasa=0)
    for _ in range(20):
        sim.avanzar_tick()
    assert total_en_sistema(sim) == 0


def test_destinos_siempre_validos_y_distintos_del_origen():
    sim = crear(paradas=4, buses=1, tasa=1, semilla=3)
    for _ in range(50):
        sim._generar_llegadas()
    for i in range(4):
        fila = sim.paradas.posicion(i).fila
        while not fila.esta_vacio():
            p = fila.desencolar()
            assert p.origen == i and p.destino != i and 0 <= p.destino < 4


def test_ids_de_pasajero_unicos():
    sim = crear(tasa=1, buses=1)
    for _ in range(5):
        sim._generar_llegadas()
    ids = []
    for i in range(sim.paradas.tamano()):
        fila = sim.paradas.posicion(i).fila
        while not fila.esta_vacio():
            ids.append(fila.desencolar().id)
    assert len(ids) == len(set(ids)) == 20


def test_probabilidad_de_prioritarios_en_los_extremos():
    for prob, esperado in [(1, PRIORIDAD_ALTA), (0, PRIORIDAD_NORMAL)]:
        sim = crear(tasa=1, prob=prob, buses=1)
        sim._generar_llegadas()
        assert sim.paradas.posicion(0).fila.frente().prioridad == esperado


def test_misma_semilla_misma_simulacion():
    a, b = crear(semilla=42), crear(semilla=42)
    for _ in range(30):
        a.avanzar_tick()
        b.avanzar_tick()
    assert a.estado() == b.estado() and a.reporte() == b.reporte()


# ---------------------------- tick ----------------------------
def test_cada_tick_avanza_el_reloj_y_los_buses_una_parada():
    sim = crear(paradas=4, buses=2, tasa=0)
    sim.avanzar_tick()
    assert sim.minuto == 1
    assert ids_de_parada_de_buses(sim) == [1, 3]
    for _ in range(3):
        sim.avanzar_tick()
    assert ids_de_parada_de_buses(sim) == [0, 2]          # dio la vuelta completa


def test_no_se_pierden_ni_se_inventan_pasajeros():
    sim = crear(paradas=5, buses=2, capacidad=4, tasa=0.6)
    generados = 0
    for _ in range(200):
        sim.avanzar_tick()
        generados = sim.reporte()["pasajeros_generados"]
        assert total_en_sistema(sim) == generados


def test_llegan_pasajeros_a_su_destino():
    sim = crear(paradas=4, buses=2, capacidad=10, tasa=0.3)
    for _ in range(100):
        sim.avanzar_tick()
    assert sum(sim.buses.posicion(i).total_transportados for i in range(2)) > 0


def test_nunca_se_supera_la_capacidad_del_bus():
    sim = crear(paradas=3, buses=1, capacidad=2, tasa=1)
    for _ in range(50):
        sim.avanzar_tick()
        assert sim.buses.posicion(0).cantidad_pasajeros() <= 2


def test_en_pausa_no_pasa_nada():
    sim = crear()
    sim.avanzar_tick()
    sim.pausar()
    antes = sim.estado()
    for _ in range(5):
        sim.avanzar_tick()
    despues = sim.estado()
    assert sim.minuto == 1
    assert despues["paradas"] == antes["paradas"] and despues["buses"] == antes["buses"]
    assert despues["eventos"] == []          # en pausa no ocurre nada que animar


def test_las_series_guardan_una_muestra_por_tick():
    sim = crear()
    for _ in range(7):
        sim.avanzar_tick()
    assert sim.serie_esperando.tamano() == 7 and sim.serie_ocupacion.tamano() == 7


# ---------------------------- acciones y deshacer ----------------------------
def test_agregar_bus_y_deshacer():
    sim = crear(buses=2)
    sim.agregar_bus()
    assert sim.buses.tamano() == 3
    assert sim.deshacer() == "Se quitó el último bus agregado"
    assert sim.buses.tamano() == 2 and sim.historial.esta_vacio()


def test_bus_nuevo_arranca_en_la_parada_mas_llena():
    sim = crear(paradas=4, buses=1, tasa=0)
    for n in range(3):
        sim.paradas.posicion(2).recibir(Pasajero(n, 2, 0, PRIORIDAD_NORMAL, 0))
    bus = sim.agregar_bus()
    assert bus.parada_actual.id == 2 and bus.id == 1


def test_pausar_reanudar_y_deshacer_en_orden_inverso():
    sim = crear()
    sim.pausar()
    sim.reanudar()
    assert not sim.en_pausa
    assert sim.deshacer() == "Se volvió a pausar la simulación" and sim.en_pausa
    assert sim.deshacer() == "Se reanudó la simulación" and not sim.en_pausa


def test_pausar_dos_veces_no_ensucia_el_historial():
    sim = crear()
    sim.pausar()
    sim.pausar()
    assert sim.historial.tamano() == 1


def test_deshacer_sin_acciones_devuelve_none():
    assert crear().deshacer() is None


def test_no_se_deshace_un_bus_con_pasajeros_y_la_accion_se_conserva():
    sim = crear(buses=1)
    bus = sim.agregar_bus()
    bus.subir(Pasajero(1, 0, 1, PRIORIDAD_NORMAL, 0))
    assert "No se puede deshacer" in sim.deshacer()
    assert sim.buses.tamano() == 2 and sim.historial.tamano() == 1
    bus.bajar_en(1)
    assert sim.deshacer() == "Se quitó el último bus agregado"


# ---------------------------- estado y reporte ----------------------------
def test_estado_tiene_los_datos_para_la_interfaz():
    sim = crear(paradas=3, buses=2)
    e = sim.estado()
    assert e["minuto"] == 0 and e["en_pausa"] is False
    assert len(e["paradas"]) == 3 and len(e["buses"]) == 2
    assert set(e["buses"][0]) == {"id", "parada", "pasajeros", "capacidad", "ocupacion", "servicio",
                                  "en_transito", "ticks_restantes", "duracion_tramo", "siguiente_parada",
                                  "expreso", "anden_destino"}
    assert set(e) == {"minuto", "hora", "escenario", "en_pausa", "paradas", "buses",
                      "eventos", "andenes_pendientes", "historial", "ultima_accion"}
    assert set(e["paradas"][0]) == {"id", "nombre", "esperando", "prioritarios", "sentido", "severidad"}


def test_estado_al_inicio_tiene_historial_vacio():
    e = crear().estado()
    assert e["historial"] == 0 and e["ultima_accion"] is None


def test_estado_informa_el_tope_de_la_pila_sin_sacarlo():
    sim = crear()
    sim.pausar()
    assert sim.estado()["historial"] == 1 and sim.estado()["ultima_accion"] == "pausar"
    sim.reanudar()
    sim.agregar_bus()
    e = sim.estado()
    assert e["historial"] == 3 and e["ultima_accion"] == "agregar_bus"
    assert sim.historial.tamano() == 3          # consultar estado() no cambia la Pila
    sim.deshacer()
    e = sim.estado()
    assert e["historial"] == 2 and e["ultima_accion"] == "reanudar"


def test_estado_conserva_la_accion_que_no_se_pudo_deshacer():
    sim = crear(buses=1)
    bus = sim.agregar_bus()
    bus.subir(Pasajero(1, 0, 1, PRIORIDAD_NORMAL, 0))
    sim.deshacer()
    e = sim.estado()
    assert e["historial"] == 1 and e["ultima_accion"] == "agregar_bus"


def test_reporte_al_inicio_no_divide_entre_cero():
    r = crear().reporte()
    assert r["espera_promedio"] == 0.0 and r["ocupacion_promedio"] == 0.0
    assert r["pasajeros_generados"] == 0 and r["buses"] == 2


def test_reporte_coherente_despues_de_simular():
    sim = crear(paradas=4, buses=2, tasa=0.5)
    for _ in range(100):
        sim.avanzar_tick()
    r = sim.reporte()
    assert r["minuto"] == 100
    assert r["pasajeros_abordados"] <= r["pasajeros_generados"]
    assert r["pasajeros_esperando"] <= r["pasajeros_generados"]
    assert r["espera_promedio"] >= 0 and 0 <= r["ocupacion_promedio"] <= 1


# ---------------------------- eventos y prioritarios (para animar la interfaz) ----------------------------
CAMPOS_EVENTO = {"bus", "parada", "bajaron", "esperando_antes", "prioritarios_antes", "cupos_antes",
                 "subieron", "prioritarios_subieron", "esperando_despues", "a_bordo", "siguiente_parada",
                 "cambio_servicio"}


def prioritarios_reales(parada):
    """Cuenta recorriendo la fila (sin usar el contador) cuántos prioritarios hay."""
    total = 0
    for k in range(parada.fila.cantidad_niveles):
        nodo = parada.fila.niveles.posicion(k).frente   # Cola de cada nivel
        while nodo is not None:
            if nodo.dato.es_prioritario():
                total += 1
            nodo = nodo.siguiente
    return total


def test_hay_un_evento_por_bus_en_cada_tick():
    sim = crear(buses=3)
    assert sim.eventos.tamano() == 0           # antes del primer tick no hay nada
    sim.avanzar_tick()
    assert sim.eventos.tamano() == 3
    assert [e["bus"] for e in sim.eventos.mostrar()] == [0, 1, 2]
    assert all(set(e) == CAMPOS_EVENTO for e in sim.eventos.mostrar())


def test_los_eventos_se_reemplazan_en_cada_tick():
    sim = crear(buses=2)
    sim.avanzar_tick()
    sim.avanzar_tick()
    assert sim.eventos.tamano() == 2           # solo los del último tick, no acumulados


def test_los_eventos_son_coherentes_con_lo_que_paso():
    sim = crear(paradas=5, buses=3, capacidad=4, tasa=0.7, prob=0.3, semilla=11)
    for _ in range(150):
        antes = [sim.buses.posicion(i).parada_actual.id for i in range(sim.buses.tamano())]
        sim.avanzar_tick()
        for e in sim.eventos.mostrar():
            assert e["parada"] == antes[e["bus"]]                       # parada donde abordó
            assert e["siguiente_parada"] == (e["parada"] + 1) % 5       # la ruta es circular
            assert 0 <= e["subieron"] <= e["cupos_antes"]               # nunca más que los cupos
            assert e["subieron"] <= e["esperando_antes"]
            assert e["esperando_despues"] == e["esperando_antes"] - e["subieron"]
            assert 0 <= e["prioritarios_subieron"] <= e["subieron"]
            assert e["a_bordo"] <= 4


def test_los_prioritarios_suben_primero_en_los_eventos():
    sim = crear(paradas=3, buses=1, capacidad=2, tasa=0, semilla=1)
    parada = sim.paradas.posicion(0)
    for n, prio in enumerate([PRIORIDAD_NORMAL, PRIORIDAD_NORMAL, PRIORIDAD_ALTA, PRIORIDAD_ALTA]):
        parada.recibir(Pasajero(n, 0, 1, prio, 0))
    sim.avanzar_tick()
    e = sim.eventos.posicion(0)
    assert e["esperando_antes"] == 4 and e["prioritarios_antes"] == 2
    assert e["subieron"] == 2 and e["prioritarios_subieron"] == 2       # sube la pareja prioritaria
    assert e["esperando_despues"] == 2 and parada.prioritarios_esperando == 0


def test_estado_incluye_prioritarios_y_eventos():
    sim = crear(paradas=3, buses=1, tasa=0)
    sim.paradas.posicion(1).recibir(Pasajero(0, 1, 0, PRIORIDAD_ALTA, 0))
    sim.paradas.posicion(1).recibir(Pasajero(1, 1, 2, PRIORIDAD_NORMAL, 0))
    e = sim.estado()
    assert e["paradas"][1]["esperando"] == 2 and e["paradas"][1]["prioritarios"] == 1
    assert e["eventos"] == []
    sim.avanzar_tick()
    assert len(sim.estado()["eventos"]) == 1


def test_el_contador_de_prioritarios_coincide_con_la_fila_real():
    sim = crear(paradas=4, buses=2, capacidad=3, tasa=0.8, prob=0.4, semilla=9)
    for _ in range(200):
        sim.avanzar_tick()
        for i in range(sim.paradas.tamano()):
            parada = sim.paradas.posicion(i)
            assert parada.prioritarios_esperando == prioritarios_reales(parada)


def test_el_reloj_avanza_un_minuto_por_tick():
    sim = crear()
    for esperado in range(1, 6):
        sim.avanzar_tick()
        assert sim.minuto == esperado

# ---------------------------- índice de esperas (AVL) ----------------------------
# Etapa 3, bloque A (piezas A1 y A2): cada pasajero que aborda entra al AVL
# del Simulador con la clave (espera en ticks, id).

def simular(ticks, **kwargs):
    """Crea un simulador con llegadas abundantes y avanza `ticks` veces."""
    datos = dict(paradas=6, buses=2, capacidad=5, tasa=0.8, prob=0.3, semilla=7)
    datos.update(kwargs)
    sim = crear(**datos)
    for _ in range(ticks):
        sim.avanzar_tick()
    return sim


def test_el_indice_de_esperas_arranca_vacio():
    sim = crear()
    assert sim.esperas.esta_vacio() and sim.esperas.tamano() == 0


def test_segundos_por_tick_por_defecto_es_60():
    assert crear().segundos_por_tick == 60
    assert Simulador(4, 2, 10, 0.5, 0.2, 1, segundos_por_tick=45).segundos_por_tick == 45


@pytest.mark.parametrize("spt", [0, -30, 2.5, "60", None])
def test_segundos_por_tick_invalidos_lanzan_error(spt):
    with pytest.raises(ValueError):
        Simulador(4, 2, 10, 0.5, 0.2, 1, segundos_por_tick=spt)


@pytest.mark.parametrize("ticks", [1, 10, 60])
def test_el_indice_tiene_exactamente_a_los_que_abordaron(ticks):
    sim = simular(ticks)
    assert sim.esperas.tamano() == sim.reporte()["pasajeros_abordados"]


def test_cada_abordaje_del_tick_entra_al_indice():
    sim = crear(paradas=6, buses=2, capacidad=5, tasa=0.8, semilla=3)
    for _ in range(20):
        antes = sim.esperas.tamano()
        sim.avanzar_tick()
        subieron = sum(e["subieron"] for e in sim.eventos.mostrar())
        assert sim.esperas.tamano() == antes + subieron


def test_el_indice_queda_balanceado_y_ordenado():
    sim = simular(80)
    assert sim.esperas.verificar_balance()
    claves = [clave for clave, _ in sim.esperas.en_orden().mostrar()]
    assert claves == sorted(claves)
    assert len(set(claves)) == len(claves)       # ninguna clave repetida


def test_la_clave_es_espera_e_id_y_el_valor_es_el_mismo_pasajero():
    sim = simular(40)
    for (espera, id_pasajero), pasajero in sim.esperas.en_orden().mostrar():
        assert isinstance(pasajero, Pasajero)
        assert pasajero.minuto_abordaje is not None        # solo los que abordaron
        assert espera == pasajero.tiempo_espera() and id_pasajero == pasajero.id


def test_el_valor_es_una_referencia_y_no_una_copia():
    sim = simular(15)
    a_bordo = [p for i in range(sim.buses.tamano())
               for p in sim.buses.posicion(i).pasajeros.mostrar()]
    assert a_bordo, "el escenario debe dejar gente a bordo"
    for p in a_bordo:
        assert sim.esperas.buscar((p.tiempo_espera(), p.id)) is p


def test_clave_espera_desempata_por_id():
    sim = crear()
    a = Pasajero(12, 0, 1, PRIORIDAD_NORMAL, 0)
    b = Pasajero(40, 0, 1, PRIORIDAD_NORMAL, 0)
    c = Pasajero(3, 0, 1, PRIORIDAD_NORMAL, 0)
    a.minuto_abordaje = b.minuto_abordaje = 5      # misma espera: 5
    c.minuto_abordaje = 6                          # espera 6
    assert sim._clave_espera(a) == (5, 12)
    assert sim._clave_espera(a) < sim._clave_espera(b) < sim._clave_espera(c)


def test_maximo_del_indice_es_la_peor_espera():
    sim = simular(80)
    (peor, _), pasajero = sim.esperas.maximo()
    esperas = [p.tiempo_espera() for _, p in sim.esperas.en_orden().mostrar()]
    assert peor == max(esperas) == pasajero.tiempo_espera()


def test_el_indice_es_reproducible_con_la_misma_semilla():
    a, b = simular(50), simular(50)
    assert [c for c, _ in a.esperas.en_orden().mostrar()] == [c for c, _ in b.esperas.en_orden().mostrar()]


def test_en_pausa_el_indice_no_cambia():
    sim = simular(10)
    antes = sim.esperas.tamano()
    sim.pausar()
    for _ in range(5):
        sim.avanzar_tick()
    assert sim.esperas.tamano() == antes


def test_el_indice_no_cambia_el_resultado_de_la_simulacion():
    """Indexar no debe tocar el azar ni el reporte: misma semilla, mismo reporte de antes."""
    sim = simular(50)
    assert sim.reporte()["pasajeros_abordados"] == sim.esperas.tamano()
    suma = sum(p.tiempo_espera() for _, p in sim.esperas.en_orden().mostrar())
    total = sum(sim.paradas.posicion(i).suma_espera for i in range(sim.paradas.tamano()))
    assert suma == total


# ---------------------------- consultar_esperas (A3 y A4) ----------------------------
def sim_con_esperas(esperas_ticks, segundos_por_tick=60, prioritarios=()):
    """
    Simulador con el AVL armado a mano: un pasajero por cada espera dada (en
    ticks), todos en la parada 0 salvo los ids pares, que van a la parada 1.
    Los ids en `prioritarios` tienen prioridad alta.
    """
    sim = Simulador(4, 1, 10, 0.5, 0.2, 1, segundos_por_tick=segundos_por_tick)
    for id_p, espera in enumerate(esperas_ticks):
        prioridad = PRIORIDAD_ALTA if id_p in prioritarios else PRIORIDAD_NORMAL
        origen = 1 if id_p % 2 == 0 else 0
        p = Pasajero(id_p, origen, 3, prioridad, 0)
        p.minuto_abordaje = espera
        sim.esperas.insertar(sim._clave_espera(p), p)
    return sim


@pytest.mark.parametrize("spt, minutos, ticks", [
    (60, 0, 0), (60, 1, 1), (60, 5, 5),
    (30, 1, 2), (30, 3, 6),
    (45, 1, 2),       # 1 tick = 45 s no alcanza el minuto; 2 ticks = 90 s sí
    (45, 3, 4),       # 180 s / 45 = 4 exacto
    (90, 1, 1), (90, 2, 2),   # 2 min = 120 s -> 2 ticks (180 s); 1 tick (90 s) no alcanza
])
def test_minutos_a_ticks_redondea_hacia_arriba(spt, minutos, ticks):
    sim = Simulador(4, 1, 10, 0.5, 0.2, 1, segundos_por_tick=spt)
    assert sim._minutos_a_ticks(minutos) == ticks


def test_limites_espera_encierran_todas_las_claves_con_espera_suficiente():
    sim = crear()
    desde, hasta = sim._limites_espera(3)
    assert desde < (3, 0) < (3, 10**9) < hasta
    assert desde < (999, 5) < hasta
    assert not (desde <= (2, 10**9))           # espera 2 queda fuera


def test_con_45_segundos_por_tick_un_minuto_exige_dos_ticks():
    sim = sim_con_esperas([1, 2], segundos_por_tick=45)
    r = sim.consultar_esperas(1, 10)
    assert r["total"] == 1 and r["registros"][0]["id"] == 1
    assert r["registros"][0]["espera_minutos"] == 1.5


def test_frontera_con_numero_impar_de_ticks():
    # 30 s por tick: 3 ticks = 1,5 min. Entra con N = 1 y no con N = 2
    sim = sim_con_esperas([3], segundos_por_tick=30)
    assert sim.consultar_esperas(1, 10)["total"] == 1
    assert sim.consultar_esperas(2, 10)["total"] == 0


def test_consultar_esperas_igual_que_un_filtro_lineal():
    sim = simular(120)
    todos = [p for _, p in sim.esperas.en_orden().mostrar()]
    for minimo in (0, 1, 2, 5, 10, 1000):
        r = sim.consultar_esperas(minimo, 10**6)
        esperado = sorted((p for p in todos if p.tiempo_espera() >= minimo),
                          key=lambda p: (p.tiempo_espera(), p.id), reverse=True)
        assert r["total"] == len(esperado)
        assert [x["id"] for x in r["registros"]] == [p.id for p in esperado]


def test_minimo_cero_devuelve_a_todos():
    sim = simular(40)
    assert sim.consultar_esperas(0, 0)["total"] == sim.esperas.tamano()


def test_registros_peores_primero_y_recortados_al_limite():
    sim = sim_con_esperas([4, 9, 1, 9, 6])
    r = sim.consultar_esperas(0, 3)
    assert [(x["espera_minutos"], x["id"]) for x in r["registros"]] == [(9, 3), (9, 1), (6, 4)]
    assert r["total"] == 5                    # el total no se recorta


def test_limite_cero_solo_devuelve_el_resumen():
    sim = sim_con_esperas([4, 9])
    r = sim.consultar_esperas(0, 0)
    assert r["registros"] == [] and r["total"] == 2
    assert sum(f["total"] for f in r["resumen"]) == 2


def test_resumen_por_parada_y_prioridad():
    # ids 0..4 con esperas 2,8,5,3,7; pares -> parada 1, impares -> parada 0
    # prioritarios: 1 y 3 (los dos de la parada 0); normales: 0, 2 y 4
    sim = sim_con_esperas([2, 8, 5, 3, 7], prioritarios={1, 3})
    r = sim.consultar_esperas(3, 10)          # cumplen: id1(8), id2(5), id3(3), id4(7)
    filas = {f["parada"]: f for f in r["resumen"]}
    assert len(r["resumen"]) == sim.paradas.tamano()
    assert (filas[0]["prioritarios"], filas[0]["normales"], filas[0]["peor_espera_minutos"]) == (2, 0, 8)
    assert (filas[1]["prioritarios"], filas[1]["normales"], filas[1]["peor_espera_minutos"]) == (0, 2, 7)
    assert filas[2]["total"] == 0 and filas[2]["peor_espera_minutos"] is None
    assert filas[0]["nombre"] == sim.paradas.posicion(0).nombre


def test_resumen_suma_lo_mismo_que_el_total():
    sim = simular(100)
    for minimo in (0, 2, 6):
        r = sim.consultar_esperas(minimo, 5)
        assert sum(f["total"] for f in r["resumen"]) == r["total"]
        assert all(f["total"] == f["prioritarios"] + f["normales"] for f in r["resumen"])


def test_registros_traen_los_datos_del_pasajero():
    sim = sim_con_esperas([6], prioritarios={0})
    (x,) = sim.consultar_esperas(0, 10)["registros"]
    assert x == {"id": 0, "origen": 1, "destino": 3, "prioritario": True, "espera_minutos": 6}


def test_consultar_esperas_con_arbol_vacio():
    r = crear().consultar_esperas(0, 10)
    assert r["total"] == 0 and r["registros"] == [] and r["minimo_minutos"] == 0
    assert all(f["total"] == 0 for f in r["resumen"])


def test_consultar_esperas_no_cambia_el_arbol():
    sim = simular(50)
    antes = sim.esperas.en_orden().mostrar()
    sim.consultar_esperas(2, 3)
    assert sim.esperas.en_orden().mostrar() == antes and sim.esperas.verificar_balance()


def test_consultar_esperas_es_serializable_a_json():
    import json
    json.dumps(simular(30).consultar_esperas(1, 5))   # la API lo enviará tal cual


@pytest.mark.parametrize("minimo, limite", [
    (-1, 10), (1.5, 10), ("3", 10), (None, 10), (True, 10),
    (1, -1), (1, 2.0), (1, "5"), (1, False),
])
def test_consultar_esperas_con_parametros_invalidos_lanza_error(minimo, limite):
    with pytest.raises(ValueError):
        crear().consultar_esperas(minimo, limite)


# ---------------------------- modo ruta real (bloque B) ----------------------------
from simulador.ruta import cargar_ruta

RUTA = cargar_ruta()


def sim_ruta(**kwargs):
    """Ruta real "paso a paso": sin escenario, tasa pareja y tramos de 1 tick."""
    datos = dict(escenario=None, numero_buses=5, tasa_llegada=0.5, semilla=42,
                 intentos_llegada=3, segundos_por_tick=60)
    datos.update(kwargs)
    return Simulador.desde_ruta(RUTA, **datos)


def test_desde_ruta_crea_un_anden_por_posicion_del_anillo():
    sim = sim_ruta()
    assert sim.paradas.tamano() == 26
    for i in range(26):
        p, a = sim.paradas.posicion(i), RUTA["andenes"][i]
        assert (p.id, p.nombre, p.sentido) == (a["id"], a["nombre"], a["sentido"])


def test_desde_ruta_toma_capacidad_prioritarios_y_numero_del_json():
    sim = sim_ruta()
    assert sim.capacidad_bus == 250 and sim.probabilidad_prioritario == 0.08
    assert sim.numero_ruta == "28"
    assert all(sim.buses.posicion(i).capacidad_maxima == 250 for i in range(sim.buses.tamano()))


def test_andenes_de_llegada_de_portal_tienen_tasa_cero():
    sim = sim_ruta()
    for i in range(26):
        p = sim.paradas.posicion(i)
        esperado = 0.0 if RUTA["andenes"][i]["tipo"] == "llegada_portal" else 0.5
        assert p.tasa_llegada == esperado
    assert [i for i in range(26) if sim.paradas.posicion(i).tasa_llegada == 0] == [12, 25]


def test_en_los_andenes_de_llegada_nunca_llega_nadie():
    sim = sim_ruta(tasa_llegada=1.0)
    for _ in range(30):
        sim._generar_llegadas()
    assert sim.paradas.posicion(12).total_llegados == 0
    assert sim.paradas.posicion(25).total_llegados == 0


def test_modo_generico_no_tiene_sentido_ni_numero_de_ruta():
    sim = crear()
    assert sim.numero_ruta is None
    assert all(sim.paradas.posicion(i).sentido is None for i in range(sim.paradas.tamano()))


def test_numero_de_paradas_distinto_de_los_andenes_lanza_error():
    with pytest.raises(ValueError):
        Simulador(10, 2, 250, 0.5, 0.08, 1, ruta=RUTA)


def test_desde_ruta_equivale_al_constructor_con_ruta():
    a = sim_ruta()
    b = Simulador(26, 5, 250, 0.5, 0.08, 42, 3, ruta=RUTA)
    for _ in range(40):
        a.avanzar_tick()
        b.avanzar_tick()
    assert a.reporte() == b.reporte()


def test_la_ruta_real_simula_y_conserva_pasajeros():
    sim = sim_ruta()
    for _ in range(120):
        sim.avanzar_tick()
        assert total_en_sistema(sim) == sim._proximo_id
        for i in range(sim.buses.tamano()):
            assert sim.buses.posicion(i).cantidad_pasajeros() <= 250
    assert sim.esperas.tamano() == sim.reporte()["pasajeros_abordados"]


def test_la_ruta_real_es_reproducible_con_la_misma_semilla():
    a, b = sim_ruta(), sim_ruta()
    for _ in range(60):
        a.avanzar_tick()
        b.avanzar_tick()
    assert a.reporte() == b.reporte() and a.serie_esperando.mostrar() == b.serie_esperando.mostrar()


def test_la_ruta_real_no_modifica_el_diccionario_cargado():
    import copy
    antes = copy.deepcopy(RUTA)
    sim = sim_ruta()
    for _ in range(10):
        sim.avanzar_tick()
    assert RUTA == antes


# ---------------------------- servicio y cambio_servicio (pieza B3) ----------------------------
def test_los_buses_de_la_ruta_real_saben_su_numero_de_ruta():
    sim = sim_ruta()
    assert all(sim.buses.posicion(i).numero_ruta == "28" for i in range(sim.buses.tamano()))


def test_servicio_de_cada_bus_coincide_con_el_sentido_de_su_anden():
    sim = sim_ruta(numero_buses=26)
    for _ in range(30):
        for i in range(26):
            bus = sim.buses.posicion(i)
            assert bus.servicio() == bus.parada_actual.sentido + "28"
        sim.avanzar_tick()


def test_el_bus_cambia_de_b28_a_f28_en_portal_norte_y_vuelve_en_portal_americas():
    sim = sim_ruta(numero_buses=26)
    bus = sim.buses.posicion(12)                 # arranca en Portal Norte, llegada del B28
    assert bus.parada_actual.id == 12 and bus.servicio() == "B28"
    sim.avanzar_tick()
    assert bus.servicio() == "F28" and sim.eventos.posicion(12)["cambio_servicio"] is True
    bus25 = sim.buses.posicion(25)               # arrancó en Portal Américas (llegada del F28)
    assert bus25.servicio() == "B28" and sim.eventos.posicion(25)["cambio_servicio"] is True


def test_cambio_servicio_solo_en_los_dos_giros_de_portal():
    sim = sim_ruta(numero_buses=26)
    for _ in range(26):
        sim.avanzar_tick()
        for k in range(26):
            e = sim.eventos.posicion(k)
            # Solo cambia quien sale de un andén de llegada (12 -> 13 o 25 -> 0)
            assert e["cambio_servicio"] == (e["parada"] in (12, 25))
            assert e["siguiente_parada"] == (e["parada"] + 1) % 26


def test_en_el_modo_generico_nunca_hay_cambio_de_servicio():
    sim = crear(paradas=5, buses=3)
    for _ in range(12):
        sim.avanzar_tick()
        assert not any(e["cambio_servicio"] for e in sim.eventos.mostrar())


def test_estado_informa_servicio_y_sentido():
    sim = sim_ruta(numero_buses=4)
    e = sim.estado()
    for b in e["buses"]:
        bus = sim.buses.posicion(b["id"])
        assert b["servicio"] == bus.servicio() and b["servicio"] in ("B28", "F28")
    assert [p["sentido"] for p in e["paradas"]] == ["B"] * 13 + ["F"] * 13
    g = crear().estado()
    assert all(b["servicio"] is None for b in g["buses"]) and all(p["sentido"] is None for p in g["paradas"])


def test_estado_de_la_ruta_real_es_serializable_a_json():
    import json
    sim = sim_ruta()
    sim.avanzar_tick()
    json.dumps(sim.estado())


# ---------------------------- destino aguas abajo (pieza B4) ----------------------------
def test_fin_de_sentido_es_el_portal_de_llegada():
    sim = sim_ruta()
    fines = [sim._fin_de_sentido(sim.paradas.posicion(i)) for i in range(26)]
    assert fines == [12] * 13 + [25] * 13


def test_destinos_siempre_adelante_y_en_el_mismo_sentido():
    sim = sim_ruta(tasa_llegada=1.0)
    for _ in range(40):
        sim._generar_llegadas()
    revisados = 0
    for i in range(26):
        parada = sim.paradas.posicion(i)
        fin = sim._fin_de_sentido(parada)
        while not parada.fila.esta_vacio():
            p = parada.fila.desencolar()
            assert p.origen == i and i < p.destino <= fin
            assert sim.paradas.posicion(p.destino).sentido == parada.sentido
            revisados += 1
    assert revisados > 1000


def test_cada_destino_posible_sale_alguna_vez():
    sim = sim_ruta()
    banderas = sim.paradas.posicion(2)            # sentido B: destinos 3..12
    destinos = {sim._elegir_destino(banderas) for _ in range(2000)}
    assert destinos == set(range(3, 13))
    salida_norte = sim.paradas.posicion(13)       # sentido F: destinos 14..25
    assert {sim._elegir_destino(salida_norte) for _ in range(2000)} == set(range(14, 26))


def test_desde_el_penultimo_anden_solo_hay_un_destino():
    sim = sim_ruta()
    assert {sim._elegir_destino(sim.paradas.posicion(11)) for _ in range(50)} == {12}
    assert {sim._elegir_destino(sim.paradas.posicion(24)) for _ in range(50)} == {25}


@pytest.mark.parametrize("anden", [12, 25])
def test_no_hay_destino_desde_un_anden_de_llegada(anden):
    sim = sim_ruta()
    with pytest.raises(ValueError):
        sim._elegir_destino(sim.paradas.posicion(anden))


def test_nadie_da_la_vuelta_dentro_del_bus():
    """Todo el que va a bordo baja antes de que el bus cambie de sentido."""
    sim = sim_ruta(numero_buses=8, tasa_llegada=0.8)
    for _ in range(150):
        sim.avanzar_tick()
        for i in range(sim.buses.tamano()):
            bus = sim.buses.posicion(i)
            actual = bus.parada_actual
            for p in bus.pasajeros.mostrar():
                # su destino queda adelante (o es justo el andén al que acaba de llegar)
                assert actual.id <= p.destino <= sim._fin_de_sentido(actual)
                assert sim.paradas.posicion(p.destino).sentido == actual.sentido


def test_al_llegar_al_portal_el_bus_queda_vacio():
    sim = sim_ruta(numero_buses=26, tasa_llegada=0.8)
    for _ in range(80):
        sim.avanzar_tick()
        for e in sim.eventos.mostrar():
            if e["parada"] in (12, 25):          # andén de llegada: todos se bajan
                assert e["a_bordo"] == 0 and e["subieron"] == 0


def test_en_el_modo_generico_el_destino_puede_ser_cualquier_otra_parada():
    sim = crear(paradas=5)
    origen = sim.paradas.posicion(3)
    assert {sim._elegir_destino(origen) for _ in range(500)} == {0, 1, 2, 4}


# ---------------------------- escenarios y motor por ticks (bloque C: C2 y C3) ----------------------------
from simulador.simulador import INTENTOS_POR_TICK_RUTA, SEGUNDOS_POR_TICK_RUTA


def sim_escenario(escenario="manana", **kwargs):
    return Simulador.desde_ruta(RUTA, escenario, semilla=7, **kwargs)


def test_reloj_de_la_ruta_real_es_de_10_segundos_y_20_sorteos():
    sim = sim_escenario()
    assert (SEGUNDOS_POR_TICK_RUTA, INTENTOS_POR_TICK_RUTA) == (10, 20)
    assert sim.segundos_por_tick == 10 and sim.intentos_llegada == 20


@pytest.mark.parametrize("escenario, flota, tope, hora", [("manana", 46, 52, "05:30:00"), ("tarde", 52, 58, "17:00:00")])
def test_el_escenario_carga_flota_tope_y_hora(escenario, flota, tope, hora):
    sim = sim_escenario(escenario)
    assert sim.escenario == escenario and sim.buses.tamano() == flota and sim.tope_flota == tope
    assert sim.hora_simulada() == hora


def test_numero_de_buses_se_puede_cambiar_para_probar():
    assert sim_escenario(numero_buses=3).buses.tamano() == 3


def test_escenario_desconocido_lanza_error():
    with pytest.raises(ValueError):
        sim_escenario("noche")
    with pytest.raises(ValueError):
        Simulador(26, 5, 250, None, 0.08, ruta=RUTA, escenario="noche")


def test_escenario_sin_ruta_o_sin_tasa_lanza_error():
    with pytest.raises(ValueError):
        Simulador(4, 2, 10, 0.5, 0.2, escenario="manana")       # escenario sin ruta
    with pytest.raises(ValueError):
        Simulador(4, 2, 10, None, 0.2)                          # sin tasa ni escenario
    with pytest.raises(ValueError):
        Simulador.desde_ruta(RUTA, None, numero_buses=5)        # paso a paso sin tasa


@pytest.mark.parametrize("segundos, ticks", [(70, 7), (72, 7), (75, 8), (60, 6), (4, 1), (1430, 143), (416, 42)])
def test_segundos_a_ticks_redondea_al_mas_cercano_con_minimo_uno(segundos, ticks):
    assert sim_escenario()._segundos_a_ticks(segundos) == ticks


@pytest.mark.parametrize("escenario", ["manana", "tarde"])
def test_tramos_en_ticks_alineados_con_el_anillo(escenario):
    sim = sim_escenario(escenario)
    tramos = RUTA["escenarios"][escenario]["tramos"]
    assert sim.tramos.tamano() == 26
    for i in range(26):
        assert sim.tramos.posicion(i) == sim._segundos_a_ticks(tramos[i]["segundos"])
    assert sim.tramos.posicion(12) == sim.tramos.posicion(25) == 6          # retorno en el portal: 60 s


def test_sin_escenario_todos_los_tramos_duran_un_tick():
    for sim in (crear(), sim_ruta()):
        assert all(sim.tramos.posicion(i) == 1 for i in range(sim.tramos.tamano()))


def test_cada_anden_recibe_la_probabilidad_de_su_tasa_por_hora():
    sim = sim_escenario()
    tasas = RUTA["escenarios"]["manana"]["tasas_llegada"]
    for i in range(26):
        esperado = tasas[i]["pasajeros_por_hora"] * 10 / 3600 / 20
        if RUTA["andenes"][i]["tipo"] == "llegada_portal":
            esperado = 0.0
        assert sim.paradas.posicion(i).tasa_llegada == pytest.approx(esperado)
    assert sim.paradas.posicion(0).tasa_llegada == pytest.approx(0.2337, abs=1e-4)   # Portal Américas


def test_con_pocos_sorteos_la_probabilidad_pasaria_de_1():
    # Portal Américas: 4,67 pasajeros por tick no caben en 1 sorteo
    with pytest.raises(ValueError):
        sim_escenario(intentos_llegada=1)


def test_tasa_pareja_con_escenario_para_pruebas():
    sim = sim_escenario(tasa_llegada=0.1)
    assert [sim.paradas.posicion(i).tasa_llegada for i in (0, 5, 12, 25)] == [0.1, 0.1, 0.0, 0.0]


def test_llegadas_promedio_coinciden_con_la_tasa_real():
    sim = sim_escenario()
    ticks = 2000
    for _ in range(ticks):
        sim._generar_llegadas()
    portal = sim.paradas.posicion(0)
    esperado = 1682.8 * 10 / 3600 * ticks            # unos 9.349
    assert abs(portal.total_llegados - esperado) / esperado < 0.03


def test_la_hora_avanza_10_segundos_por_tick():
    sim = sim_escenario()
    for _ in range(6):
        sim.avanzar_tick()
    assert sim.hora_simulada() == "05:31:00"
    for _ in range(360 - 6):
        sim.avanzar_tick()
    assert sim.hora_simulada() == "06:30:00"


def test_sin_escenario_no_hay_hora_del_dia():
    assert crear().hora_simulada() is None and sim_ruta().hora_simulada() is None


def test_cada_bus_tarda_exactamente_la_duracion_de_su_tramo():
    """Invariante del bloque C: entre dos paradas seguidas de un bus pasan tramos[i] ticks."""
    sim = sim_escenario(numero_buses=10)
    ultima = {}                                      # bus -> (tick en que atendió, andén)
    revisados = 0
    for t in range(900):
        sim.avanzar_tick()
        for e in sim.eventos.mostrar():
            if e["bus"] in ultima:
                t0, anden = ultima[e["bus"]]
                assert e["parada"] == (anden + 1) % 26
                assert t - t0 == sim.tramos.posicion(anden)
                revisados += 1
            ultima[e["bus"]] = (t, e["parada"])
    assert revisados > 100


def test_los_buses_en_transito_no_atienden():
    sim = sim_escenario()
    for _ in range(120):
        en_estacion = {sim.buses.posicion(i).id for i in range(sim.buses.tamano())
                       if sim.buses.posicion(i).en_estacion()}
        sim.avanzar_tick()
        assert {e["bus"] for e in sim.eventos.mostrar()} == en_estacion


def test_en_transito_el_avance_va_de_cero_a_uno():
    sim = sim_escenario()
    for _ in range(50):
        sim.avanzar_tick()
        for i in range(sim.buses.tamano()):
            bus = sim.buses.posicion(i)
            if not bus.en_estacion():
                avance = 1 - bus.ticks_restantes / bus.duracion_tramo
                assert 0 <= avance < 1


@pytest.mark.parametrize("escenario", ["manana", "tarde"])
def test_escenario_conserva_pasajeros_capacidad_y_avl(escenario):
    sim = sim_escenario(escenario)
    for _ in range(360):                              # una hora simulada
        sim.avanzar_tick()
        for i in range(sim.buses.tamano()):
            assert sim.buses.posicion(i).cantidad_pasajeros() <= 250
    assert total_en_sistema(sim) == sim._proximo_id
    assert sim.esperas.tamano() == sim.reporte()["pasajeros_abordados"]
    assert sim.esperas.verificar_balance()


def test_escenario_reproducible_con_la_misma_semilla():
    a, b = sim_escenario("tarde"), sim_escenario("tarde")
    for _ in range(200):
        a.avanzar_tick()
        b.avanzar_tick()
    assert a.reporte() == b.reporte() and a.serie_esperando.mostrar() == b.serie_esperando.mostrar()


def test_consultar_esperas_usa_10_segundos_por_tick():
    sim = sim_escenario()
    for _ in range(200):
        sim.avanzar_tick()
    r = sim.consultar_esperas(1, 5)                   # 1 minuto = 6 ticks
    todos = [p for _, p in sim.esperas.en_orden().mostrar()]
    assert r["total"] == sum(1 for p in todos if p.tiempo_espera() >= 6)
    assert all(x["espera_minutos"] >= 1 for x in r["registros"])


# ---------------------------- flota base por sentido y en el tiempo (pieza C4) ----------------------------
def desfase_de(sim, bus):
    """Ticks que el bus lleva desde la salida del portal de su sentido."""
    mitad = 13
    inicio = 0 if bus.parada_actual.id < mitad else mitad
    t = sum(sim.tramos.posicion(j) for j in range(inicio, bus.parada_actual.id))
    if not bus.en_estacion():
        t += bus.duracion_tramo - bus.ticks_restantes
    return t


def buses_de(sim):
    return [sim.buses.posicion(i) for i in range(sim.buses.tamano())]


@pytest.mark.parametrize("escenario, b, f", [("manana", 34, 12), ("tarde", 11, 41)])
def test_la_flota_base_se_reparte_por_sentido_como_en_f7(escenario, b, f):
    sim = sim_escenario(escenario)
    servicios = [bus.servicio() for bus in buses_de(sim)]
    assert servicios.count("B28") == b and servicios.count("F28") == f
    assert servicios == ["B28"] * b + ["F28"] * f          # primero los B, luego los F
    assert [bus.id for bus in buses_de(sim)] == list(range(b + f))


@pytest.mark.parametrize("escenario", ["manana", "tarde"])
def test_ningun_bus_arranca_en_un_anden_de_llegada_ni_en_el_retorno(escenario):
    sim = sim_escenario(escenario)
    for bus in buses_de(sim):
        assert bus.parada_actual.id not in (12, 25)


@pytest.mark.parametrize("escenario", ["manana", "tarde"])
def test_los_buses_quedan_espaciados_en_el_tiempo(escenario):
    sim = sim_escenario(escenario)
    for servicio, inicio in (("B28", 0), ("F28", 13)):
        grupo = [bus for bus in buses_de(sim) if bus.servicio() == servicio]
        recorrido = sum(sim.tramos.posicion(j) for j in range(inicio, inicio + 12))
        desfases = [desfase_de(sim, bus) for bus in grupo]
        n = len(grupo)
        assert desfases == [(k * recorrido) // n for k in range(n)]
        assert desfases[0] == 0 and grupo[0].parada_actual.id == inicio and grupo[0].en_estacion()


def test_algunos_buses_arrancan_en_transito():
    sim = sim_escenario()
    en_transito = [bus for bus in buses_de(sim) if not bus.en_estacion()]
    assert len(en_transito) > 20
    for bus in en_transito:
        assert 1 <= bus.ticks_restantes < bus.duracion_tramo == sim.tramos.posicion(bus.parada_actual.id)


@pytest.mark.parametrize("numero, b, f", [(10, 7, 3), (1, 1, 0), (2, 1, 1), (46, 34, 12)])
def test_otra_cantidad_de_buses_conserva_la_proporcion(numero, b, f):
    servicios = [bus.servicio() for bus in buses_de(sim_escenario(numero_buses=numero))]
    assert (servicios.count("B28"), servicios.count("F28")) == (b, f)


def test_la_flota_base_no_supera_el_tope():
    for escenario in ("manana", "tarde"):
        sim = sim_escenario(escenario)
        assert sim.buses.tamano() < sim.tope_flota


def test_sin_escenario_la_flota_sigue_repartida_por_posicion():
    sim = sim_ruta(numero_buses=13)
    assert [bus.parada_actual.id for bus in buses_de(sim)] == list(range(0, 26, 2))
    assert all(bus.en_estacion() for bus in buses_de(sim))


def test_el_intervalo_entre_buses_b_en_la_manana_es_de_unos_2_minutos():
    sim = sim_escenario()
    grupo = [bus for bus in buses_de(sim) if bus.servicio() == "B28"]
    recorrido = sum(sim.tramos.posicion(j) for j in range(12))
    intervalo_minutos = recorrido / len(grupo) * 10 / 60
    assert 2 <= intervalo_minutos <= 2.5          # F7: en el pico pasan 25-26 B28 por hora


# ---------------------------- estado() y reporte() del motor por ticks (pieza C5) ----------------------------
def test_estado_trae_hora_y_escenario():
    sim = sim_escenario()
    for _ in range(6):
        sim.avanzar_tick()
    e = sim.estado()
    assert (e["hora"], e["escenario"], e["minuto"]) == ("05:31:00", "manana", 6)
    assert (crear().estado()["hora"], crear().estado()["escenario"]) == (None, None)


def test_estado_de_cada_bus_coincide_con_el_bus():
    sim = sim_escenario()
    for _ in range(40):
        sim.avanzar_tick()
        for b in sim.estado()["buses"]:
            bus = sim.buses.posicion(b["id"])
            assert b["en_transito"] == (not bus.en_estacion())
            assert (b["ticks_restantes"], b["duracion_tramo"]) == (bus.ticks_restantes, bus.duracion_tramo)
            assert b["siguiente_parada"] == (b["parada"] + 1) % 26
            assert isinstance(b["siguiente_parada"], int)
            if b["en_transito"]:
                assert 0 <= 1 - b["ticks_restantes"] / b["duracion_tramo"] < 1
            else:
                assert b["ticks_restantes"] == b["duracion_tramo"] == 0


def test_hay_buses_en_transito_y_en_estacion_en_el_estado():
    buses = sim_escenario().estado()["buses"]
    assert any(b["en_transito"] for b in buses) and not all(b["en_transito"] for b in buses)


def test_dos_simulaciones_iguales_dan_el_mismo_estado():
    a, b = sim_escenario("tarde"), sim_escenario("tarde")
    for _ in range(30):
        a.avanzar_tick()
        b.avanzar_tick()
    assert a.estado() == b.estado()


def test_estado_con_escenario_es_serializable_a_json():
    import json
    sim = sim_escenario()
    sim.avanzar_tick()
    json.dumps(sim.estado())


def test_espera_promedio_del_reporte_esta_en_minutos():
    sim = sim_escenario()
    for _ in range(300):
        sim.avanzar_tick()
    r = sim.reporte()
    suma_ticks = sum(sim.paradas.posicion(i).suma_espera for i in range(26))
    assert r["espera_promedio"] == pytest.approx(suma_ticks * 10 / 60 / r["pasajeros_abordados"])
    assert r["espera_promedio"] == pytest.approx(
        sum(p.tiempo_espera() for _, p in sim.esperas.en_orden().mostrar()) / 6 / sim.esperas.tamano())


def test_espera_promedio_en_el_modo_generico_no_cambia():
    sim = crear()
    for _ in range(30):
        sim.avanzar_tick()
    suma = sum(sim.paradas.posicion(i).suma_espera for i in range(sim.paradas.tamano()))
    assert sim.reporte()["espera_promedio"] == suma / sim.reporte()["pasajeros_abordados"]


# ---------------------------- datos de la cola de alertas (bloque D, pieza D1) ----------------------------
from simulador.simulador import CAMBIO_MINIMO, UMBRAL_SATURACION


def test_constantes_de_alertas():
    assert UMBRAL_SATURACION == 1.0 and UMBRAL_SATURACION > 0      # S5 (a)
    assert CAMBIO_MINIMO == 0.20


@pytest.mark.parametrize("fabrica", [lambda: crear(), lambda: sim_ruta(), lambda: sim_escenario()])
def test_la_cola_de_alertas_arranca_vacia_y_es_de_maximos(fabrica):
    sim = fabrica()
    assert sim.alertas.esta_vacio() and sim.alertas.es_de_maximos() and sim._secuencia == 0


def test_cada_anden_tiene_su_ficha_inicial():
    sim = sim_escenario()
    for arreglo, inicial in ((sim._version_alerta, 0), (sim._ultima_publicada, None), (sim._tick_deteccion, None)):
        assert arreglo.tamano() == 26
        assert all(arreglo.posicion(i) == inicial for i in range(26))


def test_severidad_es_esperando_sobre_capacidad():
    sim = sim_escenario()
    banderas = sim.paradas.posicion(2)
    assert sim._severidad(banderas) == 0
    for k in range(500):
        banderas.recibir(Pasajero(10_000 + k, 2, 5, PRIORIDAD_NORMAL, 0))
    assert sim._severidad(banderas) == 500 / 250 == 2.0


def test_banderas_se_satura_en_la_manana():
    sim = Simulador.desde_ruta(RUTA, "manana", semilla=42)
    maximo = 0
    for _ in range(600):
        sim.avanzar_tick()
        maximo = max(maximo, sim._severidad(sim.paradas.posicion(2)))
    assert maximo >= UMBRAL_SATURACION


def test_sin_despachos_ningun_anden_tiene_bus_en_camino():
    sim = sim_escenario()
    en_camino = sim._andenes_con_bus_en_camino()
    assert en_camino.tamano() == 26 and not any(en_camino.mostrar())


def test_bus_en_camino_se_deduce_del_anden_destino():
    sim = sim_escenario()
    sim.buses.posicion(0).anden_destino = 2
    sim.buses.posicion(5).anden_destino = 20
    sim.buses.posicion(9).anden_destino = 2          # dos buses al mismo andén
    en_camino = sim._andenes_con_bus_en_camino().mostrar()
    assert [i for i in range(26) if en_camino[i]] == [2, 20]


@pytest.mark.parametrize("destino", [26, -1, 100])
def test_anden_destino_invalido_no_se_ignora(destino):
    sim = sim_escenario()
    sim.buses.posicion(0).anden_destino = destino
    with pytest.raises(IndexError):
        sim._andenes_con_bus_en_camino()


# ---------------------------- evaluación y publicación de alertas (pieza D2) ----------------------------
def sim_alertas():
    """Escenario sin llegadas al azar (tasa 0): la severidad la controla la prueba."""
    return Simulador.desde_ruta(RUTA, "manana", semilla=1, tasa_llegada=0.0)


_ids_prueba = iter(range(10**6, 10**7))


def fijar_esperando(sim, anden, cantidad):
    """Deja exactamente `cantidad` personas esperando en el andén (severidad = cantidad / 250)."""
    parada = sim.paradas.posicion(anden)
    while parada.esperando() > cantidad:
        parada.fila.desencolar()
    while parada.esperando() < cantidad:
        parada.recibir(Pasajero(next(_ids_prueba), anden, anden + 1, PRIORIDAD_NORMAL, 0))


def evaluar(sim, tick=None):
    if tick is not None:
        sim.minuto = tick
    sim._evaluar_alertas()


def test_sin_saturacion_no_se_publica_nada():
    sim = sim_alertas()
    fijar_esperando(sim, 2, 249)                 # 0,996: justo debajo del umbral
    evaluar(sim, 10)
    assert sim.alertas.esta_vacio() and sim._tick_deteccion.posicion(2) is None


def test_al_cruzar_el_umbral_se_publica_la_primera_alerta():
    sim = sim_alertas()
    fijar_esperando(sim, 2, 250)                 # severidad 1,0 exacta
    evaluar(sim, 10)
    assert sim.alertas.tamano() == 1
    assert sim.alertas.ver_raiz() == (1.0, -10, -1, (2, 1))
    ficha = (sim._version_alerta.posicion(2), sim._ultima_publicada.posicion(2), sim._tick_deteccion.posicion(2))
    assert ficha == (1, 1.0, 10)


def test_cambios_menores_al_20_por_ciento_no_republican():
    sim = sim_alertas()
    fijar_esperando(sim, 2, 250)
    evaluar(sim, 10)
    for cantidad in (260, 280, 295, 250):        # hasta 1,18: menos de 20 %
        fijar_esperando(sim, 2, cantidad)
        evaluar(sim)
    assert sim.alertas.tamano() == 1 and sim._version_alerta.posicion(2) == 1


def test_subir_20_por_ciento_o_mas_republica():
    sim = sim_alertas()
    fijar_esperando(sim, 2, 250)
    evaluar(sim, 10)
    fijar_esperando(sim, 2, 310)                 # 1,24: +24 %
    evaluar(sim, 20)
    assert sim.alertas.tamano() == 2 and sim._version_alerta.posicion(2) == 2
    assert sim.alertas.ver_raiz() == (1.24, -10, -2, (2, 2))  # conserva el tick de detección
    assert sim._ultima_publicada.posicion(2) == 1.24


def test_bajar_20_por_ciento_o_mas_tambien_republica():
    sim = sim_alertas()
    fijar_esperando(sim, 2, 500)                 # 2,0
    evaluar(sim, 10)
    fijar_esperando(sim, 2, 425)                 # 1,7: -15 %, no
    evaluar(sim)
    assert sim._version_alerta.posicion(2) == 1
    fijar_esperando(sim, 2, 375)                 # 1,5: -25 %, sí
    evaluar(sim)
    assert sim._version_alerta.posicion(2) == 2 and sim._ultima_publicada.posicion(2) == 1.5
    # la alerta vieja (2,0) queda en la raíz: la invalidación es perezosa
    assert sim.alertas.ver_raiz()[3] == (2, 1) and sim.alertas.tamano() == 2


def test_la_referencia_es_la_ultima_publicada_no_el_tick_anterior():
    sim = sim_alertas()
    fijar_esperando(sim, 2, 250)                 # publica 1,0
    evaluar(sim, 1)
    for cantidad in (270, 290, 300):             # pasos chicos (+8 %, +7 %, +3 %) que suman +20 %
        fijar_esperando(sim, 2, cantidad)
        evaluar(sim)
    assert sim._version_alerta.posicion(2) == 2


def test_al_salir_de_saturacion_se_restablece_la_referencia():
    sim = sim_alertas()
    fijar_esperando(sim, 2, 300)
    evaluar(sim, 10)
    fijar_esperando(sim, 2, 100)
    evaluar(sim, 20)
    assert sim._ultima_publicada.posicion(2) is None and sim._tick_deteccion.posicion(2) is None
    assert sim.alertas.tamano() == 1                          # la alerta vieja sigue ahí


def test_al_volver_a_saturarse_empieza_una_saturacion_nueva():
    sim = sim_alertas()
    fijar_esperando(sim, 2, 300)
    evaluar(sim, 10)
    fijar_esperando(sim, 2, 100)
    evaluar(sim, 20)
    fijar_esperando(sim, 2, 260)                 # 1,04: menos que 1,2, pero es la primera de esta saturación
    evaluar(sim, 30)
    assert sim._tick_deteccion.posicion(2) == 30 and sim._version_alerta.posicion(2) == 2
    assert sim.alertas.ver_raiz() == (1.2, -10, -1, (2, 1))   # la vieja (1,2) aún es la más severa


def test_con_bus_en_camino_no_se_evalua_el_anden():
    sim = sim_alertas()
    sim.buses.posicion(0).anden_destino = 2
    fijar_esperando(sim, 2, 600)
    evaluar(sim, 10)
    assert sim.alertas.esta_vacio() and sim._tick_deteccion.posicion(2) is None
    sim.buses.posicion(0).anden_destino = None
    evaluar(sim, 11)
    assert sim.alertas.tamano() == 1


def test_la_raiz_es_el_anden_mas_saturado():
    sim = sim_alertas()
    for anden, cantidad in ((1, 300), (2, 520), (15, 400), (20, 260)):
        fijar_esperando(sim, anden, cantidad)
    evaluar(sim, 5)
    assert sim.alertas.tamano() == 4 and sim.alertas.ver_raiz()[3] == (2, 1)
    orden = []
    while not sim.alertas.esta_vacio():
        orden.append(sim.alertas.extraer_raiz()[3][0])
    assert orden == [2, 15, 1, 20]


def test_a_igual_severidad_sale_primero_la_saturacion_mas_antigua():
    sim = sim_alertas()
    fijar_esperando(sim, 20, 300)                # se satura en el tick 50
    evaluar(sim, 50)
    fijar_esperando(sim, 3, 300)                 # se satura en el tick 60
    evaluar(sim, 60)
    assert sim.alertas.extraer_raiz()[3][0] == 20


def test_la_secuencia_es_unica_y_crece():
    sim = sim_alertas()
    for anden in (1, 2, 3):
        fijar_esperando(sim, anden, 300)
    evaluar(sim, 5)
    secuencias = sorted(-a[2] for a in sim.alertas.mostrar())
    assert secuencias == [1, 2, 3] and sim._secuencia == 3


def test_en_pausa_no_se_evaluan_alertas():
    sim = sim_alertas()
    fijar_esperando(sim, 2, 400)
    sim.pausar()
    sim.avanzar_tick()
    assert sim.alertas.esta_vacio()


def test_avanzar_tick_evalua_despues_de_abordar():
    sim = sim_alertas()
    fijar_esperando(sim, 0, 300)                 # Portal Américas B, con un bus ahí: 1,2
    assert sim.buses.posicion(0).parada_actual.id == 0 and sim.buses.posicion(0).en_estacion()
    sim.avanzar_tick()                           # el bus sube 250 y quedan 50: no alerta
    assert sim.alertas.esta_vacio()


def test_la_manana_alerta_y_la_tarde_no():
    manana = Simulador.desde_ruta(RUTA, "manana", semilla=42)
    tarde = Simulador.desde_ruta(RUTA, "tarde", semilla=42)
    for _ in range(1080):
        manana.avanzar_tick()
        tarde.avanzar_tick()
    assert not manana.alertas.esta_vacio() and tarde.alertas.esta_vacio()


@pytest.mark.parametrize("semilla", [1, 7, 42])
def test_alertas_coherentes_en_la_manana_completa(semilla):
    sim = Simulador.desde_ruta(RUTA, "manana", semilla=semilla)
    for _ in range(1080):
        sim.avanzar_tick()
        for i in (12, 25):                                   # S12: los andenes de llegada nunca alertan
            assert sim._version_alerta.posicion(i) == 0
    alertas = sim.alertas.mostrar()
    assert len(alertas) == sum(sim._version_alerta.posicion(i) for i in range(26)) == sim._secuencia
    assert all(a[0] >= UMBRAL_SATURACION for a in alertas)    # S5 (b): nada por debajo del umbral
    for severidad, menos_tick, menos_sec, (anden, version) in alertas:
        assert 1 <= version <= sim._version_alerta.posicion(anden)
        assert -menos_tick <= sim.minuto


def test_alertas_reproducibles_con_la_misma_semilla():
    a = Simulador.desde_ruta(RUTA, "manana", semilla=3)
    b = Simulador.desde_ruta(RUTA, "manana", semilla=3)
    for _ in range(700):
        a.avanzar_tick()
        b.avanzar_tick()
    assert sorted(a.alertas.mostrar()) == sorted(b.alertas.mostrar())


@pytest.mark.parametrize("antes, despues, publica", [
    (250, 300, True),      # 1,0 -> 1,2: +20 % justo (0.19999999999999996 sin tolerancia)
    (500, 400, True),      # 2,0 -> 1,6: -20 % justo
    (250, 299, False),     # +19,6 %
    (500, 401, False),     # -19,8 %
])
def test_un_cambio_de_justo_20_por_ciento_si_republica(antes, despues, publica):
    sim = sim_alertas()
    fijar_esperando(sim, 2, antes)
    evaluar(sim, 1)
    fijar_esperando(sim, 2, despues)
    evaluar(sim, 2)
    assert (sim._version_alerta.posicion(2) == 2) == publica


# ---------------------------- atender() y despachar_bus() (pieza D4) ----------------------------
from simulador.simulador import ACCION_DESPACHAR_BUS


def tiempo_desde(sim, salida, destino):
    """Ticks recorriendo el anillo desde `salida` hasta `destino` (referencia para las pruebas)."""
    t, j = 0, salida
    while j != destino:
        t += sim.tramos.posicion(j)
        j = (j + 1) % 26
    return t


@pytest.mark.parametrize("destino", range(26))
def test_el_portal_elegido_es_el_de_menor_tiempo(destino):
    sim = sim_alertas()
    elegido = sim._portal_mas_cercano(destino)
    assert elegido in (0, 13)
    otro = 13 if elegido == 0 else 0
    assert tiempo_desde(sim, elegido, destino) <= tiempo_desde(sim, otro, destino)


def test_a_cada_sentido_se_llega_desde_su_portal_de_salida():
    sim = sim_alertas()
    assert all(sim._portal_mas_cercano(i) == 0 for i in range(1, 13))
    assert all(sim._portal_mas_cercano(i) == 13 for i in range(14, 26))
    assert sim._portal_mas_cercano(0) == 0 and sim._portal_mas_cercano(13) == 13


def test_despachar_crea_un_bus_expreso_en_transito_desde_el_portal():
    sim = sim_alertas()
    flota = sim.buses.tamano()
    bus = sim.despachar_bus(2)
    assert sim.buses.tamano() == flota + 1 and bus is sim.buses.posicion(flota) and bus.id == flota
    assert bus.anden_destino == 2 and bus.cantidad_pasajeros() == 0
    assert bus.parada_actual.id == 0 and not bus.en_estacion()
    assert bus.ticks_restantes == bus.duracion_tramo == sim.tramos.posicion(0)
    assert bus.servicio() == "B28" and bus.capacidad_maxima == 250
    assert sim.historial.ver_tope() == ACCION_DESPACHAR_BUS
    assert sim._andenes_con_bus_en_camino().posicion(2) is True


def test_despachar_al_mismo_portal_de_salida_queda_en_estacion():
    sim = sim_alertas()
    bus = sim.despachar_bus(13)
    assert bus.parada_actual.id == 13 and bus.en_estacion() and bus.anden_destino == 13


def test_despachar_respeta_el_tope_de_flota():
    sim = sim_alertas()
    for _ in range(sim.tope_flota - sim.buses.tamano()):
        sim.despachar_bus(2)
    assert sim.buses.tamano() == sim.tope_flota == 52
    with pytest.raises(ValueError):
        sim.despachar_bus(2)


@pytest.mark.parametrize("anden", [-1, 26, 2.0, "2", None, True])
def test_despachar_a_un_anden_invalido_lanza_error(anden):
    with pytest.raises(ValueError):
        sim_alertas().despachar_bus(anden)


def test_sin_ruta_real_no_se_despacha():
    with pytest.raises(ValueError):
        crear().despachar_bus(1)


def test_atender_despacha_hacia_la_alerta_mas_urgente():
    sim = sim_alertas()
    fijar_esperando(sim, 2, 400)
    fijar_esperando(sim, 16, 520)                 # la más severa (2,08)
    evaluar(sim, 5)
    bus = sim.atender()
    assert bus.anden_destino == 16 and bus.parada_actual.id == 13
    bus2 = sim.atender()
    assert bus2.anden_destino == 2 and bus2.parada_actual.id == 0


def test_atender_sin_alertas_lanza_error_y_no_despacha():
    sim = sim_alertas()
    flota = sim.buses.tamano()
    with pytest.raises(ValueError):
        sim.atender()
    assert sim.buses.tamano() == flota and sim.historial.esta_vacio()


def test_atender_descarta_alertas_de_version_vieja():
    sim = sim_alertas()
    fijar_esperando(sim, 2, 500)
    evaluar(sim, 1)                               # versión 1 (2,0)
    fijar_esperando(sim, 2, 375)
    evaluar(sim, 2)                               # versión 2 (1,5); la 1 queda en la raíz
    assert sim.alertas.tamano() == 2
    bus = sim.atender()
    assert bus.anden_destino == 2 and sim.alertas.esta_vacio()   # sacó la vieja y la vigente


def test_atender_descarta_alertas_de_andenes_que_ya_no_estan_saturados():
    sim = sim_alertas()
    fijar_esperando(sim, 2, 500)
    fijar_esperando(sim, 5, 300)
    evaluar(sim, 1)
    fijar_esperando(sim, 2, 100)                  # Banderas bajó, pero su alerta sigue en el montículo
    bus = sim.atender()
    assert bus.anden_destino == 5 and sim.alertas.esta_vacio()


def test_atender_descarta_alertas_de_andenes_con_bus_en_camino():
    sim = sim_alertas()
    fijar_esperando(sim, 2, 500)
    fijar_esperando(sim, 5, 300)
    evaluar(sim, 1)
    sim.despachar_bus(2)                          # alguien ya despachó hacia Banderas
    bus = sim.atender()
    assert bus.anden_destino == 5


def test_no_se_despachan_dos_buses_para_el_mismo_anden():
    sim = sim_alertas()
    fijar_esperando(sim, 2, 500)
    evaluar(sim, 1)
    sim.atender()
    fijar_esperando(sim, 2, 700)                  # sigue empeorando
    evaluar(sim, 2)                               # con bus en camino no se publica
    with pytest.raises(ValueError):
        sim.atender()
    assert sum(1 for i in range(sim.buses.tamano()) if sim.buses.posicion(i).anden_destino == 2) == 1


def test_atender_con_la_flota_en_el_tope_no_pierde_la_alerta():
    sim = sim_alertas()
    while sim.buses.tamano() < sim.tope_flota:
        sim.despachar_bus(20)
    fijar_esperando(sim, 2, 500)
    evaluar(sim, 1)
    with pytest.raises(ValueError):
        sim.atender()
    assert sim.alertas.tamano() == 1              # la alerta sigue ahí


def test_atender_vacia_alertas_viejas_una_sola_vez():
    sim = Simulador.desde_ruta(RUTA, "manana", semilla=42)
    for _ in range(528):                          # pico de Banderas (06:58)
        sim.avanzar_tick()
    publicadas = sim._secuencia
    bus = sim.atender()
    assert bus.anden_destino == 2 and bus.parada_actual.nombre == "Portal Américas"
    assert sim.alertas.tamano() < publicadas


def test_deshacer_con_una_accion_desconocida_lanza_error():
    sim = crear()
    sim.historial.apilar("accion_rara")
    with pytest.raises(ValueError):
        sim.deshacer()


# ---------------------------- el expreso en el motor (pieza D5) ----------------------------
def sim_aislado():
    """Sin llegadas y con UN solo bus normal, en el sentido F (tarde: 0 B + 1 F): nadie más
    pasa por los andenes del sentido B mientras viaja el expreso."""
    sim = Simulador.desde_ruta(RUTA, "tarde", semilla=1, tasa_llegada=0.0, numero_buses=1)
    assert sim.buses.posicion(0).servicio() == "F28"
    return sim


def avanzar_hasta_que_llegue(sim, bus, limite=2000):
    """Avanza ticks hasta que el despachado llegue a su destino; devuelve los ticks usados."""
    for t in range(1, limite + 1):
        sim.avanzar_tick()
        if bus.anden_destino is None:
            return t
    raise AssertionError("el despachado nunca llegó")


def test_el_expreso_no_sube_ni_baja_a_nadie_en_el_camino():
    sim = sim_alertas()
    for anden in range(1, 12):
        fijar_esperando(sim, anden, 50)           # gente esperando en todo el sentido B
    bus = sim.despachar_bus(8)                    # Calle 106, desde Portal Américas
    vistos = set()
    while bus.anden_destino is not None:
        sim.avanzar_tick()
        if bus.anden_destino is not None:
            assert bus.cantidad_pasajeros() == 0
            assert all(e["bus"] != bus.id for e in sim.eventos.mostrar())
        vistos.add(bus.parada_actual.id)
    assert vistos >= set(range(1, 9))             # pasó por todos los andenes intermedios


def test_el_expreso_tarda_la_suma_de_sus_tramos():
    sim = sim_alertas()
    bus = sim.despachar_bus(8)
    esperado = sum(sim.tramos.posicion(j) for j in range(0, 8))
    assert avanzar_hasta_que_llegue(sim, bus) == esperado + 1   # +1: el tick en que lo atiende


def test_al_llegar_atiende_su_destino_como_un_bus_normal():
    sim = sim_aislado()
    fijar_esperando(sim, 2, 400)
    evaluar(sim, 1)
    bus = sim.atender()
    avanzar_hasta_que_llegue(sim, bus)
    evento = [e for e in sim.eventos.mostrar() if e["bus"] == bus.id]
    assert len(evento) == 1 and evento[0]["parada"] == 2
    assert evento[0]["subieron"] == 250 and bus.cantidad_pasajeros() == 250
    assert sim.paradas.posicion(2).esperando() == 150
    assert not bus.en_estacion() and bus.parada_actual.id == 2    # ya salió hacia el andén 3


def test_despues_de_llegar_sigue_circulando_como_bus_normal():
    sim = sim_alertas()
    bus = sim.despachar_bus(2)
    avanzar_hasta_que_llegue(sim, bus)
    for _ in range(sum(sim.tramos.posicion(j) for j in range(2, 6)) + 2):
        sim.avanzar_tick()
    assert bus.anden_destino is None and bus.parada_actual.id >= 5
    assert any(e["bus"] == bus.id for e in sim.eventos.mostrar()) or not bus.en_estacion()


def test_mientras_viaja_el_anden_no_alerta_y_al_llegar_vuelve_a_poder():
    sim = sim_aislado()
    fijar_esperando(sim, 2, 600)                  # 2,4: el bus se lleva 250 y quedan 350 (1,4)
    evaluar(sim, 1)
    bus = sim.atender()
    sim.alertas = type(sim.alertas)("maximos")    # vaciar para ver solo lo que pase después
    while bus.anden_destino is not None:
        sim.avanzar_tick()
        if bus.anden_destino is not None:
            assert sim.alertas.esta_vacio()       # con bus en camino no se publica
    # en el tick de llegada se restableció la referencia y, como sigue saturado, alerta de nuevo
    assert sim.alertas.tamano() == 1
    severidad, menos_tick, _, (anden, version) = sim.alertas.ver_raiz()
    assert anden == 2 and severidad == 350 / 250
    assert -menos_tick == sim.minuto - 1          # saturación nueva, con su propio tick


def test_al_llegar_se_restablece_la_referencia_del_anden():
    sim = sim_alertas()
    fijar_esperando(sim, 2, 300)
    evaluar(sim, 1)
    bus = sim.atender()
    avanzar_hasta_que_llegue(sim, bus)            # se lleva 250: quedan 50, no saturado
    assert sim._ultima_publicada.posicion(2) is None and sim._tick_deteccion.posicion(2) is None
    assert not sim._andenes_con_bus_en_camino().posicion(2)


def test_el_expreso_nunca_cambia_de_servicio_en_el_camino():
    for destino in (5, 11, 18, 24):
        sim = sim_alertas()
        bus = sim.despachar_bus(destino)
        servicio = bus.servicio()
        while bus.anden_destino is not None:
            sim.avanzar_tick()
            if bus.anden_destino is not None:
                assert bus.servicio() == servicio


def test_estado_marca_el_expreso_y_su_destino():
    sim = sim_alertas()
    bus = sim.despachar_bus(8)
    e = sim.estado()["buses"]
    assert (e[bus.id]["expreso"], e[bus.id]["anden_destino"]) == (True, 8)
    assert all(not b["expreso"] and b["anden_destino"] is None for b in e[:bus.id])
    avanzar_hasta_que_llegue(sim, bus)
    b = sim.estado()["buses"][bus.id]
    assert (b["expreso"], b["anden_destino"]) == (False, None)


def test_atender_en_la_manana_real_alivia_banderas():
    sim = Simulador.desde_ruta(RUTA, "manana", semilla=42)
    for _ in range(528):
        sim.avanzar_tick()
    antes = sim.paradas.posicion(2).esperando()
    bus = sim.atender()
    avanzar_hasta_que_llegue(sim, bus)
    assert bus.cantidad_pasajeros() > 0
    assert total_en_sistema(sim) == sim._proximo_id
    assert sim.esperas.tamano() == sim.reporte()["pasajeros_abordados"]
    assert antes > 250


def test_con_despachos_se_conservan_pasajeros_y_capacidad():
    sim = Simulador.desde_ruta(RUTA, "manana", semilla=42)
    for t in range(1080):
        sim.avanzar_tick()
        if t % 60 == 0:
            try:
                sim.atender()
            except ValueError:
                pass
        for i in range(sim.buses.tamano()):
            assert sim.buses.posicion(i).cantidad_pasajeros() <= 250
    assert total_en_sistema(sim) == sim._proximo_id
    assert sim.buses.tamano() <= sim.tope_flota


def test_al_llegar_alerta_de_nuevo_aunque_el_cambio_sea_menor_al_20_por_ciento():
    """1.500 esperando (6,0): el bus se lleva 250 y quedan 1.250 (5,0), un -17 %. Sin
    restablecer la referencia no se publicaría; con el restablecimiento es una saturación nueva."""
    sim = sim_aislado()
    fijar_esperando(sim, 2, 1500)
    evaluar(sim, 1)
    bus = sim.atender()
    sim.alertas = type(sim.alertas)("maximos")
    avanzar_hasta_que_llegue(sim, bus)
    assert sim.paradas.posicion(2).esperando() == 1250
    assert sim.alertas.tamano() == 1 and sim.alertas.ver_raiz()[0] == 5.0


# ---------------------------- deshacer un despacho (pieza D6) ----------------------------
def test_despacho_deshacer_y_el_anden_vuelve_a_alertar():
    """Prueba 1 de §3.5.5: despacho -> deshacer (va vacío) -> el andén vuelve a alertar."""
    sim = sim_aislado()
    fijar_esperando(sim, 2, 400)
    evaluar(sim, 1)
    flota = sim.buses.tamano()
    bus = sim.atender()
    assert sim.alertas.esta_vacio()                       # la alerta salió al atender
    sim.avanzar_tick()                                    # el expreso va en camino
    mensaje = sim.deshacer()
    assert "deshizo" in mensaje and sim.buses.tamano() == flota
    assert all(sim.buses.posicion(i) is not bus for i in range(sim.buses.tamano()))
    assert sim.historial.esta_vacio()
    assert not sim._andenes_con_bus_en_camino().posicion(2)
    assert sim._ultima_publicada.posicion(2) is None and sim._tick_deteccion.posicion(2) is None
    sim.avanzar_tick()                                    # al final del siguiente tick, alerta de nuevo
    assert sim.alertas.tamano() == 1 and sim.alertas.ver_raiz()[3] == (2, 2)


def test_despacho_llega_y_sube_gente_entonces_deshacer_se_rechaza():
    """Prueba 2 de §3.5.5: despacho -> el bus llega y sube gente -> deshacer rechazado."""
    sim = sim_aislado()
    fijar_esperando(sim, 2, 400)
    evaluar(sim, 1)
    bus = sim.atender()
    avanzar_hasta_que_llegue(sim, bus)
    flota = sim.buses.tamano()
    mensaje = sim.deshacer()
    assert "No se puede deshacer" in mensaje
    assert sim.buses.tamano() == flota and sim.buses.posicion(flota - 1) is bus
    assert sim.historial.ver_tope() == ACCION_DESPACHAR_BUS and bus.cantidad_pasajeros() == 250


def test_deshacer_no_devuelve_la_alerta_al_monticulo():
    sim = sim_aislado()
    fijar_esperando(sim, 2, 400)
    evaluar(sim, 1)
    sim.atender()
    sim.deshacer()
    assert sim.alertas.esta_vacio()                       # se vuelve a publicar, no se reinserta


def test_deshacer_un_despacho_que_llego_sin_subir_a_nadie():
    sim = sim_aislado()
    bus = sim.despachar_bus(2)                            # Banderas está vacía
    avanzar_hasta_que_llegue(sim, bus)
    assert bus.anden_destino is None and bus.cantidad_pasajeros() == 0
    flota = sim.buses.tamano()
    assert "deshizo" in sim.deshacer()
    assert sim.buses.tamano() == flota - 1 and sim.historial.esta_vacio()


def test_deshacer_un_despacho_no_toca_la_pausa():
    sim = sim_aislado()
    sim.despachar_bus(5)
    sim.deshacer()
    assert not sim.en_pausa


def test_deshacer_en_orden_inverso_pausa_y_despacho():
    sim = sim_aislado()
    flota = sim.buses.tamano()
    sim.despachar_bus(5)
    sim.pausar()
    assert sim.deshacer() == "Se reanudó la simulación" and sim.buses.tamano() == flota + 1
    assert "deshizo" in sim.deshacer() and sim.buses.tamano() == flota
    assert sim.deshacer() is None


def test_deshacer_dos_despachos_seguidos_quita_cada_uno_su_bus():
    sim = sim_aislado()
    a = sim.despachar_bus(5)
    b = sim.despachar_bus(20)
    sim.deshacer()
    assert sim.buses.posicion(sim.buses.tamano() - 1) is a
    assert sim._andenes_con_bus_en_camino().mostrar().count(True) == 1
    sim.deshacer()
    assert sim.buses.tamano() == 1 and not any(sim._andenes_con_bus_en_camino().mostrar())
    assert b.anden_destino == 20                          # el objeto quitado no se modifica


def test_despues_de_deshacer_se_puede_volver_a_atender():
    sim = sim_aislado()
    fijar_esperando(sim, 2, 400)
    evaluar(sim, 1)
    sim.atender()
    sim.deshacer()
    sim.avanzar_tick()
    bus = sim.atender()
    assert bus.anden_destino == 2


def test_restablecer_referencia_se_usa_en_los_tres_lugares():
    """Al salir de saturación, al llegar el despachado y al deshacer (punto único para el bloque E)."""
    import inspect
    fuente = inspect.getsource(Simulador)
    assert fuente.count("self._restablecer_referencia(") == 3
    assert fuente.count("self._ultima_publicada.cambiarposicion(") == 2   # solo _restablecer y _publicar


# ---------------------------- ver las k alertas más urgentes (pieza D7) ----------------------------
def validas_ordenadas(sim):
    """Referencia: las alertas válidas del montículo, de la más a la menos urgente."""
    en_camino = sim._andenes_con_bus_en_camino()
    return sorted((a for a in sim.alertas.mostrar() if sim._alerta_valida(a, en_camino)), reverse=True)


def test_alertas_urgentes_en_orden_y_con_sus_datos():
    sim = sim_aislado()
    for anden, cantidad in ((1, 300), (2, 520), (15, 400), (20, 260)):
        fijar_esperando(sim, anden, cantidad)
    evaluar(sim, 6)
    sim.minuto = 18                                        # 12 ticks después = 2 minutos
    r = sim.alertas_urgentes(3)
    assert [x["anden"] for x in r] == [2, 15, 1]
    assert r[0] == {"anden": 2, "nombre": "Banderas", "sentido": "B", "severidad": 2.08,
                    "esperando": 520, "minutos_saturado": 2.0}


def test_leer_no_cambia_las_alertas_validas():
    sim = sim_aislado()
    for anden, cantidad in ((1, 300), (2, 520), (15, 400)):
        fijar_esperando(sim, anden, cantidad)
    evaluar(sim, 1)
    antes = validas_ordenadas(sim)
    assert sim.alertas_urgentes(2) == sim.alertas_urgentes(2)
    assert validas_ordenadas(sim) == antes                 # mismas tuplas: versión y secuencia intactas
    assert sim.atender().anden_destino == 2                # atender sigue sacando la primera


def test_la_lectura_descarta_las_viejas_que_salen_en_el_camino():
    sim = sim_aislado()
    fijar_esperando(sim, 2, 500)
    evaluar(sim, 1)                                        # versión 1
    fijar_esperando(sim, 2, 375)
    evaluar(sim, 2)                                        # versión 2; la 1 queda en la raíz
    r = sim.alertas_urgentes(5)
    assert [x["anden"] for x in r] == [2] and r[0]["severidad"] == 1.5
    assert sim.alertas.tamano() == 1                       # la vieja ya no está


def test_la_severidad_mostrada_es_la_publicada():
    sim = sim_aislado()
    fijar_esperando(sim, 2, 400)
    evaluar(sim, 1)
    fijar_esperando(sim, 2, 430)                           # +7,5 %: no republica
    x = sim.alertas_urgentes(1)[0]
    assert x["severidad"] == 1.6 and x["esperando"] == 430


def test_alertas_urgentes_con_limite_cero_o_sin_alertas():
    sim = sim_aislado()
    assert sim.alertas_urgentes(5) == []
    fijar_esperando(sim, 2, 400)
    evaluar(sim, 1)
    assert sim.alertas_urgentes(0) == [] and sim.alertas.tamano() == 1


def test_no_aparecen_andenes_con_bus_en_camino():
    sim = sim_aislado()
    fijar_esperando(sim, 2, 400)
    fijar_esperando(sim, 5, 300)
    evaluar(sim, 1)
    sim.despachar_bus(2)
    assert [x["anden"] for x in sim.alertas_urgentes(5)] == [5]


@pytest.mark.parametrize("limite", [-1, 2.5, "3", None, True])
def test_alertas_urgentes_con_limite_invalido_lanza_error(limite):
    with pytest.raises(ValueError):
        sim_aislado().alertas_urgentes(limite)


def test_alertas_urgentes_es_serializable_y_coincide_en_la_manana_real():
    import json
    sim = Simulador.desde_ruta(RUTA, "manana", semilla=42)
    for _ in range(528):
        sim.avanzar_tick()
    r = sim.alertas_urgentes(3)
    json.dumps(r)
    assert r and r[0]["anden"] == sim.atender().anden_destino


# ---------------------------- árbol de segmentos: panorama por sector (bloque E) ----------------------------
import random as _random
from simulador.simulador import NEUTRO_SECTOR, combinar_sector, hoja_sector


def test_hoja_sector():
    assert hoja_sector(4, None) == (0.0, 4, 0)
    assert hoja_sector(4, 1.6) == (1.6, 4, 1)


def test_combinar_gana_la_mayor_luego_el_indice_menor_y_suma_pendientes():
    assert combinar_sector((1.2, 3, 1), (2.0, 7, 1)) == (2.0, 7, 2)
    assert combinar_sector((2.0, 7, 1), (2.0, 3, 1)) == (2.0, 3, 2)
    assert combinar_sector((0.0, 1, 0), (0.0, 2, 0)) == (0.0, 1, 0)


def test_combinar_es_asociativa_y_el_neutro_no_altera():
    azar = _random.Random(5)
    def hoja():
        return azar.choice([(0.0, azar.randrange(26), 0), (round(azar.uniform(1, 3), 1), azar.randrange(26), 1)])
    for _ in range(2000):
        a, b, c = hoja(), hoja(), hoja()
        assert combinar_sector(combinar_sector(a, b), c) == combinar_sector(a, combinar_sector(b, c))
        assert combinar_sector(a, NEUTRO_SECTOR) == a == combinar_sector(NEUTRO_SECTOR, a)


def referencia_sector(sim, desde, hasta):
    """Recorrido lineal: (pendientes, (severidad, anden) del más crítico o None)."""
    en_camino = sim._andenes_con_bus_en_camino()
    pendientes = [(sim._ultima_publicada.posicion(i), -i) for i in range(desde, hasta + 1)
                  if sim._ultima_publicada.posicion(i) is not None and not en_camino.posicion(i)]
    if not pendientes:
        return 0, None
    sev, menos_i = max(pendientes)
    return len(pendientes), (sev, -menos_i)


def resumen(r):
    m = r["mas_critico"]
    return r["andenes_pendientes"], None if m is None else (m["severidad"], m["anden"])


def test_sector_sin_alertas():
    sim = sim_aislado()
    r = sim.consultar_sector(0, 12)
    assert r == {"desde": 0, "hasta": 12, "sentido": "B", "andenes_pendientes": 0, "mas_critico": None}
    assert sim.estado()["andenes_pendientes"] == 0


def test_sector_con_alertas_armadas_a_mano():
    sim = sim_aislado()
    for anden, cantidad in ((1, 300), (2, 520), (5, 520), (15, 400)):
        fijar_esperando(sim, anden, cantidad)
    evaluar(sim, 1)
    r = sim.consultar_sector(0, 12)
    assert r["andenes_pendientes"] == 3
    assert r["mas_critico"] == {"anden": 2, "nombre": "Banderas", "sentido": "B", "severidad": 2.08}  # empate: índice menor
    assert resumen(sim.consultar_sector(3, 12)) == (1, (2.08, 5))
    assert resumen(sim.consultar_sector(1, 1)) == (1, (1.2, 1))
    assert resumen(sim.consultar_sector(13, 25)) == (1, (1.6, 15))
    assert sim.estado()["andenes_pendientes"] == 4


@pytest.mark.parametrize("desde, hasta", [(0, 13), (12, 13), (20, 5), (-1, 3), (0, 26), (2.0, 5), ("1", 4), (True, 3)])
def test_sector_invalido_lanza_error(desde, hasta):
    with pytest.raises(ValueError):
        sim_aislado().consultar_sector(desde, hasta)


def test_sector_invertido_lanza_error():
    with pytest.raises(ValueError):
        sim_aislado().consultar_sector(8, 3)


def test_despachar_saca_al_anden_de_los_pendientes_y_deshacer_lo_devuelve():
    sim = sim_aislado()
    fijar_esperando(sim, 2, 400)
    evaluar(sim, 1)
    assert sim.estado()["andenes_pendientes"] == 1
    sim.atender()
    assert sim.estado()["andenes_pendientes"] == 0
    sim.deshacer()
    assert sim.estado()["andenes_pendientes"] == 0          # restablecido...
    sim.avanzar_tick()
    assert sim.estado()["andenes_pendientes"] == 1          # ...y vuelve a alertar en el tick siguiente


def test_salir_de_saturacion_saca_al_anden_de_los_pendientes():
    sim = sim_aislado()
    fijar_esperando(sim, 2, 400)
    evaluar(sim, 1)
    fijar_esperando(sim, 2, 10)
    evaluar(sim, 2)
    assert resumen(sim.consultar_sector(0, 12)) == (0, None)


def test_republicar_actualiza_la_severidad_del_sector():
    sim = sim_aislado()
    fijar_esperando(sim, 2, 500)
    evaluar(sim, 1)
    fijar_esperando(sim, 2, 375)
    evaluar(sim, 2)
    assert resumen(sim.consultar_sector(0, 12)) == (1, (1.5, 2))


def test_arbol_igual_a_un_recorrido_lineal_y_al_monticulo_en_la_manana():
    sim = Simulador.desde_ruta(RUTA, "manana", semilla=42)
    azar = _random.Random(1)
    for t in range(1080):
        sim.avanzar_tick()
        if t % 90 == 0:
            try:
                sim.atender()
            except ValueError:
                pass
        if t % 7 == 0:
            for _ in range(4):
                mitad = azar.choice([(0, 12), (13, 25)])
                a, b = sorted(azar.randint(*mitad) for _ in range(2))
                assert resumen(sim.consultar_sector(a, b)) == referencia_sector(sim, a, b)
            validas = validas_ordenadas(sim)
            total = sim.sector.consultar_todo()
            assert total[2] == len(validas) == sim.estado()["andenes_pendientes"]
            if validas:
                assert total[0] == validas[0][0]            # misma severidad máxima (el desempate difiere)
            assert all(sim.sector.consultar(i, i)[0] == 0.0 or sim.sector.consultar(i, i)[0] >= UMBRAL_SATURACION
                       for i in range(26))                   # S5 (b)


def test_los_andenes_de_llegada_nunca_estan_pendientes():
    sim = Simulador.desde_ruta(RUTA, "manana", semilla=7)
    for _ in range(1080):
        sim.avanzar_tick()
        assert sim.sector.consultar(12, 12)[2] == 0 and sim.sector.consultar(25, 25)[2] == 0


def test_cada_simulador_nuevo_tiene_su_propio_arbol():
    a, b = sim_aislado(), sim_aislado()
    fijar_esperando(a, 2, 400)
    evaluar(a, 1)
    assert a.estado()["andenes_pendientes"] == 1 and b.estado()["andenes_pendientes"] == 0
    assert a.sector is not b.sector


def test_despachar_bus_crea_un_solo_bus():
    sim = sim_aislado()
    flota = sim.buses.tamano()
    sim.despachar_bus(5)
    assert sim.buses.tamano() == flota + 1


# ---------------------------- ruta() para GET /api/ruta (etapa 4) ----------------------------
def test_ruta_real_trae_coordenadas_de_cada_anden():
    sim = sim_escenario()
    r = sim.ruta()
    for i in range(26):
        a, j = r["andenes"][i], RUTA["andenes"][i]
        assert (a["lat"], a["lon"], a["tipo"], a["nombre"]) == (j["lat"], j["lon"], j["tipo"], j["nombre"])
        assert a["es_portal"] == j["es_portal"]
        assert r["tramos"][i]["ticks"] == sim.tramos.posicion(i)
        assert r["tramos"][i]["segundos"] == sim.tramos.posicion(i) * 10


def test_ruta_en_el_modo_generico_no_tiene_coordenadas():
    r = crear().ruta()
    assert r["numero_ruta"] is None and r["escenario"] is None and r["segundos_por_tick"] == 60
    assert all(a["lat"] is None and a["tipo"] is None and a["es_portal"] is False for a in r["andenes"])


def test_estado_y_ruta_traen_lo_necesario_para_colorear_andenes():
    sim = sim_aislado()
    fijar_esperando(sim, 2, 375)
    assert sim.estado()["paradas"][2]["severidad"] == 1.5
    assert sim.ruta()["umbral_saturacion"] == UMBRAL_SATURACION


# ---------------------------- simulacro de colapso y saltos de tiempo (web) ----------------------------
@pytest.mark.parametrize("porcentaje, esperado", [(100, 46), (50, 23), (10, 5), (1, 1)])
def test_porcentaje_de_flota(porcentaje, esperado):
    sim = Simulador.desde_ruta(RUTA, "manana", semilla=1, porcentaje_flota=porcentaje)
    assert sim.buses.tamano() == esperado and sim.porcentaje_flota == porcentaje
    assert sim.ruta()["porcentaje_flota"] == porcentaje and sim.tope_flota == 52


@pytest.mark.parametrize("porcentaje", [0, 101, 50.0, "50", True])
def test_porcentaje_de_flota_invalido(porcentaje):
    with pytest.raises(ValueError):
        Simulador.desde_ruta(RUTA, "manana", porcentaje_flota=porcentaje)


def test_con_la_mitad_de_la_flota_la_manana_colapsa():
    sim = Simulador.desde_ruta(RUTA, "manana", semilla=42, porcentaje_flota=50)
    sim.avanzar_ticks(600)
    assert sim.reporte()["espera_promedio"] > 8 and sim._secuencia > 5


def test_avanzar_ticks_es_lo_mismo_que_avanzar_uno_por_uno():
    a, b = sim_escenario(), sim_escenario()
    a.avanzar_ticks(90)
    for _ in range(90):
        b.avanzar_tick()
    assert a.estado() == b.estado() and a.hora_simulada() == "05:45:00"


@pytest.mark.parametrize("cantidad", [0, -1, 1081, 2.5, "3", True])
def test_avanzar_ticks_invalido(cantidad):
    with pytest.raises(ValueError):
        sim_escenario().avanzar_ticks(cantidad)

