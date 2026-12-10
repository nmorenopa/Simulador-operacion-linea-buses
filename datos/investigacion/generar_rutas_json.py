"""
Genera datos/rutas/: una ruta lista para el simulador por cada pareja de servicios de la red
(ida y regreso), con el mismo formato de datos/ruta_fb28.json, más el índice datos/rutas/indice.json.

Uso (desde la raíz del repositorio, después de generar_red_json.py):
    python datos/investigacion/generar_rutas_json.py

Solo usa la biblioteca estándar de Python. Lee datos/red_troncal.json y datos/ruta_fb28.json.

De dónde sale cada dato (todo viene de red_troncal.json, que ya salió del GTFS y de las validaciones):
    - Andenes: las paradas del servicio de ida (sentido "B", la primera mitad del anillo) y las
      del de regreso (sentido "F", la segunda mitad). "B" y "F" son solo los nombres internos de
      los dos sentidos; el código real va en el campo "servicio" de cada andén (C17, H17...).
    - Tramos: los segundos de cada tramo del servicio en esa franja. Al final de cada sentido,
      el retorno dentro del portal (segundos_retorno_portal, como en el FB28).
    - Flota: la del ciclo que forman los dos servicios (flota_base y flota_por_servicio).
      Tope = flota base + reserva de emergencia, como en el FB28.
    - Demanda de cada andén: la MISMA fórmula del FB28 (tasas_escenarios.csv):
          pasajeros/h de la estación × salidas del servicio / salidas de todos los servicios
          activos que paran ahí
      La red modela menos servicios que el GTFS completo, así que a cada uno le toca una parte
      más grande. Se corrige con un factor por franja medido en el propio FB28 (lo que da el
      archivo real dividido entre lo que da esta fórmula). En la llegada de cada sentido, 0
      (supuesto S12: ahí solo se baja la gente).

Qué parejas se incluyen: las que paran en las mismas estaciones a la ida y al regreso (el
Simulador supone dos sentidos con las mismas estaciones) y operan en las dos franjas. El B28/F28
no se genera: su archivo real (ruta_fb28.json) tiene datos más finos y el índice apunta a él.
"""

import json
import os
from datetime import date

# Carpetas: este script vive en datos/investigacion/ y escribe en datos/rutas/.
AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.dirname(AQUI)
CARPETA_RUTAS = os.path.join(DATOS, "rutas")
ARCHIVO_RED = os.path.join(DATOS, "red_troncal.json")
ARCHIVO_FB28 = os.path.join(DATOS, "ruta_fb28.json")

ESCENARIOS = ("manana", "tarde")
ID_FB28 = "B28-F28"
LETRAS = "ABCDEFGHJKLMS"           # letras de zona con las que empiezan los códigos troncales


def leer(archivo):
    with open(archivo, encoding="utf-8") as f:
        return json.load(f)


def escribir(archivo, datos):
    # newline="\n": el mismo archivo (fin de línea LF) en Windows, macOS y Linux
    with open(archivo, "w", encoding="utf-8", newline="\n") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)


def id_de(ida, regreso):
    """'C17-H17' para una troncal; 'facil-2' para una ruta fácil (mismo código en los dos sentidos)."""
    if ida["codigo"] == regreso["codigo"]:
        return f"facil-{ida['codigo']}"
    return f"{ida['codigo']}-{regreso['codigo']}"


def numero_de(codigo):
    """El número de la ruta: 'C17' -> '17'; en las fáciles el código ya es el número."""
    return codigo.lstrip(LETRAS) or codigo


def tasas_red(red, escenario, servicio):
    """
    Pasajeros/h que llegan a cada andén del servicio, con la fórmula del FB28 y SIN calibrar.
    La última parada vale 0 (solo se baja la gente).
    """
    datos = red["escenarios"][escenario]
    por_servicio = {s["servicio"]: s for s in datos["servicios"]}
    demanda = {d["estacion"]: d["pasajeros_h"] for d in datos["demanda"]}
    # Salidas de todos los servicios activos que RECOGEN gente en cada estación
    # (en su última parada nadie se sube)
    salidas_en = {}
    for s in red["servicios"]:
        if por_servicio[s["id"]]["activo"]:
            for e in s["paradas"][:-1]:
                salidas_en[e] = salidas_en.get(e, 0) + por_servicio[s["id"]]["salidas"]
    salidas = por_servicio[servicio["id"]]["salidas"]
    paradas = servicio["paradas"]
    return [0.0 if k == len(paradas) - 1 else demanda[e] * salidas / salidas_en[e]
            for k, e in enumerate(paradas)]


def factores_calibracion(red, fb28):
    """Por franja: pasajeros/h del archivo real del FB28 / los que da tasas_red con sus servicios."""
    ida = next(s for s in red["servicios"] if s["codigo"] == "B28")
    regreso = next(s for s in red["servicios"] if s["codigo"] == "F28")
    factores = {}
    for escenario in ESCENARIOS:
        real = sum(t["pasajeros_por_hora"] for t in fb28["escenarios"][escenario]["tasas_llegada"])
        formula = sum(tasas_red(red, escenario, ida)) + sum(tasas_red(red, escenario, regreso))
        factores[escenario] = round(real / formula, 4)
    return factores


def parejas(red):
    """
    Las parejas (ida, regreso) de la red, cada una una sola vez, con el motivo si no se puede
    simular (None si sí se puede).
    """
    servicios = red["servicios"]
    manana = {s["servicio"]: s for s in red["escenarios"]["manana"]["servicios"]}
    vistos = set()
    for ida in servicios:
        pareja = manana[ida["id"]].get("pareja")
        if pareja is None or ida["id"] in vistos:
            continue
        vistos |= {ida["id"], pareja}
        regreso = servicios[pareja]
        motivo = None
        if ida["paradas"] != list(reversed(regreso["paradas"])):
            motivo = "la ida y el regreso no paran en las mismas estaciones"
        else:
            for escenario in ESCENARIOS:
                activos = {s["servicio"]: s["activo"] for s in red["escenarios"][escenario]["servicios"]}
                if not (activos[ida["id"]] and activos[regreso["id"]]):
                    motivo = f"no opera en los dos sentidos en la franja '{escenario}'"
        yield ida, regreso, motivo


def armar_ruta(red, ida, regreso, factores):
    """La ruta de una pareja, con el formato de ruta_fb28.json."""
    estaciones = red["estaciones"]
    andenes = []
    for servicio, sentido in ((ida, "B"), (regreso, "F")):
        paradas = servicio["paradas"]
        for k, e in enumerate(paradas):
            if k == 0:
                tipo = "salida_portal"
            elif k == len(paradas) - 1:
                tipo = "llegada_portal"
            else:
                tipo = "intermedio"
            andenes.append({
                "id": len(andenes),
                "orden_estacion": k + 1,
                "nombre": estaciones[e]["nombre"],
                "codigo": estaciones[e]["codigo"],
                "sentido": sentido,
                "servicio": servicio["codigo"],
                "lat": estaciones[e]["lat"],
                "lon": estaciones[e]["lon"],
                "es_portal": estaciones[e]["es_portal"],
                "tipo": tipo,
            })
    total = len(andenes)

    escenarios = {}
    for escenario in ESCENARIOS:
        datos = red["escenarios"][escenario]
        por_servicio = {s["servicio"]: s for s in datos["servicios"]}
        tramos = []
        tasas = []
        for servicio in (ida, regreso):
            inicio = len(tramos)
            segundos = por_servicio[servicio["id"]]["segundos_tramos"]
            for k, (s, metros) in enumerate(zip(segundos, servicio["metros_tramos"])):
                tramos.append({"desde": inicio + k, "hasta": inicio + k + 1, "segundos": s,
                               "distancia_metros": metros, "tipo": "recorrido"})
            ultimo = inicio + len(servicio["paradas"]) - 1
            tramos.append({"desde": ultimo, "hasta": (ultimo + 1) % total,
                           "segundos": red["global"]["segundos_retorno_portal"],
                           "distancia_metros": 0, "tipo": "retorno_portal"})
            for k, valor in enumerate(tasas_red(red, escenario, servicio)):
                tasas.append({"anden": inicio + k,
                              "pasajeros_por_hora": round(valor * factores[escenario], 1),
                              "sin_calibrar": round(valor, 1)})
        ciclo = next(c for c in datos["ciclos"] if set(c["servicios"]) == {ida["id"], regreso["id"]})
        flota = dict(zip(ciclo["servicios"], ciclo["flota_por_servicio"]))
        escenarios[escenario] = {
            "hora_inicio": datos["hora_inicio"],
            "ventana_datos": datos["ventana_datos"],
            "tramos": tramos,
            "tasas_llegada": tasas,
            "flota_base": ciclo["flota_base"],
            "flota_base_por_sentido": {"B": flota[ida["id"]], "F": flota[regreso["id"]]},
            "tope_flota": ciclo["flota_base"] + red["global"]["reserva_emergencia"],
        }

    primera = estaciones[ida["paradas"][0]]["nombre"]
    ultima = estaciones[ida["paradas"][-1]]["nombre"]
    return {
        "id": id_de(ida, regreso),
        "ruta": numero_de(ida["codigo"]),
        "nombre": f"{primera} ↔ {ultima} ({ida['codigo']} / {regreso['codigo']})",
        "generado": date.today().isoformat(),
        "num_estaciones": len(ida["paradas"]),
        "num_andenes": total,
        "andenes": andenes,
        "global": {clave: red["global"][clave] for clave in (
            "capacidad_bus", "tipo_vehiculo", "probabilidad_prioritario", "reserva_emergencia",
            "indice_evasion", "factor_correccion_demanda", "segundos_retorno_portal")},
        "escenarios": escenarios,
        "unidades": {"segundos": "s", "distancia_metros": "m", "pasajeros_por_hora": "pasajeros/h",
                     "lat_lon": "grados decimales WGS84"},
        "supuestos": ("Generada desde red_troncal.json con generar_rutas_json.py. Demanda: la fórmula del "
                      "FB28 (tasas_escenarios.csv) con los datos de la red, por el factor de calibración "
                      f"medido en el FB28 ({factores['manana']} en la mañana y {factores['tarde']} en la "
                      "tarde). Ver datos/README.md, sección Rutas."),
        "fuentes": red["fuentes"],
        "licencia": red["licencia"],
    }


def entrada_indice(red, ida, regreso, archivo):
    """Lo que la web necesita para listar una ruta, sin abrir su archivo."""
    estaciones = red["estaciones"]
    return {
        "id": id_de(ida, regreso),
        "tipo": "facil" if ida["tipo"] == "facil" else "troncal",
        "desde": estaciones[ida["paradas"][0]]["nombre"],
        "hasta": estaciones[ida["paradas"][-1]]["nombre"],
        "num_estaciones": len(ida["paradas"]),
        "servicios": [{"codigo": s["codigo"], "color": s["color"], "color_texto": s["color_texto"]}
                      for s in (ida, regreso)],
        # Troncales (zonas) de las estaciones donde para: para filtrar desde el mapa
        "zonas": sorted({estaciones[e]["zona"] for e in ida["paradas"]}),
        "archivo": archivo,
    }


def main():
    red = leer(ARCHIVO_RED)
    fb28 = leer(ARCHIVO_FB28)
    factores = factores_calibracion(red, fb28)
    os.makedirs(CARPETA_RUTAS, exist_ok=True)

    indice = []
    descartadas = []
    for ida, regreso, motivo in parejas(red):
        if motivo:
            descartadas.append(f"{ida['codigo']}/{regreso['codigo']}: {motivo}")
            continue
        if id_de(ida, regreso) == ID_FB28:
            indice.append(entrada_indice(red, ida, regreso, "ruta_fb28.json"))
            continue
        ruta = armar_ruta(red, ida, regreso, factores)
        verificar(ruta)
        archivo = f"rutas/{ruta['id']}.json"
        escribir(os.path.join(DATOS, archivo), ruta)
        indice.append(entrada_indice(red, ida, regreso, archivo))

    # El FB28 primero (es la ruta de la Fase 2); después las troncales y las fáciles, por código
    indice.sort(key=lambda r: (r["id"] != ID_FB28, r["tipo"] == "facil", r["id"]))
    ids = [r["id"] for r in indice]
    assert len(ids) == len(set(ids)), "hay dos rutas con el mismo id"
    escribir(os.path.join(CARPETA_RUTAS, "indice.json"), {
        "generado": date.today().isoformat(),
        "factores_calibracion": factores,
        "rutas": indice,
        "descartadas": descartadas,
    })
    print(f"Escritas {len(indice) - 1} rutas en {CARPETA_RUTAS} (más el FB28 real en el índice).")
    print("Factores de calibración de la demanda:", factores)
    for texto in descartadas:
        print("  Sin simular:", texto)


def verificar(ruta):
    """Las mismas comprobaciones de generar_ruta_json.py: si algo falla, no se escribe nada."""
    n2 = ruta["num_andenes"]
    andenes = ruta["andenes"]
    assert len(andenes) == n2 and n2 % 2 == 0 and [a["id"] for a in andenes] == list(range(n2))
    mitad = n2 // 2
    assert all(a["sentido"] == "B" for a in andenes[:mitad]) and all(a["sentido"] == "F" for a in andenes[mitad:])
    assert len({a["servicio"] for a in andenes[:mitad]}) == 1 and len({a["servicio"] for a in andenes[mitad:]}) == 1
    assert andenes[0]["tipo"] == "salida_portal" and andenes[mitad - 1]["tipo"] == "llegada_portal"
    assert andenes[mitad]["tipo"] == "salida_portal" and andenes[-1]["tipo"] == "llegada_portal"
    for a in andenes:
        assert 4.45 < a["lat"] < 4.85 and -74.25 < a["lon"] < -73.98, a["nombre"]
    for nombre, esc in ruta["escenarios"].items():
        assert len(esc["tramos"]) == n2 and len(esc["tasas_llegada"]) == n2, nombre
        assert all(t["segundos"] > 0 for t in esc["tramos"]), nombre
        assert sum(1 for t in esc["tramos"] if t["tipo"] == "retorno_portal") == 2, nombre
        for a, t in zip(andenes, esc["tasas_llegada"]):
            if a["tipo"] == "llegada_portal":
                assert t["pasajeros_por_hora"] == 0, (nombre, a["nombre"])
        assert sum(esc["flota_base_por_sentido"].values()) == esc["flota_base"], nombre
        assert esc["tope_flota"] == esc["flota_base"] + ruta["global"]["reserva_emergencia"], nombre


if __name__ == "__main__":
    main()
