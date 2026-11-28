"""
Funciones compartidas por los scripts de la investigación (solo biblioteca estándar).

Rutas: los scripts viven en datos/investigacion/scripts/ y trabajan sobre datos/investigacion/.
"""

import csv
import math
import os

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
INVESTIGACION = os.path.dirname(SCRIPTS)
CRUDOS = os.path.join(INVESTIGACION, "fuentes_crudas")

# Las 13 estaciones del FB28: cod_nodo (GTFS parent_station / buscador) -> orden en estaciones.csv
NODO_A_ORDEN = {5000: 1, 5002: 2, 5100: 3, 5103: 4, 12007: 5, 12002: 6, 7101: 7,
                2205: 8, 2204: 9, 2201: 10, 2104: 11, 2102: 12, 2000: 13}
ROUTE_B28, ROUTE_F28 = "12612", "12815"


def ruta(*partes):
    return os.path.join(INVESTIGACION, *partes)


def leer_csv(nombre):
    with open(ruta(nombre), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def escribir_csv(nombre, columnas, filas):
    with open(ruta(nombre), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columnas)
        w.writeheader()
        w.writerows(filas)


def leer_parametros():
    """Devuelve (lista ordenada de filas, dict parametro -> fila)."""
    filas = leer_csv("parametros.csv")
    return filas, {p["parametro"]: p for p in filas}


def guardar_parametros(filas):
    escribir_csv("parametros.csv", ["parametro", "valor", "unidad", "fuente_id", "notas"], filas)


def fijar_parametro(filas, nombre, valor, unidad, fuente, notas, despues_de=None):
    """Actualiza la fila `nombre` o la crea (después de `despues_de`, si se indica)."""
    for p in filas:
        if p["parametro"] == nombre:
            p.update(valor=str(valor), unidad=unidad, fuente_id=fuente, notas=notas)
            return
    nueva = {"parametro": nombre, "valor": str(valor), "unidad": unidad, "fuente_id": fuente, "notas": notas}
    pos = len(filas)
    if despues_de:
        for i, p in enumerate(filas):
            if p["parametro"] == despues_de:
                pos = i + 1
    filas.insert(pos, nueva)


def minutos(hhmm):
    h, m = hhmm.split(":")[:2]
    return int(h) * 60 + int(m)


def ventanas():
    """Ventanas de los escenarios desde parametros.csv: {'manana': (330, 510), 'tarde': (1020, 1200)}."""
    _, P = leer_parametros()
    out = {}
    for esc in ("manana", "tarde"):
        a, b = P["ventana_escenario_" + esc]["valor"].split("-")
        out[esc] = (minutos(a), minutos(b))
    return out


def haversine_m(lat1, lon1, lat2, lon2):
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    return 2 * R * math.asin(math.sqrt(math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2))


def mediana(xs):
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def entero(x):
    """Redondeo clásico (0,5 hacia arriba), para que el resultado no dependa del redondeo bancario."""
    return int(math.floor(x + 0.5))
