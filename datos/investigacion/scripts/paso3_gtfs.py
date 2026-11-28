"""
Paso 3: procesa el GTFS oficial (F7) y genera:
  - fuentes_crudas/gtfs_fb28_extracto/  (solo los viajes del B28 y el F28)
  - tramos.csv                          (tiempos y distancias por tramo, L-V y por escenario)
  - participacion_gtfs.csv              (fracción de salidas del FB28 en cada estación y ventana; la usa el paso 4)
  - parametros.csv                      (actualiza: flota base y su reparto por sentido, tope, intervalo, velocidad)

Entrada: fuentes_crudas/GTFS_20261013.zip (no se descomprime; stop_times.txt se lee en flujo).
Las ventanas de los escenarios salen de parametros.csv (ventana_escenario_manana / _tarde).

Definiciones (para la sustentación):
  - Día hábil = service_id cuyo calendar.txt marca martes = 1. Para el FB28 es el service_id 1 (L-V).
  - Tiempo de un tramo = llegada a la parada siguiente - salida de la parada actual (incluye la
    detención, porque en este GTFS llegada = salida).
  - Franja de un tramo = la de la hora de salida desde su primera parada.
  - Flota base = máximo, minuto a minuto dentro de la ventana, de viajes del FB28 en curso
    (salida del primer paradero <= t < llegada al último). No cuenta el tiempo de espera en los
    portales (en F7 la mediana es de 0 a 1,5 min) porque los viajes no traen un id de bus propio
    del FB28.
"""

import collections
import csv
import io
import os
import zipfile

from comun import (CRUDOS, NODO_A_ORDEN, ROUTE_B28, ROUTE_F28, entero, escribir_csv, fijar_parametro,
                   guardar_parametros, haversine_m, leer_csv, leer_parametros, mediana, ventanas)

ZIP = os.path.join(CRUDOS, "GTFS_20261013.zip")
EXTRACTO = os.path.join(CRUDOS, "gtfs_fb28_extracto")
ESTACION_INTERVALO = 12002  # CDS Carrera 32: mitad de la ruta, para contar buses por hora


def seg(hhmmss):
    h, m, s = map(int, hhmmss.split(":"))
    return h * 3600 + m * 60 + s


def leer_tabla(z, nombre):
    with z.open(nombre) as f:
        return list(csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")))


def main():
    vent = ventanas()
    z = zipfile.ZipFile(ZIP)
    stops = {s["stop_id"]: s for s in leer_tabla(z, "stops.txt")}
    routes = {r["route_id"]: r for r in leer_tabla(z, "routes.txt")}
    calendar = {c["service_id"]: c for c in leer_tabla(z, "calendar.txt")}
    trips = leer_tabla(z, "trips.txt")
    habiles = {s for s, c in calendar.items() if c["tuesday"] == "1"}
    hijo = {sid: NODO_A_ORDEN[int(s["parent_station"])] for sid, s in stops.items()
            if s["parent_station"] and int(s["parent_station"]) in NODO_A_ORDEN}

    viaje_fb = {t["trip_id"]: t for t in trips if t["route_id"] in (ROUTE_B28, ROUTE_F28)}
    # Troncales (agency 1) y duales (agency 6) en día hábil: el denominador de la participación.
    viaje_tr = {t["trip_id"]: t["route_id"] for t in trips
                if t["service_id"] in habiles and routes[t["route_id"]]["agency_id"] in ("1", "6")}

    # --- Lectura en flujo de stop_times.txt (567 MB) ---
    filas_fb = []
    pasos_tr = collections.defaultdict(list)   # trip -> [(seq, orden_estacion, minuto)]
    maxseq = {}
    with z.open("stop_times.txt") as f:
        lector = csv.reader(io.TextIOWrapper(f, encoding="utf-8-sig"))
        cab = next(lector)
        i_trip, i_arr, i_dep, i_stop, i_seq = (cab.index(c) for c in
                                                ("trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"))
        for r in lector:
            t = r[i_trip]
            if t in viaje_fb:
                filas_fb.append(r)
            if t in viaje_tr:
                q = int(r[i_seq])
                if q > maxseq.get(t, 0):
                    maxseq[t] = q
                if r[i_stop] in hijo:
                    pasos_tr[t].append((q, hijo[r[i_stop]], seg(r[i_dep]) // 60))

    # --- Extracto del FB28 ---
    os.makedirs(EXTRACTO, exist_ok=True)
    with open(os.path.join(EXTRACTO, "stop_times.txt"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(cab); w.writerows(filas_fb)
    escribir_tabla(os.path.join(EXTRACTO, "trips.txt"), list(viaje_fb.values()))
    usados = {r[i_stop] for r in filas_fb}
    padres = {stops[s]["parent_station"] for s in usados}
    escribir_tabla(os.path.join(EXTRACTO, "stops.txt"), [s for sid, s in stops.items() if sid in usados or sid in padres])
    escribir_tabla(os.path.join(EXTRACTO, "routes.txt"), [routes[ROUTE_B28], routes[ROUTE_F28]])
    for extra in ("feed_info.txt", "calendar.txt"):
        escribir_tabla(os.path.join(EXTRACTO, extra), leer_tabla(z, extra))

    # --- Viajes del FB28 ordenados ---
    por_viaje = collections.defaultdict(list)
    for r in filas_fb:
        por_viaje[r[i_trip]].append(r)
    viajes = []  # (sentido, service_id, [(orden, salida_s, llegada_s, dist_m, stop_id)])
    for t, l in por_viaje.items():
        l.sort(key=lambda r: int(r[i_seq]))
        sentido = "B" if viaje_fb[t]["route_id"] == ROUTE_B28 else "F"
        i_dist = cab.index("shape_dist_traveled")
        viajes.append((sentido, viaje_fb[t]["service_id"],
                       [(hijo[r[i_stop]], seg(r[i_dep]), seg(r[i_arr]), float(r[i_dist]), r[i_stop]) for r in l]))

    # --- Tramos ---
    estaciones = {int(e["orden"]): e for e in leer_csv("estaciones.csv")}
    datos = collections.defaultdict(lambda: collections.defaultdict(list))
    dist = {}
    plataformas = {}
    for sentido, srv, l in viajes:
        for a, b in zip(l, l[1:]):
            k = (sentido, a[0], b[0])
            s = b[2] - a[1]
            m_salida = a[1] // 60
            dist.setdefault(k, set()).add(entero(b[3] - a[3]))
            plataformas[k] = (a[4], b[4])
            if srv == "1":
                datos[k]["lv"].append(s)
                for esc, (x, y) in vent.items():
                    if x <= m_salida < y:
                        datos[k][esc].append(s)
            elif srv == "2":
                datos[k]["sab"].append(s)
    claves = [("B", i, i + 1) for i in range(1, 13)] + [("F", i, i - 1) for i in range(13, 1, -1)]
    filas_tramos, total = [], collections.Counter()
    for k in claves:
        d = datos[k]
        assert len(dist[k]) == 1, k
        dm = dist[k].pop()
        med = entero(mediana(d["lv"]))
        total[k[0] + "_s"] += med
        total[k[0] + "_m"] += dm
        ea, eb = estaciones[k[1]], estaciones[k[2]]
        recta_centros = haversine_m(float(ea["latitud"]), float(ea["longitud"]), float(eb["latitud"]), float(eb["longitud"]))
        pa, pb = (stops[p] for p in plataformas[k])
        recta_vagones = haversine_m(float(pa["stop_lat"]), float(pa["stop_lon"]), float(pb["stop_lat"]), float(pb["stop_lon"]))
        notas = (f"Mediana lunes-viernes (n={len(d['lv'])} viajes; mín {min(d['lv'])} s, máx {max(d['lv'])} s). "
                 f"Sábado: {entero(mediana(d['sab']))} s. Tiempo programado (incluye la detención; en F7 llegada = salida); "
                 f"F7 marca timepoint=0 (horario aproximado). Velocidad implícita {dm / med:.2f} m/s: casi igual en todo el "
                 f"sentido, porque F7 reparte el tiempo total del viaje según la distancia. "
                 f"Distancia = diferencia de shape_dist_traveled (por la vía, entre los vagones donde para el bus: "
                 f"{pa['stop_code']} -> {pb['stop_code']})")
        if dm < recta_centros:
            notas += (f". La distancia por la vía ({dm} m) es menor que la línea recta entre los centros de las "
                      f"estaciones ({recta_centros:.0f} m) porque F7 mide entre vagones, no entre centros; la recta "
                      f"entre esos vagones es {recta_vagones:.0f} m")
        filas_tramos.append({
            "sentido": k[0], "desde_orden": k[1], "hasta_orden": k[2], "segundos": med,
            "segundos_pico_am": entero(mediana(d["manana"])), "segundos_pico_pm": entero(mediana(d["tarde"])),
            "distancia_metros": dm, "metodo": "oficial", "fuente_id": "F7", "notas": notas})
    escribir_csv("tramos.csv", list(filas_tramos[0]), filas_tramos)

    # --- Flota base por escenario (conteo instantáneo, minuto a minuto) ---
    intervalos = [(s, l[0][1], l[-1][2]) for s, srv, l in viajes if srv == "1"]
    flota = {}
    for esc, (x, y) in vent.items():
        mejor = None
        for m in range(x, y):
            t = m * 60
            c = collections.Counter(s for s, ini, fin in intervalos if ini <= t < fin)
            if mejor is None or sum(c.values()) > mejor[0]:
                mejor = (sum(c.values()), m, c)
        flota[esc] = mejor

    # --- Buses por hora en CDS Carrera 32 (L-V) ---
    orden_cds = NODO_A_ORDEN[ESTACION_INTERVALO]
    por_hora = collections.defaultdict(collections.Counter)
    for s, srv, l in viajes:
        if srv == "1":
            for o, salida, llegada, _, _ in l:
                if o == orden_cds:
                    por_hora[s][llegada // 3600] += 1
    valle = {s: sum(por_hora[s][h] for h in range(10, 16)) / 6 for s in "BF"}
    intervalo_valle = 60 / ((valle["B"] + valle["F"]) / 2)

    # --- Participación del FB28 en las salidas de cada estación (para el paso 4) ---
    salidas = collections.defaultdict(collections.Counter)
    for t, l in pasos_tr.items():
        rid = viaje_tr[t]
        for q, o, m in l:
            if q == maxseq[t]:
                continue  # parada final: nadie sube
            for esc, (x, y) in vent.items():
                if x <= m < y:
                    tag = "B28" if rid == ROUTE_B28 else ("F28" if rid == ROUTE_F28 else "otra")
                    salidas[(o, esc)][tag] += 1
                    salidas[(o, esc)]["total"] += 1
    filas_part = []
    for o in range(1, 14):
        for esc in vent:
            c = salidas[(o, esc)]
            filas_part.append({"orden": o, "escenario": esc, "salidas_total": c["total"],
                               "salidas_B28": c["B28"], "salidas_F28": c["F28"]})
    escribir_csv("participacion_gtfs.csv", list(filas_part[0]), filas_part)

    # --- parametros.csv ---
    filas_p, P = leer_parametros()
    reserva = int(P["reserva_emergencia"]["valor"])
    vel = {s: total[s + "_m"] / 1000 / (total[s + "_s"] / 3600) for s in "BF"}
    fijar_parametro(filas_p, "velocidad_comercial", f"{vel['B']:.1f}", "km/h", "F7",
                    f"Calculado (paso3_gtfs.py): distancia total / suma de las medianas L-V. B28: {total['B_m']/1000:.1f} km "
                    f"en {total['B_s']/60:.1f} min = {vel['B']:.1f} km/h. F28: {total['F_m']/1000:.1f} km en "
                    f"{total['F_s']/60:.1f} min = {vel['F']:.1f} km/h. No se usa en el modelo (tramos.csv trae segundos)")
    fijar_parametro(filas_p, "intervalo_de_paso", f"{intervalo_valle:.1f}", "minutos", "F7",
                    f"Calculado (paso3_gtfs.py): buses por hora que pasan por CDS Carrera 32, L-V de 10:00 a 16:00 "
                    f"(B28 {valle['B']:.1f}/h, F28 {valle['F']:.1f}/h). Picos: B28 {max(por_hora['B'].values())}/h, "
                    f"F28 {max(por_hora['F'].values())}/h. Dato de contexto")
    anterior = "intervalo_de_paso"
    for esc, sufijo in (("manana", "pico_am"), ("tarde", "pico_pm")):
        tot, m, c = flota[esc]
        hora = f"{m // 60:02d}:{m % 60:02d}"
        fijar_parametro(filas_p, "buses_en_servicio_" + sufijo, tot, "buses", "F7",
                        f"Calculado (paso3_gtfs.py): máximo de viajes del FB28 en curso al mismo tiempo, minuto a minuto, "
                        f"L-V, ventana {P['ventana_escenario_' + esc]['valor']} (se alcanza a las {hora}). "
                        f"Flota base del escenario {esc}", despues_de=anterior)
        anterior = "buses_en_servicio_" + sufijo
        for s in "BF":
            nombre = f"buses_{sufijo}_{s}"
            fijar_parametro(filas_p, nombre, c[s], "buses", "F7",
                            f"Calculado (paso3_gtfs.py): parte de buses_en_servicio_{sufijo} que va en sentido {s} a las {hora}",
                            despues_de=anterior)
            anterior = nombre
        fijar_parametro(filas_p, "tope_flota_" + esc, tot + reserva, "buses", "supuesto",
                        f"Decisión del equipo (S4): flota base ({tot}) + reserva_emergencia ({reserva}). "
                        f"Lo recalcula paso3_gtfs.py")
    guardar_parametros(filas_p)

    print("tramos.csv: 24 tramos; B28", total["B_m"], "m /", total["B_s"], "s; F28", total["F_m"], "m /", total["F_s"], "s")
    for esc, (tot, m, c) in flota.items():
        print(f"flota {esc}: {tot} ({dict(c)}) a las {m // 60:02d}:{m % 60:02d}; tope {tot + reserva}")
    print(f"intervalo valle {intervalo_valle:.1f} min; participacion_gtfs.csv: {len(filas_part)} filas")


def escribir_tabla(path, filas):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)


if __name__ == "__main__":
    main()
