"""
Paso 4: demanda y tasas de llegada por andén y escenario.

Entradas:
  - fuentes_crudas/08_TM_Resumen_de_Validaciones_Troncales_al_31_de_Agosto_del_2026_Intervalo_15_Mint.xlsx (F10)
  - participacion_gtfs.csv (lo genera paso3_gtfs.py)
  - parametros.csv: ventanas de los escenarios e indice_evasion
Salidas:
  - demanda.csv           (dato oficial: entradas por hora y estación, promedio de días hábiles)
  - tasas_escenarios.csv  (lo que usa el simulador: pasajeros/hora por andén y escenario)

Requiere openpyxl (pip install openpyxl): el dato oficial viene en Excel.

Fórmula (escenarios.md §3):
  tasa = entradas/h de la estación en la ventana  x  salidas FB28 del sentido / salidas troncales y duales
         x  1 / (1 - indice_evasion)                                                   [S14, S15]
  Los andenes de llegada de los portales valen 0 (S12).
"""

import collections
import datetime
import os
import re

import openpyxl

from comun import CRUDOS, escribir_csv, fijar_parametro, guardar_parametros, leer_csv, leer_parametros, ventanas

XLSX = os.path.join(CRUDOS, "08_TM_Resumen_de_Validaciones_Troncales_al_31_de_Agosto_del_2026_Intervalo_15_Mint.xlsx")
NUM_EST = {"05000": 1, "05002": 2, "05100": 3, "05103": 4, "12007": 5, "12002": 6, "07101": 7,
           "02205": 8, "02204": 9, "02201": 10, "02104": 11, "02102": 12, "02000": 13}
FESTIVOS = {datetime.date(2026, 8, 7), datetime.date(2026, 8, 17)}


def main():
    vent = ventanas()
    _, P = leer_parametros()
    e = float(P["indice_evasion"]["valor"])
    factor = 1 / (1 - e)
    nombres = {int(x["orden"]): x["nombre_oficial"] for x in leer_csv("estaciones.csv")}

    # --- Leer el Excel: una fila por estación, acceso e intervalo de 15 min; una columna por día ---
    ws = openpyxl.load_workbook(XLSX, read_only=True)["Validaciones Tullave"]
    dias = [datetime.date(2026, 8, d) for d in range(1, 32)]
    habiles = [i for i, d in enumerate(dias) if d.weekday() < 5 and d not in FESTIVOS]
    suma = collections.defaultdict(float)  # (orden, minuto_inicio) -> suma en días hábiles
    for fila in ws.iter_rows(min_row=8, values_only=True):
        m = re.match(r"\((\d+)\)", str(fila[3] or ""))
        if not m or m.group(1).zfill(5) not in NUM_EST:
            continue  # se incluyen todas las fases (también "Dual": Calle 106, Pepe Sierra, Portal Norte)
        o = NUM_EST[m.group(1).zfill(5)]
        t = fila[5]
        for i in habiles:
            v = fila[6 + i]
            if isinstance(v, (int, float)):
                suma[(o, t.hour * 60 + t.minute)] += v
    prom = {k: v / len(habiles) for k, v in suma.items()}  # entradas promedio por intervalo de 15 min

    def por_hora(o, desde, hasta):
        return sum(v for (oo, mi), v in prom.items() if oo == o and desde <= mi < hasta) / ((hasta - desde) / 60)

    # --- demanda.csv ---
    filas = []
    for o in range(1, 14):
        for h in range(4, 23):
            filas.append({"orden": o, "nombre_oficial": nombres[o], "sentido": "", "franja_inicio": f"{h:02d}:00",
                          "franja_fin": f"{h + 1:02d}:00", "valor": round(por_hora(o, h * 60, h * 60 + 60), 1),
                          "unidad": "entradas/hora", "fuente_id": "F10",
                          "notas": f"Promedio de los {len(habiles)} días hábiles de agosto de 2026 (sin festivos 7 y 17). "
                                   "Entradas a la estación (todas las rutas, ambos sentidos), validaciones TuLlave"})
        for esc, (a, b) in vent.items():
            filas.append({"orden": o, "nombre_oficial": nombres[o], "sentido": "",
                          "franja_inicio": P["ventana_escenario_" + esc]["valor"].split("-")[0],
                          "franja_fin": P["ventana_escenario_" + esc]["valor"].split("-")[1],
                          "valor": round(por_hora(o, a, b), 1), "unidad": "entradas/hora", "fuente_id": "F10",
                          "notas": f"Ventana del escenario {esc}: promedio por hora en días hábiles de agosto de 2026. "
                                   "Todas las rutas, ambos sentidos"})
    escribir_csv("demanda.csv", list(filas[0]), filas)

    # --- tasas_escenarios.csv ---
    part = {(int(x["orden"]), x["escenario"]): x for x in leer_csv("participacion_gtfs.csv")}
    tasas, sumas = [], collections.Counter()
    for esc, (a, b) in vent.items():
        ini, fin = P["ventana_escenario_" + esc]["valor"].split("-")
        for s in "BF":
            for o in (range(1, 14) if s == "B" else range(13, 0, -1)):
                p = part[(o, esc)]
                tot, fb = int(p["salidas_total"]), int(p["salidas_" + s + "28"])
                entradas = por_hora(o, a, b)
                llegada = (s == "B" and o == 13) or (s == "F" and o == 1)
                fr = 0.0 if llegada else fb / tot
                tv = entradas * fr
                tp = tv * factor
                sumas[(esc, s)] += tp
                nota = ("Andén de llegada del portal: tasa 0 por S12 (aquí solo se baja gente)" if llegada else
                        f"tasa = entradas/h ({entradas:.0f}) × salidas {s}28 / salidas troncales y duales en la ventana "
                        f"({fb}/{tot}) × 1/(1 − {e}) = × {factor:.3f} por evasión (S14, S15)")
                tasas.append({"escenario": esc, "ventana_inicio": ini, "ventana_fin": fin, "orden": o,
                              "nombre_oficial": nombres[o], "sentido": s, "entradas_estacion_h": round(entradas, 1),
                              "salidas_troncales_ventana": tot, "salidas_fb28_sentido_ventana": fb,
                              "fraccion_fb28": round(fr, 4), "tasa_validaciones_h": round(tv, 1),
                              "factor_evasion": round(factor, 4), "tasa_pasajeros_h": round(tp, 1),
                              "fuente_id": "F10;F7;F11;supuesto", "notas": nota})
    escribir_csv("tasas_escenarios.csv", list(tasas[0]), tasas)

    filas_p, _ = leer_parametros()
    fijar_parametro(filas_p, "factor_correccion_demanda", f"{factor:.4f}", "multiplicador", "supuesto",
                    "= 1/(1 − indice_evasion). Lo aplica paso4_demanda.py en tasas_escenarios.csv (columna "
                    "tasa_pasajeros_h). Sensibilidad: 1,151 con 13,1 % (2.º sem. 2024), 1,181 con 15,32 % (F12, 2023), "
                    "1,182 con 15,4 % (F13, encuesta 2019). Igual en todos los andenes y franjas")
    guardar_parametros(filas_p)
    print("demanda.csv:", len(filas), "filas; tasas_escenarios.csv:", len(tasas), "filas")
    for k, v in sorted(sumas.items()):
        print("suma tasas", k, round(v))


if __name__ == "__main__":
    main()
