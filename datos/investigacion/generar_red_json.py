"""
Genera datos/red_troncal.json (Fase 3) a partir de los CSV de datos/investigacion/red/.

Uso (desde la raíz del repositorio):
    python datos/investigacion/generar_red_json.py
Para recalcular también los CSV desde los datos crudos:
    python datos/investigacion/scripts/regenerar_todo.py

Solo usa la biblioteca estándar de Python. Si cambia un CSV o una decisión de parametros.csv o de
red/parametros_red.csv, basta con volver a correrlo. Antes de escribir, verifica el resultado y lo
compara con datos/ruta_fb28.json: en los escenarios con la misma franja que la Fase 2 (la mañana), el
B28 y el F28 de la red deben dar exactamente lo mismo. Si algo no cuadra, se detiene y no escribe el
archivo.

Qué trae el JSON (detalle en datos/README.md):
    estaciones  -> los vértices del grafo físico (id = posición, 0 … E-1)
    servicios   -> el recorrido de cada servicio como lista de ids de estación (de ahí salen las
                   aristas: cada par de paradas seguidas es un tramo)
    escenarios  -> por escenario: qué servicios corren, cada cuánto, cuánto dura cada tramo, cuál es
                   su pareja de vuelta, la flota de cada ciclo y la demanda de cada estación
El JSON NO trae el grafo armado: construirlo con el TDA Grafo es trabajo del simulador (etapa 3).
"""

import csv
import json
import os
from datetime import date

AQUI = os.path.dirname(os.path.abspath(__file__))
RED = os.path.join(AQUI, "red")
SALIDA = os.path.join(os.path.dirname(AQUI), "red_troncal.json")
RUTA_FB28 = os.path.join(os.path.dirname(AQUI), "ruta_fb28.json")

ESCENARIOS = ("manana", "tarde")
OPUESTO = {"manana": "tarde", "tarde": "manana"}
SEGUNDOS_RETORNO_PORTAL = 60  # el mismo supuesto de la Fase 2 (generar_ruta_json.py)
ESCALA_DEMANDA = 1.0  # D3 (aprobada el 8-dic-2026): por defecto, el sistema real

LICENCIA = ("Deriva de F10 y F17 (validaciones de TransMilenio; CC BY-SA 4.0 y CC BY 4.0): este archivo se "
            "distribuye bajo CC BY-SA 4.0, citando a TRANSMILENIO S.A. como fuente. Ver datos/README.md")

# Las "R" son las decisiones del equipo del 8-dic-2026 (docs/plan_fase3.md, etapa 0, en el historial de Git: commit 2f3b53a)

SUPUESTOS = {
    "S16": "El recorrido de cada servicio es su patrón de paradas con más viajes en día hábil. Los viajes "
           "parciales del mismo registro cuentan en la frecuencia y en la flota.",
    "S17": "Intervalo medio entre buses = duración de la ventana / salidas del servicio en la ventana. "
           "La espera para abordar (peso de la arista 'abordar') la calcula el simulador como medio intervalo.",
    "S18": "Un bus alterna entre un servicio y su pareja (mismo número, recorrido inverso, activa en el "
           "mismo escenario). Solo entran los servicios con pareja (R4): en cada escenario, todo servicio "
           "activo tiene su pareja activa. Los que no tienen pareja en ningún escenario se quitan, y con ellos "
           "la zona Z (R5).",
    "S19": "Aprobado (R1): el peso de cada estación como destino en la mañana son sus entradas de la tarde, "
           "y viceversa (quien entra a una estación en la tarde vuelve de su trabajo o estudio: llegó allí en "
           "la mañana).",
    "S20": "Las validaciones de estaciones temporales, corrales, accesos (Ricaurte de la Calle 13), "
           "ampliaciones y bicicleteros se suman a su estación (red/equivalencias_estaciones.csv).",
    "S21": "Capacidad de 250 pasajeros (biarticulado) en todos los servicios: no hay un dato por servicio.",
    "S22": "Franjas de la red (R2): mañana 05:30-08:30 y tarde 15:45-18:45, las 3 horas con más entradas "
           "de toda la red. La tarde de la Fase 2 (17:00-20:00, ruta_fb28.json) no cambia.",
    "S23": "Demanda (R7) = promedio de los días hábiles del 24 al 31 de agosto de 2026: desde el 22 de agosto "
           "(cierre de Calle 76 y apertura de Calle 72) la red de las validaciones es la del GTFS. Patio Bonito, "
           "cerrada en agosto, usa los días hábiles del 19 al 30 de octubre de 2026 (F17, R10).",
    "S24": "La flota y las salidas son las programadas en el GTFS y no se escalan por la evasión; la demanda "
           "sí (R11). No se modelan cierres por obras ni otras incidencias (R6).",
    "S25": "Color de cada servicio = el de su letra de destino en la paleta del equipo (F19); rutas fáciles en "
           "negro; Soacha (S) con el color de la G (R12). color_texto = blanco o negro, el de mayor contraste.",
}


def leer(nombre, carpeta=RED):
    with open(os.path.join(carpeta, nombre), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def numero(x):
    """'' -> None; '12' -> 12; '12.5' -> 12.5"""
    if x == "":
        return None
    v = float(x)
    return int(v) if v.is_integer() and "." not in x else v


def main():
    estaciones = leer("estaciones_red.csv")
    servicios = leer("servicios_red.csv")
    tramos = leer("tramos_red.csv")
    ciclos = leer("ciclos_red.csv")
    parametros = {p["parametro"]: p for p in leer("parametros.csv", AQUI)}  # los de la Fase 2
    parametros_red = {p["parametro"]: p["valor"] for p in leer("parametros_red.csv")}  # franjas de la red (R2)
    paleta = {p["letra"]: p for p in leer("paleta_colores.csv")}  # colores por letra (R12)
    factor = float(parametros["factor_correccion_demanda"]["valor"])

    id_de = {e["codigo_oficial"]: int(e["id"]) for e in estaciones}
    tramos_de = {}
    for t in tramos:
        tramos_de.setdefault(int(t["servicio_id"]), []).append(t)
    for lista in tramos_de.values():
        lista.sort(key=lambda t: int(t["posicion"]))

    # 1) Estaciones (vértices del grafo físico) y zonas
    lista_est = [{
        "id": int(e["id"]),
        "codigo": int(e["codigo_oficial"]),
        "nombre": e["nombre"],
        "lat": float(e["latitud"]),
        "lon": float(e["longitud"]),
        "zona": e["zona"],
        "linea": e["linea"],
        "es_portal": e["es_portal"] == "si",
    } for e in estaciones]
    zonas = {}
    for e in lista_est:
        z = zonas.setdefault(e["zona"], {"codigo": e["zona"], "lineas": [], "num_estaciones": 0,
                                         "color": paleta[e["zona"]]["color"],
                                         "color_texto": paleta[e["zona"]]["color_texto"]})
        z["num_estaciones"] += 1
        if e["linea"] not in z["lineas"]:
            z["lineas"].append(e["linea"])
    for z in zonas.values():
        z["lineas"].sort()

    # 2) Servicios (recorridos)
    lista_srv = []
    for s in servicios:
        i = int(s["id"])
        lista_srv.append({
            "id": i,
            "codigo": s["codigo"],
            "route_id": s["route_id"],
            "nombre": s["nombre"],
            "color": s["color"],
            "color_texto": s["color_texto"],
            "tipo": s["tipo"],
            "zona_destino": s["zona_destino"] or None,
            "variante": s["variante"] == "si",
            "paradas": [id_de[c] for c in s["paradas"].split(";")],
            "metros_tramos": [int(t["metros"]) for t in tramos_de[i]],
            "viajes_dia_habil": int(s["viajes_lv"]),
        })

    # 3) Escenarios
    escenarios = {}
    for esc in ESCENARIOS:
        srv_esc = []
        for s in servicios:
            i = int(s["id"])
            activo = int(s["salidas_" + esc]) > 0
            srv_esc.append({
                "servicio": i,
                "activo": activo,
                "salidas": int(s["salidas_" + esc]),
                "intervalo_s": numero(s["intervalo_s_" + esc]),
                "segundos_tramos": [int(t["segundos_" + esc]) for t in tramos_de[i]] if activo else None,
                "pareja": numero(s["pareja_" + esc]),
            })
        lista_ciclos = [{
            "servicios": [int(x) for x in c["servicios"].split(";")],
            "flota_base": int(c["flota_base"]),
            "flota_por_servicio": [int(x) for x in c["flota_por_servicio"].split(";")],
            "minuto_maximo": c["minuto_maximo"],
        } for c in ciclos if c["escenario"] == esc]
        demanda = [{
            "estacion": int(e["id"]),
            "entradas_h": float(e["entradas_h_" + esc]),
            "pasajeros_h": round(float(e["entradas_h_" + esc]) * factor, 1),
            "peso_destino": float(e["entradas_h_" + OPUESTO[esc]]),  # S19 (aprobado)
        } for e in estaciones]
        ventana = parametros_red["ventana_" + esc].split("-")
        escenarios[esc] = {
            "hora_inicio": ventana[0],  # la simulación arranca al inicio de la franja real (R2)
            "ventana_datos": ventana,
            "servicios": srv_esc,
            "ciclos": lista_ciclos,
            "flota_base": sum(c["flota_base"] for c in lista_ciclos),
            "demanda": demanda,
        }

    red = {
        "red": "troncal",
        "nombre": "Red troncal de TransMilenio: servicios troncales en día hábil (Fase 3)",
        "generado": date.today().isoformat(),
        "gtfs": {"archivo": "GTFS_20261013.zip", "fuente": "F7"},
        "num_estaciones": len(lista_est),
        "num_servicios": len(lista_srv),
        "zonas": [zonas[k] for k in sorted(zonas)],
        "estaciones": lista_est,
        "servicios": lista_srv,
        "global": {
            "capacidad_bus": int(parametros["capacidad_bus"]["valor"]),
            "tipo_vehiculo": parametros["tipo_vehiculo"]["valor"],
            "probabilidad_prioritario": float(parametros["probabilidad_prioritario"]["valor"]),
            "reserva_emergencia": int(parametros["reserva_emergencia"]["valor"]),
            "indice_evasion": float(parametros["indice_evasion"]["valor"]),
            "factor_correccion_demanda": factor,
            "segundos_retorno_portal": SEGUNDOS_RETORNO_PORTAL,
            "escala_demanda": ESCALA_DEMANDA,
        },
        "escenarios": escenarios,
        "unidades": {"segundos": "s", "metros": "m", "intervalo_s": "s", "entradas_h": "entradas/h (TuLlave)",
                     "pasajeros_h": "pasajeros/h (con corrección por evasión)", "lat_lon": "grados decimales WGS84"},
        "supuestos": SUPUESTOS,
        "fuentes": ("Ver datos/investigacion/fuentes.md (F3, F7, F10, F11, F17, F18, F19) y "
                    "datos/investigacion/red/diagnostico_red.md"),
        "licencia": LICENCIA,
    }

    verificar(red)
    comparar_con_fb28(red)
    with open(SALIDA, "w", encoding="utf-8", newline="\n") as f:
        json.dump(red, f, ensure_ascii=False, indent=2)
    print("Escrito:", SALIDA)


def verificar(red):
    """Comprobaciones de forma y de coherencia: si algo falla, el script se detiene."""
    E, S = red["num_estaciones"], red["num_servicios"]
    assert [e["id"] for e in red["estaciones"]] == list(range(E))
    assert [s["id"] for s in red["servicios"]] == list(range(S))
    assert len({e["codigo"] for e in red["estaciones"]}) == E, "códigos de estación repetidos"
    zonas = {z["codigo"] for z in red["zonas"]}
    assert "Z" not in zonas, "la zona Z está fuera del simulador (R5)"
    es_color = lambda c: len(c) == 7 and c[0] == "#" and all(x in "0123456789ABCDEF" for x in c[1:])
    for z in red["zonas"]:
        assert es_color(z["color"]) and es_color(z["color_texto"]), z["codigo"]
    for e in red["estaciones"]:
        assert 4.45 < e["lat"] < 4.85 and -74.25 < e["lon"] < -74.0, e["nombre"]
        assert e["zona"] in zonas
    usadas = set()
    for s in red["servicios"]:
        p = s["paradas"]
        assert len(p) >= 2 and all(0 <= x < E for x in p), s["codigo"]
        assert all(a != b for a, b in zip(p, p[1:])), f"{s['codigo']}: estación repetida seguida"
        assert len(s["metros_tramos"]) == len(p) - 1, s["codigo"]
        assert s["codigo"] not in {str(n) for n in range(110, 118)}, "los 110–117 están excluidos"
        assert es_color(s["color"]) and es_color(s["color_texto"]), s["codigo"]
        usadas.update(p)
    assert usadas == set(range(E)), "hay estaciones que ningún servicio usa"

    for nombre, esc in red["escenarios"].items():
        assert len(esc["servicios"]) == S and len(esc["demanda"]) == E, nombre
        for i, x in enumerate(esc["servicios"]):
            s = red["servicios"][i]
            assert x["servicio"] == i
            if x["activo"]:
                assert x["salidas"] > 0 and x["intervalo_s"] > 0, (nombre, s["codigo"])
                assert x["pareja"] is not None, f"{nombre}: {s['codigo']} corre sin pareja (R4)"
                assert len(x["segundos_tramos"]) == len(s["paradas"]) - 1, (nombre, s["codigo"])
                assert all(t > 0 for t in x["segundos_tramos"]), (nombre, s["codigo"])
            else:
                assert x["salidas"] == 0 and x["segundos_tramos"] is None and x["pareja"] is None, (nombre, s["codigo"])
            if x["pareja"] is not None:  # pareja recíproca, activa y con el recorrido al revés
                y = esc["servicios"][x["pareja"]]
                q = red["servicios"][x["pareja"]]
                assert y["activo"] and y["pareja"] == i, (nombre, s["codigo"])
                assert q["paradas"][0] == s["paradas"][-1] and q["paradas"][-1] == s["paradas"][0], (nombre, s["codigo"])
        en_ciclo = [m for c in esc["ciclos"] for m in c["servicios"]]
        activos = [x["servicio"] for x in esc["servicios"] if x["activo"]]
        assert sorted(en_ciclo) == sorted(activos), f"{nombre}: cada servicio activo debe estar en un solo ciclo"
        for c in esc["ciclos"]:
            assert len(c["servicios"]) == 2, f"{nombre}: cada ciclo es una pareja de ida y vuelta"
            assert sum(c["flota_por_servicio"]) == c["flota_base"] >= 0, nombre
        for d in esc["demanda"]:
            assert d["entradas_h"] >= 0 and d["pasajeros_h"] >= 0 and d["peso_destino"] >= 0, nombre


def comparar_con_fb28(red):
    """El B28 y el F28 de la red deben coincidir con datos/ruta_fb28.json (Fase 2).

    Los tiempos y la flota dependen de la franja: se comparan solo los escenarios con la misma franja que
    la Fase 2 (la mañana). La tarde de la red (15:45-18:45) es otra que la de la Fase 2 (17:00-20:00)."""
    with open(RUTA_FB28, encoding="utf-8") as f:
        fb = json.load(f)
    andenes = fb["andenes"]
    n = fb["num_estaciones"]
    por_codigo = {s["codigo"]: s for s in red["servicios"] if not s["variante"]}
    b28, f28 = por_codigo["B28"], por_codigo["F28"]
    for srv, rango in ((b28, range(0, n)), (f28, range(n, 2 * n))):
        assert len(srv["paradas"]) == n, srv["codigo"]
        for e_id, a in zip(srv["paradas"], (andenes[i] for i in rango)):
            e = red["estaciones"][e_id]
            assert abs(e["lat"] - a["lat"]) < 1e-5 and abs(e["lon"] - a["lon"]) < 1e-5, (srv["codigo"], a["nombre"])
    iguales = [n for n, esc in red["escenarios"].items() if esc["ventana_datos"] == fb["escenarios"][n]["ventana_datos"]]
    assert "manana" in iguales, "la mañana de la red debe tener la misma franja que la Fase 2"
    for nombre in iguales:
        esc = red["escenarios"][nombre]
        tramos_fb = fb["escenarios"][nombre]["tramos"]
        for srv, inicio in ((b28, 0), (f28, n)):
            mios = esc["servicios"][srv["id"]]["segundos_tramos"]
            suyos = [tramos_fb[inicio + k]["segundos"] for k in range(n - 1)]
            assert mios == suyos, (nombre, srv["codigo"], mios, suyos)
        ciclo = next(c for c in esc["ciclos"] if b28["id"] in c["servicios"])
        assert sorted(ciclo["servicios"]) == sorted([b28["id"], f28["id"]]), nombre
        assert ciclo["flota_base"] == fb["escenarios"][nombre]["flota_base"], nombre
        reparto = dict(zip(ciclo["servicios"], ciclo["flota_por_servicio"]))
        assert reparto[b28["id"]] == fb["escenarios"][nombre]["flota_base_por_sentido"]["B"], nombre
        assert reparto[f28["id"]] == fb["escenarios"][nombre]["flota_base_por_sentido"]["F"], nombre
    print("FB28: recorrido, coordenadas y, en", ", ".join(iguales), "tiempos de tramo y flota iguales a ruta_fb28.json")


if __name__ == "__main__":
    main()
