"""
Genera datos/ruta_fb28.json a partir de los CSV de datos/investigacion/.

Uso (desde la raíz del repositorio):
    python datos/investigacion/generar_ruta_json.py
Para recalcular también los CSV desde los datos crudos:
    python datos/investigacion/scripts/regenerar_todo.py

Solo usa la biblioteca estándar de Python. Si cambia un CSV, basta con volver a correrlo.

Estructura del anillo (contexto_fase2.md §3.3.1):
    posición 0 .. N-1   -> andenes del B28 (Portal Américas salida ... Portal Norte llegada)
    posición N .. 2N-1  -> andenes del F28 (Portal Norte salida ... Portal Américas llegada)
El tramo i va del andén i al andén (i + 1) % 2N. Los tramos N-1 -> N y 2N-1 -> 0 son el retorno
del bus dentro de cada portal (supuesto del modelo: SEGUNDOS_RETORNO_PORTAL).
"""

import csv
import json
import os
from datetime import date

# Carpetas: este script vive en datos/investigacion/ y escribe en datos/.
AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(os.path.dirname(AQUI), "ruta_fb28.json")

NUMERO_RUTA = "28"
SEGUNDOS_RETORNO_PORTAL = 60  # "minuto extra en el portal" (supuesto, §3.3.1); en F7 la mediana es de 0 a 1,5 min

ESCENARIOS = {
    # nombre: (columna de tramos.csv, sufijo de la flota en parametros.csv)
    # La ventana, la hora de inicio, la flota y su reparto por sentido se leen de parametros.csv.
    "manana": ("segundos_pico_am", "pico_am"),
    "tarde": ("segundos_pico_pm", "pico_pm"),
}

LICENCIA = ("Deriva de F10 (validaciones de TransMilenio, CC BY-SA 4.0): este archivo se distribuye bajo "
            "CC BY-SA 4.0, citando a TRANSMILENIO S.A. como fuente. Ver datos/README.md")


def leer_csv(nombre):
    with open(os.path.join(AQUI, nombre), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main():
    estaciones = leer_csv("estaciones.csv")
    tramos = leer_csv("tramos.csv")
    tasas = leer_csv("tasas_escenarios.csv")
    parametros = {p["parametro"]: p for p in leer_csv("parametros.csv")}

    n = len(estaciones)
    por_orden = {int(e["orden"]): e for e in estaciones}

    # 1) Andenes del anillo: B en orden 1..N, luego F en orden N..1.
    secuencia = [("B", o) for o in range(1, n + 1)] + [("F", o) for o in range(n, 0, -1)]
    andenes = []
    for i, (sentido, orden) in enumerate(secuencia):
        e = por_orden[orden]
        es_portal = orden in (1, n)
        if not es_portal:
            tipo = "intermedio"
        elif (sentido == "B" and orden == n) or (sentido == "F" and orden == 1):
            tipo = "llegada_portal"  # fin del sentido: solo se baja gente (S12)
        else:
            tipo = "salida_portal"   # inicio del sentido: solo sube gente
        andenes.append({
            "id": i,
            "orden_estacion": orden,
            "nombre": e["nombre_oficial"],
            "codigo": e["codigo_oficial"],
            "sentido": sentido,
            "servicio": sentido + NUMERO_RUTA,
            "lat": float(e["latitud"]),
            "lon": float(e["longitud"]),
            "es_portal": es_portal,
            "tipo": tipo,
        })

    # 2) Tramos por escenario, alineados con las posiciones del anillo.
    idx_tramo = {(t["sentido"], int(t["desde_orden"]), int(t["hasta_orden"])): t for t in tramos}

    def tramos_de(columna):
        lista = []
        for i in range(2 * n):
            a, b = andenes[i], andenes[(i + 1) % (2 * n)]
            if a["sentido"] != b["sentido"]:  # retorno dentro del portal
                lista.append({"desde": a["id"], "hasta": b["id"], "segundos": SEGUNDOS_RETORNO_PORTAL,
                              "distancia_metros": 0, "tipo": "retorno_portal"})
            else:
                t = idx_tramo[(a["sentido"], a["orden_estacion"], b["orden_estacion"])]
                lista.append({"desde": a["id"], "hasta": b["id"], "segundos": int(t[columna]),
                              "distancia_metros": int(t["distancia_metros"]), "tipo": "recorrido"})
        return lista

    # 3) Tasas por andén y escenario (pasajeros/hora, ya corregidas por evasión).
    idx_tasa = {(t["escenario"], t["sentido"], int(t["orden"])): t for t in tasas}

    escenarios = {}
    for nombre, (col_tramo, sufijo) in ESCENARIOS.items():
        tasas_andenes = []
        for a in andenes:
            t = idx_tasa[(nombre, a["sentido"], a["orden_estacion"])]
            tasa = float(t["tasa_pasajeros_h"])
            if a["tipo"] == "llegada_portal":
                tasa = 0.0  # S12
            tasas_andenes.append({"anden": a["id"], "pasajeros_por_hora": tasa,
                                  "sin_corregir_evasion": float(t["tasa_validaciones_h"])})
        flota_base = int(parametros["buses_en_servicio_" + sufijo]["valor"])
        por_sentido = {s: int(parametros[f"buses_{sufijo}_{s}"]["valor"]) for s in "BF"}
        escenarios[nombre] = {
            "hora_inicio": parametros["hora_inicio_escenario_" + nombre]["valor"],
            "ventana_datos": parametros["ventana_escenario_" + nombre]["valor"].split("-"),
            "tramos": tramos_de(col_tramo),
            "tasas_llegada": tasas_andenes,
            "flota_base": flota_base,
            "flota_base_por_sentido": por_sentido,
            "tope_flota": int(parametros["tope_flota_" + nombre]["valor"]),
        }

    ruta = {
        "ruta": NUMERO_RUTA,
        "nombre": "Portal Américas ↔ Portal Norte (B28 / F28)",
        "generado": date.today().isoformat(),
        "num_estaciones": n,
        "num_andenes": 2 * n,
        "andenes": andenes,
        "global": {
            "capacidad_bus": int(parametros["capacidad_bus"]["valor"]),
            "tipo_vehiculo": parametros["tipo_vehiculo"]["valor"],
            "probabilidad_prioritario": float(parametros["probabilidad_prioritario"]["valor"]),
            "reserva_emergencia": int(parametros["reserva_emergencia"]["valor"]),
            "indice_evasion": float(parametros["indice_evasion"]["valor"]),
            "factor_correccion_demanda": float(parametros["factor_correccion_demanda"]["valor"]),
            "segundos_retorno_portal": SEGUNDOS_RETORNO_PORTAL,
        },
        "escenarios": escenarios,
        "unidades": {"segundos": "s", "distancia_metros": "m", "pasajeros_por_hora": "pasajeros/h",
                     "lat_lon": "grados decimales WGS84"},
        "fuentes": "Ver datos/investigacion/fuentes.md (F1–F16). Supuestos: datos/investigacion/resumen_datos.md",
        "licencia": LICENCIA,
    }

    verificar(ruta)
    # newline="\n": el mismo archivo (fin de línea LF) en Windows, macOS y Linux
    with open(SALIDA, "w", encoding="utf-8", newline="\n") as f:
        json.dump(ruta, f, ensure_ascii=False, indent=2)
    print("Escrito:", SALIDA)


def verificar(ruta):
    """Comprobaciones básicas: si algo falla, el script se detiene y no escribe el JSON."""
    n2 = ruta["num_andenes"]
    andenes = ruta["andenes"]
    assert len(andenes) == n2 and [a["id"] for a in andenes] == list(range(n2))
    assert all(a["sentido"] == "B" for a in andenes[: n2 // 2]) and all(a["sentido"] == "F" for a in andenes[n2 // 2:])
    assert andenes[0]["tipo"] == "salida_portal" and andenes[n2 // 2 - 1]["tipo"] == "llegada_portal"
    assert andenes[n2 // 2]["tipo"] == "salida_portal" and andenes[-1]["tipo"] == "llegada_portal"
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
