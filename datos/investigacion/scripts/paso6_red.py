"""
Paso 6 (Fase 3): la red troncal completa. Lee los mismos datos crudos de la Fase 2, pero para TODAS
las estaciones y servicios troncales, y genera en datos/investigacion/red/:

  - estaciones_red.csv   una fila por estación de la red: código oficial, nombre, coordenadas, zona
                         (troncal) y entradas por hora en cada escenario
  - servicios_red.csv    una fila por servicio (registro de ruta del GTFS): recorrido, viajes,
                         intervalo entre buses y pareja de ida y vuelta en cada escenario
  - tramos_red.csv       una fila por tramo de cada servicio: segundos (L-V y por escenario) y metros
  - ciclos_red.csv       parejas de servicios que comparte un mismo bus y su flota base por escenario
  - diagnostico_red.md   reporte para el equipo: qué casó, qué no, qué se excluyó y por qué

Entradas (en fuentes_crudas/ y en red/):
  - GTFS_20261013.zip (F7): servicios, paradas y horarios programados
  - Estaciones_Troncales_de_TRANSMILENIO.geojson (F3): código oficial, coordenadas y tipo de estación
  - 08_TM_Resumen_de_Validaciones_..._Agosto_..._Intervalo_15_Mint.xlsx (F10): entradas por estación y su línea
  - 10_TM_Resumen_de_Validaciones_..._Octubre_..._Intervalo_15_Mint.xlsx (F17): solo para Patio Bonito,
    que estaba cerrada en agosto (red/equivalencias_estaciones.csv, tipo validaciones_otro_periodo)
  - red/equivalencias_estaciones.csv: casos especiales revisados a mano (temporales, corrales…)
  - red/parametros_red.csv: franjas de la red, días de la demanda y zonas fuera del simulador
  - red/paleta_colores.csv: color de cada letra de destino (paleta del equipo, F19)
  - parametros.csv (de la Fase 2): solo el factor de corrección por evasión y la capacidad del bus

Requiere openpyxl (igual que paso4_demanda.py).

Definiciones (para la sustentación; se escriben también en resumen_datos.md). Las "R" son las
decisiones del equipo del 8-dic-2026 (docs/plan_fase3.md, etapa 0, en el historial de Git: commit 2f3b53a):
  - Servicio = un registro de ruta troncal del GTFS (agency_id 1), sin los 110–117, que tiene pareja
    de vuelta en al menos un escenario (R4). Cada sentido es un registro: el B28 y el F28 son dos
    servicios. Los que no tienen pareja en ningún escenario se quitan: sin vuelta no hay anillo.
  - Franjas de la red (R2) = las de red/parametros_red.csv: mañana 05:30–08:30 y tarde 15:45–18:45,
    las 3 horas con más entradas de toda la red. NO son las de parametros.csv (Fase 2, 17:00–20:00).
  - Día hábil = viajes cuyo service_id corre los martes (igual que paso3_gtfs.py). Solo se simulan
    días hábiles en las franjas pico (decisión del equipo, 8-dic-2026).
  - Recorrido del servicio = el patrón de paradas con más viajes en día hábil (S16). Los viajes
    parciales del mismo registro cuentan en la frecuencia y en la flota, pero no cambian el recorrido.
  - Tiempo de un tramo = llegada a la parada siguiente - salida de la parada actual, mediana de los
    viajes del registro que hacen ese tramo; la franja es la de la salida desde su primera parada
    (el mismo método de paso3_gtfs.py, para que el FB28 dé lo mismo que en la Fase 2).
  - Salidas en la ventana = viajes del registro que salen de su primera parada dentro de la ventana.
    Intervalo medio = duración de la ventana / salidas (S17).
  - Pareja = el registro con el mismo número de servicio cuyo recorrido empieza donde termina el otro
    y termina donde empieza, activo en el mismo escenario (S18). Un bus alterna entre los dos.
  - Flota base de un ciclo (una pareja) = máximo, minuto a minuto dentro de la ventana, de viajes en
    curso de sus dos servicios (el mismo conteo de paso3_gtfs.py). Sale del GTFS y no se escala (R11).
  - Entradas por hora = promedio de los días de `dias_demanda` (días hábiles del 24 al 31 de agosto
    de 2026, R7), sumando todos los códigos de F10 que corresponden a la estación (como en
    paso4_demanda.py). Patio Bonito usa los días hábiles del 19 al 30 de octubre (F17, R10).
  - Zona = la línea de validaciones de la estación ("Zona B AutoNorte" → zona B), decisión del equipo
    (8-dic). Las zonas de `zonas_fuera` (la Z, R5) no entran.
  - Color de un servicio = el de su letra de destino en la paleta (R12); rutas fáciles en negro.
"""

import collections
import csv
import datetime
import io
import json
import os
import re
import zipfile

import openpyxl

from comun import CRUDOS, entero, escribir_csv, haversine_m, leer_csv, leer_parametros, mediana, minutos

ZIP = os.path.join(CRUDOS, "GTFS_20261013.zip")
GEOJSON = os.path.join(CRUDOS, "Estaciones_Troncales_de_TRANSMILENIO.geojson")
XLSX = os.path.join(CRUDOS, "08_TM_Resumen_de_Validaciones_Troncales_al_31_de_Agosto_del_2026_Intervalo_15_Mint.xlsx")
XLSX_OTRO = os.path.join(CRUDOS, "10_TM_Resumen_de_Validaciones_Troncales_al_31_de_Octubre_del_2026_Intervalo_15_Mint.xlsx")
RED = "red"  # subcarpeta de datos/investigacion/ con las salidas de este paso

AGENCIA_TRONCAL = "1"
EXCLUIDOS = {str(n) for n in range(110, 118)}  # decisión del equipo (8-dic-2026)
# Festivos en Colombia de los meses que se leen (agosto: igual que paso4_demanda.py; octubre: 12-oct)
FESTIVOS = {datetime.date(2026, 8, 7), datetime.date(2026, 8, 17), datetime.date(2026, 10, 12)}
DISTANCIA_AVISO_M = 150  # si GTFS y GeoJSON difieren más que esto, se reporta
MESES = {8: "agosto", 10: "octubre"}


def seg(hhmmss):
    h, m, s = map(int, hhmmss.split(":"))
    return h * 3600 + m * 60 + s


def leer_tabla(z, nombre):
    with z.open(nombre) as f:
        return list(csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")))


def numero_servicio(codigo):
    """'B28' -> '28'; '1' -> '1' (las rutas fáciles no llevan letra)."""
    return re.sub(r"^[A-Z]", "", codigo)


def clave_orden_servicio(codigo, route_id):
    """Fáciles (1–8) primero; luego por letra y número: A52, A60, …, B10, B11…"""
    letra = "" if codigo[0].isdigit() else codigo[0]
    return (letra, int(numero_servicio(codigo)), route_id)


# --------------------------------------------------------------------------------------------
# 1. Equivalencias revisadas a mano
# --------------------------------------------------------------------------------------------

def leer_equivalencias():
    eq = collections.defaultdict(dict)
    for fila in leer_csv(os.path.join(RED, "equivalencias_estaciones.csv")):
        eq[fila["tipo"]][fila["codigo_origen"]] = fila
    return eq


def leer_parametros_red():
    """Franjas, días de la demanda y zonas fuera (red/parametros_red.csv, decisiones del 8-dic-2026).

    Devuelve (ventanas, días de F10, días de F17, zonas fuera). Las ventanas van en minutos desde la
    medianoche: {'manana': (330, 510), 'tarde': (945, 1125)}."""
    P = {p["parametro"]: p["valor"] for p in leer_csv(os.path.join(RED, "parametros_red.csv"))}
    vent = {}
    for esc in ("manana", "tarde"):
        a, b = P["ventana_" + esc].split("-")
        vent[esc] = (minutos(a), minutos(b))
    dias = [datetime.date.fromisoformat(d) for d in P["dias_demanda"].split(";")]
    dias_otro = [datetime.date.fromisoformat(d) for d in P["dias_demanda_otro_periodo"].split(";")]
    for lista in (dias, dias_otro):
        assert len({(d.year, d.month) for d in lista}) == 1, "los días de cada lista deben ser de un solo mes"
        for d in lista:
            assert d.weekday() < 5 and d not in FESTIVOS, f"{d} no es un día hábil"
    return vent, dias, dias_otro, set(P["zonas_fuera"].split(";"))


# --------------------------------------------------------------------------------------------
# 2. GTFS: servicios, recorridos, tiempos, frecuencias
# --------------------------------------------------------------------------------------------

def leer_gtfs(eq):
    z = zipfile.ZipFile(ZIP)
    routes = {r["route_id"]: r for r in leer_tabla(z, "routes.txt")}
    stops = {s["stop_id"]: s for s in leer_tabla(z, "stops.txt")}
    calendar = {c["service_id"]: c for c in leer_tabla(z, "calendar.txt")}
    feed = leer_tabla(z, "feed_info.txt")[0]
    habiles = {s for s, c in calendar.items() if c["tuesday"] == "1"}

    troncal = {r["route_id"]: r for r in routes.values() if r["agency_id"] == AGENCIA_TRONCAL}
    seleccion = {rid: r for rid, r in troncal.items() if r["route_short_name"] not in EXCLUIDOS}
    excluidos = sorted((r["route_short_name"], rid) for rid, r in troncal.items() if rid not in seleccion)
    viajes = {t["trip_id"]: t["route_id"] for t in leer_tabla(z, "trips.txt")
              if t["route_id"] in seleccion and t["service_id"] in habiles}

    # Paradas de cada viaje, leídas en flujo (stop_times.txt pesa unos 570 MB)
    pasos = collections.defaultdict(list)
    with z.open("stop_times.txt") as f:
        lector = csv.reader(io.TextIOWrapper(f, encoding="utf-8-sig"))
        cab = next(lector)
        i_trip, i_arr, i_dep, i_stop, i_seq, i_dist = (cab.index(c) for c in (
            "trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence", "shape_dist_traveled"))
        for r in lector:
            if r[i_trip] in viajes:
                pasos[r[i_trip]].append((int(r[i_seq]), r[i_stop], seg(r[i_arr]), seg(r[i_dep]), float(r[i_dist])))

    def estacion_gtfs(stop_id):
        """Estación (parent_station) de una parada; las paradas huérfanas van por equivalencia."""
        if stop_id in eq["parada_gtfs"]:
            return eq["parada_gtfs"][stop_id]["codigo_destino"]
        return stops[stop_id]["parent_station"] or stop_id

    # Cada viaje queda como lista de (estación, llegada, salida, distancia), sin estaciones repetidas seguidas
    recorridos = {}
    for t, lista in pasos.items():
        lista.sort()
        limpio = []
        for _, stop_id, llegada, salida, dist in lista:
            e = estacion_gtfs(stop_id)
            if limpio and limpio[-1][0] == e:  # dos paradas seguidas de la misma estación: se unen
                limpio[-1] = (e, limpio[-1][1], salida, dist)
            else:
                limpio.append((e, llegada, salida, dist))
        recorridos[t] = limpio
    return dict(routes=seleccion, excluidos=excluidos, stops=stops, viajes=viajes, recorridos=recorridos,
                feed=feed, habiles=sorted(habiles))


def analizar_servicios(g, vent):
    """Recorrido principal, tiempos de tramo, salidas por ventana y viajes en curso por minuto."""
    por_ruta = collections.defaultdict(list)
    for t, rid in g["viajes"].items():
        por_ruta[rid].append(g["recorridos"][t])

    servicios = {}
    for rid, ruta in g["routes"].items():
        lista = por_ruta[rid]
        patrones = collections.Counter(tuple(p[0] for p in v) for v in lista)
        # Patrón principal: más viajes; si empatan, el más largo y luego el menor (para que sea reproducible)
        principal, n_principal = sorted(patrones.items(), key=lambda kv: (-kv[1], -len(kv[0]), kv[0]))[0]

        # Tiempos y distancias por tramo (todas las variantes del registro, como paso3_gtfs.py)
        datos = collections.defaultdict(lambda: collections.defaultdict(list))
        metros = collections.defaultdict(list)
        salidas = collections.Counter()
        en_curso = []  # (inicio_s, fin_s) de cada viaje, para la flota
        for v in lista:
            for a, b in zip(v, v[1:]):
                k = (a[0], b[0])
                s = b[1] - a[2]
                datos[k]["lv"].append(s)
                metros[k].append(b[3] - a[3])
                for esc, (x, y) in vent.items():
                    if x <= a[2] // 60 < y:
                        datos[k][esc].append(s)
            for esc, (x, y) in vent.items():
                if x <= v[0][2] // 60 < y:
                    salidas[esc] += 1
            en_curso.append((v[0][2], v[-1][1]))

        tramos = []
        for i, k in enumerate(zip(principal, principal[1:])):
            d = datos[k]
            tramos.append({
                "posicion": i, "desde": k[0], "hasta": k[1],
                "lv": entero(mediana(d["lv"])), "n_lv": len(d["lv"]),
                **{esc: (entero(mediana(d[esc])) if d[esc] else None) for esc in vent},
                **{"n_" + esc: len(d[esc]) for esc in vent},
                "metros": entero(mediana(metros[k])),
            })
        servicios[rid] = {
            "route": ruta, "codigo": ruta["route_short_name"], "principal": principal,
            "viajes_lv": len(lista), "viajes_principal": n_principal, "patrones": len(patrones),
            "tramos": tramos, "salidas": salidas, "en_curso": en_curso,
        }
    return servicios


def emparejar(servicios, vent):
    """Pareja de cada servicio en cada escenario (S18). Devuelve {esc: {rid: rid_pareja | None}}."""
    parejas = {}
    for esc in vent:
        activos = [rid for rid, s in servicios.items() if s["salidas"][esc] > 0]
        par = {}
        for a in activos:
            sa = servicios[a]
            cand = [b for b in activos if b != a
                    and numero_servicio(servicios[b]["codigo"]) == numero_servicio(sa["codigo"])
                    and servicios[b]["principal"][0] == sa["principal"][-1]
                    and servicios[b]["principal"][-1] == sa["principal"][0]]
            assert len(cand) <= 1, f"Pareja ambigua para {sa['codigo']} ({a}) en {esc}: {cand}"
            par[a] = cand[0] if cand else None
        for a, b in par.items():  # la relación debe ser recíproca
            assert b is None or par[b] == a, (esc, a, b)
        parejas[esc] = par
    return parejas


def flota_ciclos(servicios, parejas, vent):
    """Ciclos (cada pareja de ida y vuelta) y su flota base por escenario, contando minuto a minuto."""
    ciclos = {}
    for esc, (x, y) in vent.items():
        vistos, lista = set(), []
        for rid in sorted(parejas[esc], key=lambda r: clave_orden_servicio(servicios[r]["codigo"], r)):
            if rid in vistos:
                continue
            miembros = [rid, parejas[esc][rid]]  # con R4, todo servicio activo tiene pareja
            vistos.update(miembros)
            mejor = None
            for m in range(x, y):
                t = m * 60
                c = [sum(1 for ini, fin in servicios[r]["en_curso"] if ini <= t < fin) for r in miembros]
                if mejor is None or sum(c) > mejor[0]:
                    mejor = (sum(c), m, c)
            lista.append({"miembros": miembros, "flota": mejor[0], "minuto": mejor[1], "reparto": mejor[2]})
        ciclos[esc] = lista
    return ciclos


# --------------------------------------------------------------------------------------------
# 3. GeoJSON (código oficial, coordenadas, portales)
# --------------------------------------------------------------------------------------------

def leer_geojson():
    with open(GEOJSON, encoding="utf-8") as f:
        gj = json.load(f)
    return {str(ft["properties"]["cod_nodo"]): ft for ft in gj["features"]}


# --------------------------------------------------------------------------------------------
# 4. Validaciones (F10): entradas por estación y su línea (zona)
# --------------------------------------------------------------------------------------------

def leer_validaciones(xlsx, dias, solo=None):
    """Lee un archivo mensual de validaciones (F10 o F17; los dos tienen el mismo formato).

    dias: fechas de ese mes que se promedian; solo: si se da, solo se leen esos códigos.
    Devuelve ({código: nombre y línea}, {(código, minuto de inicio del intervalo): entradas promedio})."""
    ws = openpyxl.load_workbook(xlsx, read_only=True)["Validaciones Tullave"]
    # La fila 7 es el encabezado: la columna G (índice 6) trae la fecha del día 1 del mes
    primero = next(ws.iter_rows(min_row=7, max_row=7, values_only=True))[6]
    assert primero.date() == dias[0].replace(day=1), f"{os.path.basename(xlsx)} no es del mes de {dias[0]}"
    columnas = [6 + d.day - 1 for d in dias]  # columna de cada día
    codigos = {}
    suma = collections.defaultdict(float)  # (código, minuto de inicio del intervalo) -> suma en los días
    for fila in ws.iter_rows(min_row=8, values_only=True):
        m = re.match(r"\((\d+)\)\s*(.*)", str(fila[3] or ""))
        if not m:
            continue
        cod = m.group(1).zfill(5)
        if solo is not None and cod not in solo:
            continue
        info = codigos.setdefault(cod, {"nombre": m.group(2).strip(), "lineas": collections.Counter()})
        info["lineas"][fila[2]] += 1
        t = fila[5]
        for i in columnas:
            v = fila[i]
            if isinstance(v, (int, float)):
                suma[(cod, t.hour * 60 + t.minute)] += v
    for cod, info in codigos.items():
        assert len(info["lineas"]) == 1, f"El código {cod} aparece en varias líneas: {info['lineas']}"
        info["linea"] = next(iter(info["lineas"]))
    promedio = {k: v / len(dias) for k, v in suma.items()}
    return codigos, promedio


def texto_dias(dias):
    """Lista de fechas -> 'los 6 días hábiles del 24 al 31 de agosto de 2026'."""
    return (f"los {len(dias)} días hábiles del {dias[0].day} al {dias[-1].day} de {MESES[dias[0].month]} "
            f"de {dias[0].year}")


def zona_de_linea(linea):
    """'(33) Zona B AutoNorte' -> ('B', 'Zona B AutoNorte'). Las líneas de rutas duales no son zonas."""
    m = re.match(r"\(\d+\)\s*Zona\s+([A-Z])\s+(.*)", linea or "")
    return (m.group(1), f"Zona {m.group(1)} {m.group(2).strip()}") if m else (None, None)


# --------------------------------------------------------------------------------------------
# 5. Programa principal
# --------------------------------------------------------------------------------------------

def main():
    vent, dias, dias_otro, zonas_fuera = leer_parametros_red()
    _, P = leer_parametros()
    paleta = {f["letra"]: f for f in leer_csv(os.path.join(RED, "paleta_colores.csv"))}
    eq = leer_equivalencias()
    print("Leyendo el GTFS…")
    g = leer_gtfs(eq)
    todos = analizar_servicios(g, vent)

    # --- R4: solo quedan los servicios con pareja de vuelta en al menos un escenario ---
    parejas = emparejar(todos, vent)
    con_pareja = {rid for par in parejas.values() for rid, otro in par.items() if otro}
    servicios = {rid: s for rid, s in todos.items() if rid in con_pareja}
    sin_pareja = sorted(set(todos) - con_pareja, key=lambda r: clave_orden_servicio(todos[r]["codigo"], r))
    parejas = emparejar(servicios, vent)  # las mismas parejas, ya sin los servicios quitados
    for esc, par in parejas.items():
        solos = [servicios[r]["codigo"] for r, otro in par.items() if not otro]
        assert not solos, f"En {esc} hay servicios activos cuya pareja no corre en ese escenario: {solos}"
    ciclos = flota_ciclos(servicios, parejas, vent)

    gj = leer_geojson()
    print("Leyendo las validaciones…")
    val, prom = leer_validaciones(XLSX, dias)
    # Estaciones cerradas en el mes de F10 (Patio Bonito): sus entradas salen de otro mes (F17)
    otros = eq["validaciones_otro_periodo"]
    val_otro, prom_otro = leer_validaciones(XLSX_OTRO, dias_otro, solo=set(otros))
    for cod in otros:
        assert cod in val_otro, f"{cod} no está en {os.path.basename(XLSX_OTRO)}"
        assert not any(v for (c, _), v in prom.items() if c == cod), f"{cod} sí tiene entradas en F10"
        val[cod] = val_otro[cod]
    prom.update(prom_otro)
    stops = g["stops"]

    # --- Estaciones de la red: las que están en el recorrido principal de algún servicio ---
    gtfs_ids = sorted({e for s in servicios.values() for e in s["principal"]}, key=int)
    fuera_de_red = sorted({e for r in sin_pareja for e in todos[r]["principal"]} - set(gtfs_ids), key=int)
    viajes_red = [v for t, v in g["recorridos"].items() if g["viajes"][t] in servicios]
    solo_parciales = sorted({e for v in viajes_red for e, *_ in v} - set(gtfs_ids), key=int)
    oficial = {}
    lejanas = []
    for gid in gtfs_ids:
        cod = eq["estacion_geojson"][gid]["codigo_destino"] if gid in eq["estacion_geojson"] else gid
        assert cod in gj, f"La estación {gid} ({stops[gid]['stop_name']}) no está en el GeoJSON ni en las equivalencias"
        lon, lat = gj[cod]["geometry"]["coordinates"]
        d = haversine_m(float(stops[gid]["stop_lat"]), float(stops[gid]["stop_lon"]), lat, lon)
        if gid in eq["estacion_geojson"]:
            assert d <= float(eq["estacion_geojson"][gid]["max_metros"]), (gid, d)
        if d > DISTANCIA_AVISO_M:
            lejanas.append((cod, stops[gid]["stop_name"].strip(), gj[cod]["properties"]["nom_est"], d))
        oficial[gid] = cod
    for stop_id, fila in eq["parada_gtfs"].items():  # comprobar las paradas huérfanas unidas a mano
        s, p = stops[stop_id], stops[fila["codigo_destino"]]
        d = haversine_m(float(s["stop_lat"]), float(s["stop_lon"]), float(p["stop_lat"]), float(p["stop_lon"]))
        assert d <= float(fila["max_metros"]), (stop_id, d)
    assert len(set(oficial.values())) == len(oficial), "Dos estaciones del GTFS quedaron con el mismo código oficial"

    # --- Validaciones -> estación (por código oficial o por equivalencia) ---
    codigos_de = collections.defaultdict(list)  # código oficial -> códigos de F10
    excluidos_val, duales = [], []
    for cod, info in sorted(val.items()):
        if zona_de_linea(info["linea"])[0] is None:  # su línea no es una "Zona X": rutas duales (vía mixta)
            duales.append((cod, info["nombre"], info["linea"]))
            continue
        if cod in eq["excluir_validaciones"]:
            excluidos_val.append(cod)
            continue
        if cod in eq["validaciones"]:
            destino = eq["validaciones"][cod]["codigo_destino"]
        elif cod in otros:
            destino = otros[cod]["codigo_destino"]
        else:
            destino = cod.lstrip("0")
        assert destino in oficial.values(), f"F10 {cod} ({info['nombre']}) no corresponde a ninguna estación de la red"
        codigos_de[destino].append(cod)
    for cod in eq["excluir_validaciones"]:
        assert cod in val, f"Exclusión de un código que no está en F10: {cod}"

    def por_hora(codigos, desde, hasta):
        return sum(v for (c, mi), v in prom.items() if c in codigos and desde <= mi < hasta) / ((hasta - desde) / 60)

    # --- Zonas y filas de estaciones ---
    filas_est = []
    for gid in gtfs_ids:
        cod = oficial[gid]
        cods = codigos_de.get(cod, [])
        assert cods, f"La estación {cod} ({stops[gid]['stop_name'].strip()}) no tiene validaciones"
        propio = cod.zfill(5)
        if propio in cods:
            linea = val[propio]["linea"]
        else:  # la línea del código con más entradas en el día
            linea = val[max(cods, key=lambda c: por_hora([c], 0, 1440))]["linea"]
        zona, nombre_linea = zona_de_linea(linea)
        assert zona, (cod, linea)
        assert zona not in zonas_fuera, f"La estación {cod} es de la zona {zona}, que está fuera del simulador (R5)"
        p = gj[cod]["properties"]
        lon, lat = gj[cod]["geometry"]["coordinates"]
        assert 4.45 < lat < 4.85 and -74.25 < lon < -74.0, cod
        notas = []
        if gid != cod:
            notas.append(f"En el GTFS es la estación {gid}")
        if [c for c in cods if c != propio]:
            notas.append("Suma las entradas de F10 de: " + ", ".join(
                f"{c} ({val[c]['nombre']})" for c in cods))
        de_otro_mes = [c for c in cods if c in otros]
        if de_otro_mes:
            notas.append(f"Entradas de F17 ({texto_dias(dias_otro)}): estaba cerrada en agosto (ver equivalencias)")
        filas_est.append({
            "codigo_oficial": cod, "gtfs_id": gid, "nombre": " ".join(stops[gid]["stop_name"].split()),
            "nombre_geojson": p["nom_est"], "latitud": f"{lat:.6f}", "longitud": f"{lon:.6f}",
            "zona": zona, "linea": nombre_linea, "es_portal": "si" if p["tipo_esta"] == 1 else "no",
            "codigos_validacion": ";".join(cods),
            "entradas_h_manana": round(por_hora(cods, *vent["manana"]), 1),
            "entradas_h_tarde": round(por_hora(cods, *vent["tarde"]), 1),
            "entradas_dia": round(por_hora(cods, 0, 1440) * 24, 1),
            "fuente_id": "F3;F7;F17" if de_otro_mes else "F3;F7;F10", "notas": "; ".join(notas),
        })
    filas_est.sort(key=lambda f: int(f["codigo_oficial"]))
    for i, f in enumerate(filas_est):
        f["id"] = i
    id_de = {f["codigo_oficial"]: f["id"] for f in filas_est}
    nombre_de = {f["codigo_oficial"]: f["nombre"] for f in filas_est}
    columnas_est = ["id"] + [c for c in filas_est[0] if c != "id"]
    escribir_csv(os.path.join(RED, "estaciones_red.csv"), columnas_est, filas_est)

    # --- Servicios ---
    orden = sorted(servicios, key=lambda r: clave_orden_servicio(servicios[r]["codigo"], r))
    sid = {rid: i for i, rid in enumerate(orden)}
    por_codigo = collections.defaultdict(list)
    for rid in orden:
        por_codigo[servicios[rid]["codigo"]].append(rid)
    filas_srv, filas_tramos = [], []
    for rid in orden:
        s = servicios[rid]
        r = s["route"]
        paradas = [oficial[e] for e in s["principal"]]
        # Variante: hay otro registro con el mismo código, el mismo sentido (misma estación final) y más viajes
        variante = any(o != rid and servicios[o]["principal"][-1] == s["principal"][-1]
                       and servicios[o]["viajes_lv"] > s["viajes_lv"] for o in por_codigo[s["codigo"]])
        notas = []
        if s["patrones"] > 1:
            notas.append(f"{s['patrones']} recorridos distintos en día hábil; el principal tiene "
                         f"{s['viajes_principal']} de {s['viajes_lv']} viajes")
        hermanos = [o for o in por_codigo[s["codigo"]] if o != rid and servicios[o]["principal"] == s["principal"]]
        if hermanos:
            notas.append("Mismo recorrido que el registro " + ", ".join(hermanos) +
                         "; el GTFS los separa por franja horaria")
        # Color (R12): el de la letra de destino en la paleta; las rutas fáciles no llevan letra
        color = paleta["facil" if s["codigo"][0].isdigit() else s["codigo"][0]]
        fila = {
            "id": sid[rid], "codigo": s["codigo"], "route_id": rid, "nombre": r["route_long_name"].strip(),
            "color": color["color"], "color_texto": color["color_texto"],
            "tipo": "facil" if s["codigo"][0].isdigit() else "troncal",
            "zona_destino": "" if s["codigo"][0].isdigit() else s["codigo"][0],
            "variante": "si" if variante else "no",
            "num_paradas": len(paradas), "paradas": ";".join(paradas),
            "recorrido": " > ".join(nombre_de[c] for c in paradas),
            "viajes_lv": s["viajes_lv"], "viajes_recorrido_principal": s["viajes_principal"],
        }
        for esc, (x, y) in vent.items():
            n = s["salidas"][esc]
            fila["salidas_" + esc] = n
            fila["intervalo_s_" + esc] = entero((y - x) * 60 / n) if n else ""
            pareja = parejas[esc].get(rid)
            fila["pareja_" + esc] = sid[pareja] if pareja else ""
        fila["fuente_id"] = "F7;F19"
        fila["notas"] = "; ".join(notas)
        filas_srv.append(fila)

        for t in s["tramos"]:
            notas_t = []
            for esc in vent:
                if s["salidas"][esc] and t[esc] is None:
                    notas_t.append(f"Sin viajes de este tramo en la ventana {esc}: se usa la mediana L-V")
            filas_tramos.append({
                "servicio_id": sid[rid], "codigo_servicio": s["codigo"], "posicion": t["posicion"],
                "desde_codigo": oficial[t["desde"]], "hasta_codigo": oficial[t["hasta"]],
                "desde": nombre_de[oficial[t["desde"]]], "hasta": nombre_de[oficial[t["hasta"]]],
                "segundos_lv": t["lv"],
                **{"segundos_" + esc: (t[esc] if t[esc] is not None else (t["lv"] if s["salidas"][esc] else ""))
                   for esc in vent},
                "metros": t["metros"], "n_lv": t["n_lv"], **{"n_" + esc: t["n_" + esc] for esc in vent},
                "fuente_id": "F7", "notas": "; ".join(notas_t),
            })
    escribir_csv(os.path.join(RED, "servicios_red.csv"), list(filas_srv[0]), filas_srv)
    escribir_csv(os.path.join(RED, "tramos_red.csv"), list(filas_tramos[0]), filas_tramos)

    filas_ciclos = []
    for esc, lista in ciclos.items():
        for i, c in enumerate(lista):
            filas_ciclos.append({
                "escenario": esc, "ciclo": i, "servicios": ";".join(str(sid[r]) for r in c["miembros"]),
                "codigos": ";".join(servicios[r]["codigo"] for r in c["miembros"]),
                "flota_base": c["flota"], "flota_por_servicio": ";".join(map(str, c["reparto"])),
                "minuto_maximo": f"{c['minuto'] // 60:02d}:{c['minuto'] % 60:02d}",
                "fuente_id": "F7",
            })
    escribir_csv(os.path.join(RED, "ciclos_red.csv"), list(filas_ciclos[0]), filas_ciclos)

    quitados = {"sin_pareja": [(todos[r]["codigo"], r) for r in sin_pareja],
                "estaciones": [stops[e]["stop_name"].strip() for e in fuera_de_red]}
    escribir_diagnostico(g, servicios, sid, ciclos, filas_est, filas_srv, filas_tramos, val, prom,
                         (dias, dias_otro), codigos_de, excluidos_val, duales, lejanas, eq, vent, P,
                         solo_parciales, quitados)
    print("Listo: red/ con", len(filas_est), "estaciones,", len(filas_srv), "servicios,",
          len(filas_tramos), "tramos y", len(filas_ciclos), "ciclos")


# --------------------------------------------------------------------------------------------
# 6. Diagnóstico para el equipo
# --------------------------------------------------------------------------------------------

def fuertemente_conexo(nodos, aristas):
    """Recorrido en ambos sentidos desde un nodo (aquí basta Python plano: es un script de datos)."""
    ady, inv = collections.defaultdict(set), collections.defaultdict(set)
    for a, b in aristas:
        ady[a].add(b)
        inv[b].add(a)

    def alcanzables(origen, grafo):
        vistos, pila = {origen}, [origen]
        while pila:
            u = pila.pop()
            for v in grafo[u]:
                if v not in vistos:
                    vistos.add(v)
                    pila.append(v)
        return vistos

    raiz = min(nodos)
    ida, vuelta = alcanzables(raiz, ady), alcanzables(raiz, inv)
    return sorted(set(nodos) - ida), sorted(set(nodos) - vuelta)


def hhmm(minuto):
    """330 -> '05:30'"""
    return f"{minuto // 60:02d}:{minuto % 60:02d}"


def escribir_diagnostico(g, servicios, sid, ciclos, filas_est, filas_srv, filas_tramos, val, prom, dias_ambos,
                         codigos_de, excluidos_val, duales, lejanas, eq, vent, P, solo_parciales, quitados):
    dias, dias_otro = dias_ambos
    nombre = {f["codigo_oficial"]: f["nombre"] for f in filas_est}
    oficial_de_gtfs = {f["gtfs_id"]: f["codigo_oficial"] for f in filas_est}
    otros = eq["validaciones_otro_periodo"]
    con_otro_mes = [f["nombre"] for f in filas_est if any(c in otros for c in f["codigos_validacion"].split(";"))]
    capacidad = int(P["capacidad_bus"]["valor"])
    factor = float(P["factor_correccion_demanda"]["valor"])
    L = []
    w = L.append
    w("# Diagnóstico de la red troncal (lo genera `scripts/paso6_red.py`; no se edita a mano)\n")
    w(f"Feed GTFS: versión {g['feed'].get('feed_version', '?')}, vigencia {g['feed'].get('feed_start_date', '?')} a "
      f"{g['feed'].get('feed_end_date', '?')}. Validaciones: {texto_dias(dias)} (F10); "
      f"{', '.join(con_otro_mes)}: {texto_dias(dias_otro)} (F17). Franjas de la red: "
      + ", ".join(f"{esc} {hhmm(x)}–{hhmm(y)}" for esc, (x, y) in vent.items()) + ".\n")

    w("## 1. Resumen\n")
    n_aristas = len({(a, b) for s in servicios.values() for a, b in zip(s["principal"], s["principal"][1:])})
    vert_srv = sum(len(s["principal"]) for s in servicios.values())
    codigos = {s["codigo"] for s in servicios.values()}
    w("| Dato | Valor |\n|---|---|")
    w(f"| Servicios (registros troncales del GTFS con pareja de vuelta, sin los 110–117) | {len(servicios)} "
      f"({len(codigos)} códigos) |")
    w(f"| Registros excluidos por decisión del equipo (110–117) | {len(g['excluidos'])}: "
      + ", ".join(c for c, _ in g["excluidos"]) + " |")
    w(f"| Registros quitados por no tener pareja de vuelta en ningún escenario (R4) | {len(quitados['sin_pareja'])}: "
      + ", ".join(f"{c} ({rid})" for c, rid in quitados["sin_pareja"]) + " |")
    w("| Estaciones que salen de la red al quitarlos | " + (", ".join(quitados["estaciones"]) or "ninguna") + " |")
    w(f"| Estaciones de la red | {len(filas_est)} ({sum(f['es_portal'] == 'si' for f in filas_est)} portales según F3) |")
    w(f"| Conexiones dirigidas entre estaciones (grafo físico, recorridos principales) | {n_aristas} |")
    w(f"| Vértices (estación, servicio) del grafo de servicios | {vert_srv} |")
    for esc in vent:
        act = sum(1 for s in servicios.values() if s["salidas"][esc])
        flota = sum(c["flota"] for c in ciclos[esc])
        ent = sum(f["entradas_h_" + esc] for f in filas_est)
        w(f"| Escenario {esc}: servicios activos / flota base total / entradas por hora | {act} / {flota} / {ent:,.0f} |")
    w("")

    w("## 2. Conectividad (¿se puede ir de cualquier estación a cualquier otra?)\n")
    for nombre_caso, filtro in [("día hábil, todos los servicios", lambda s: True)] + [
            (f"escenario {esc}, solo servicios activos", (lambda e: lambda s: s["salidas"][e] > 0)(esc)) for esc in vent]:
        sel = [s for s in servicios.values() if filtro(s)]
        aristas = {(a, b) for s in sel for a, b in zip(s["principal"], s["principal"][1:])}
        nodos = {e for s in sel for e in s["principal"]}
        sin_ida, sin_vuelta = fuertemente_conexo(nodos, aristas)
        faltan = len(set(oficial_de_gtfs) - nodos)
        if not sin_ida and not sin_vuelta:
            w(f"- **{nombre_caso}:** fuertemente conexa ({len(nodos)} estaciones"
              + (f"; {faltan} estaciones sin servicio activo" if faltan else "") + ").")
        else:
            w(f"- **{nombre_caso}: NO es fuertemente conexa.** No se alcanzan desde la primera estación: "
              + ", ".join(nombre[oficial_de_gtfs[x]] for x in sin_ida)
              + ". No llegan a ella: " + ", ".join(nombre[oficial_de_gtfs[x]] for x in sin_vuelta) + ".")
    w("")

    w("## 3. Cruce de estaciones (GTFS ↔ GeoJSON ↔ validaciones)\n")
    w("Los casos especiales están en `equivalencias_estaciones.csv`, con su justificación. Resumen:\n")
    for tipo, titulo in (("parada_gtfs", "Paradas del GTFS unidas a una estación"),
                         ("estacion_geojson", "Estaciones con otro código en el GeoJSON"),
                         ("validaciones", "Códigos de validación sumados a una estación"),
                         ("excluir_validaciones", "Códigos de validación excluidos"),
                         ("validaciones_otro_periodo", "Estaciones con validaciones de otro mes (F17)")):
        filas = eq[tipo]
        w(f"- **{titulo}** ({len(filas)}): " + "; ".join(
            f"{f['codigo_origen']} {f['nombre_origen']}" + (f" → {f['codigo_destino']} {f['nombre_destino']}"
                                                            if f["codigo_destino"] else "")
            for f in filas.values()) + ".")
    w(f"- **Estaciones que solo tocan viajes parciales** ({len(solo_parciales)}): "
      + (", ".join(f"{e} {g['stops'][e]['stop_name'].strip()}" for e in solo_parciales) or "ninguna")
      + ". No entran a la red porque ningún recorrido principal para en ellas.")
    w(f"- **Paradas de rutas duales en F10** ({len(duales)} códigos, líneas \"(10xxx)\"): no son estaciones "
      "troncales; no se usan.")
    w("")
    w("Entradas de los códigos excluidos (promedio por hora en los días de la demanda):\n")
    w("| Código | Nombre en F10 | Línea | Mañana | Tarde |\n|---|---|---|---|---|")
    for cod in excluidos_val:
        info = val[cod]
        ph = [sum(v for (c, mi), v in prom.items() if c == cod and x <= mi < y) / ((y - x) / 60) for x, y in vent.values()]
        w(f"| {cod} | {info['nombre']} | {info['linea']} | {ph[0]:.0f} | {ph[1]:.0f} |")
    w("")
    w(f"Estaciones donde la coordenada del GeoJSON (la que se usa) y la del GTFS difieren más de "
      f"{DISTANCIA_AVISO_M} m. En las temporales de la Caracas el GeoJSON (editado en noviembre de 2026) ya "
      "ubica la estación temporal:\n")
    w("| Código | Nombre GTFS | Nombre GeoJSON | Diferencia |\n|---|---|---|---|")
    for cod, n1, n2, d in sorted(lejanas):
        w(f"| {cod} | {n1} | {n2} | {d:.0f} m |")
    w("")

    w("## 4. Servicios\n")
    for esc in vent:
        inactivos = [f["codigo"] + f" ({f['route_id']})" for f in filas_srv if not f["salidas_" + esc]]
        w(f"- **{esc}:** {len(inactivos)} servicios sin salidas en la franja: {', '.join(inactivos) or 'ninguno'}. "
          "Todos los activos corren con su pareja de vuelta (R4).")
    varios = [f for f in filas_srv if "recorridos distintos" in f["notas"]]
    w(f"- {len(varios)} servicios tienen viajes parciales además del recorrido principal (ver `notas` de "
      "`servicios_red.csv`). Cuentan en la frecuencia y en la flota.")
    colores_gtfs = collections.Counter("#" + s["route"]["route_color"].upper() for s in servicios.values())
    colores = collections.Counter(f["color"] for f in filas_srv)
    w(f"- `route_color` del GTFS: {dict(colores_gtfs)}. No distingue servicios, así que el color sale de la paleta "
      f"del equipo por letra de destino (`paleta_colores.csv`, R12). Servicios por color: {dict(colores)}.")
    respaldo = [t for t in filas_tramos if t["notas"]]
    w(f"- Tramos de servicios activos sin viajes propios en la franja (se usó la mediana L-V): {len(respaldo)}.")
    w("")

    w("## 5. Oferta y demanda (coherencia de la flota, R11)\n")
    w(f"Las salidas y la flota son las programadas en el GTFS: no se escalan. La demanda sí se corrige por "
      f"evasión (× {factor}). Plazas por hora = salidas por hora × {capacidad} (capacidad del bus).\n")
    w("| Escenario | Salidas/h | Plazas/h | Entradas/h | Pasajeros/h (con evasión) | Plazas por pasajero |\n"
      "|---|---|---|---|---|---|")
    for esc, (x, y) in vent.items():
        horas = (y - x) / 60
        plazas = sum(s["salidas"][esc] for s in servicios.values()) / horas * capacidad
        ent = sum(f["entradas_h_" + esc] for f in filas_est)
        w(f"| {esc} | {plazas / capacidad:,.0f} | {plazas:,.0f} | {ent:,.0f} | {ent * factor:,.0f} | "
          f"{plazas / (ent * factor):.2f} |")
    w("")
    w("Cada pasajero ocupa su puesto solo en una parte del recorrido, así que en el total alcanzan las plazas. La "
      "presión está donde se suben muchos y salen pocos buses. Estaciones con más pasajeros por plaza que sale de "
      "ellas (cota optimista: cuenta todas las plazas de los buses que paran ahí, aunque lleguen llenos):\n")
    w("| Escenario | Estación | Pasajeros/h | Plazas/h que salen | Pasajeros por plaza |\n|---|---|---|---|---|")
    for esc, (x, y) in vent.items():
        horas = (y - x) / 60
        sale = collections.Counter()
        for s in servicios.values():
            for e in s["principal"][:-1]:  # en la última parada el bus no recoge
                sale[oficial_de_gtfs[e]] += s["salidas"][esc] / horas * capacidad
        presion = sorted((f for f in filas_est if sale[f["codigo_oficial"]]),
                         key=lambda f: -f["entradas_h_" + esc] * factor / sale[f["codigo_oficial"]])[:5]
        for f in presion:
            pas, pl = f["entradas_h_" + esc] * factor, sale[f["codigo_oficial"]]
            w(f"| {esc} | {f['nombre']} | {pas:,.0f} | {pl:,.0f} | {pas / pl:.2f} |")
    w("")

    w("## 6. Franjas pico de toda la red (para revisar `parametros_red.csv`)\n")
    codigos_red = {c for cods in codigos_de.values() for c in cods if c not in otros}  # solo F10 (un mismo periodo)
    por_15 = collections.defaultdict(float)
    for (c, mi), v in prom.items():
        if c in codigos_red:
            por_15[mi] += v
    for esc, (x, y), (a, b) in (("manana", vent["manana"], (240, 600)), ("tarde", vent["tarde"], (840, 1260))):
        actual = sum(por_15[m] for m in range(x, y, 15))
        mejor = max(range(a, b - 180 + 15, 15), key=lambda m0: (sum(por_15[m] for m in range(m0, m0 + 180, 15)), -m0))
        valor = sum(por_15[m] for m in range(mejor, mejor + 180, 15))
        w(f"- **{esc}:** franja usada {hhmm(x)}–{hhmm(y)} = {actual / 3:,.0f} entradas/h. Las 3 horas con más "
          f"entradas de la red son {hhmm(mejor)}–{hhmm(mejor + 180)} = {valor / 3:,.0f} entradas/h "
          f"({actual / valor:.1%} del máximo).")
    w("")
    w(f"Entradas por hora de toda la red (promedio de {texto_dias(dias)}, sin corregir por evasión):\n")
    w("| Hora | Entradas | Hora | Entradas |\n|---|---|---|---|")
    horas = list(range(4, 23))
    mitad = (len(horas) + 1) // 2
    for h1, h2 in zip(horas[:mitad], horas[mitad:] + [None]):
        c1 = sum(por_15[h1 * 60 + q] for q in (0, 15, 30, 45))
        c2 = f"{h2:02d}:00 | {sum(por_15[h2 * 60 + q] for q in (0, 15, 30, 45)):,.0f}" if h2 is not None else " | "
        w(f"| {h1:02d}:00 | {c1:,.0f} | {c2} |")
    w("")

    w("## 7. Comparación con la Fase 2 (FB28)\n")
    iguales = [esc for esc, (x, y) in vent.items() if P["ventana_escenario_" + esc]["valor"] == f"{hhmm(x)}-{hhmm(y)}"]
    w(f"La comprueba `generar_red_json.py` contra `datos/ruta_fb28.json` (recorrido, tiempos, flota y coordenadas) "
      f"en los escenarios con la misma franja que la Fase 2 ({', '.join(iguales)}), y se detiene si no coincide. "
      "Diferencias de entradas por hora con `demanda.csv` en esos escenarios (vienen de los días de la demanda, R7: "
      "la Fase 2 promedia todos los días hábiles de agosto):\n")
    demanda = {(int(d["orden"]), d["franja_inicio"]): float(d["valor"]) for d in leer_csv("demanda.csv")}
    from comun import NODO_A_ORDEN  # cod_nodo -> orden en estaciones.csv
    w("| Estación | Escenario | Fase 2 | Red | Diferencia |\n|---|---|---|---|---|")
    hay = False
    for f in filas_est:
        o = NODO_A_ORDEN.get(int(f["codigo_oficial"]))
        if not o:
            continue
        for esc in iguales:
            antes, ahora = demanda[(o, hhmm(vent[esc][0]))], f["entradas_h_" + esc]
            if abs(antes - ahora) > 0.05:
                hay = True
                w(f"| {f['nombre']} | {esc} | {antes} | {ahora} | {ahora - antes:+.1f} |")
    if not hay:
        w("| (ninguna) | | | | |")
    w("")
    with open(os.path.join(os.path.dirname(CRUDOS), RED, "diagnostico_red.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L))


if __name__ == "__main__":
    main()
