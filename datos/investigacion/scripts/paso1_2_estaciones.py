"""
Pasos 1 y 2: genera estaciones.csv.

Entradas:
  - Lista y orden de paradas del buscador oficial de TransMilenio (F1 B28, F2 F28), consultada el
    2026-11-28 y copiada abajo (el buscador es una aplicación web sin descarga).
  - fuentes_crudas/Estaciones_Troncales_de_TRANSMILENIO.geojson (F3): coordenadas.
Salida: estaciones.csv
"""

import json
from comun import CRUDOS, escribir_csv, haversine_m
import os

# (cod_nodo, código de paradero, nombre en el buscador, dirección oficial), orden B28 (Américas -> Norte)
PARADAS = [
    (5000, "TM0087", "Portal Américas", "AV. Villavicencio - KR 86"),
    (5002, "TM0085", "Biblioteca Tintal", "AV. Ciudad de Cali - 33 SUR"),
    (5100, "TM0083", "Banderas", "AV. Américas - KR 78G"),
    (5103, "TM0080", "Marsella", "AV. Américas - KR 69C"),
    (12007, "TM0075", "Zona Industrial", "CL 13 - KR 38"),
    (12002, "TM0074", "CDS Carrera 32", "CL 13 - KR 32"),
    (7101, "TM0059", "La Castellana", "AV. NQS - CL 86"),
    (2205, "TM0019", "Calle 106", "Autopista Norte - CL 104A"),
    (2204, "TM0020", "Pepe Sierra - Utel Universidad", "Autopista Norte - CL 114A"),
    (2201, "TM0022", "Prado", "Autopista Norte - CL 128B"),
    (2104, "TM0025", "Calle 146", "Autopista Norte - CL 147"),
    (2102, "TM0027", "Calle 161", "Autopista Norte - CL 161"),
    (2000, "TM0029", "Portal Norte - Unicervantes", "Autopista Norte - CL 172A"),
]
# Quién revisó cada fila contra la fuente (decisión del equipo, 28-nov)
REVISOR = {5: "Pablo José Cárdenas", 6: "Pablo José Cárdenas",
           10: "Santiago Rodríguez Ortega", 11: "Santiago Rodríguez Ortega"}
NOTAS_EXTRA = {
    2204: "Desde 6-dic-2025 el B28 para en el vagón 1 y el F28 en el vagón 2 (F4)",
    2201: "Desde 6-dic-2025 B28 y F28 paran en el vagón 3 (F4)",
    2000: "F4 reporta redistribución de paradas en este portal (dic-2025) sin detallar vagón",
}


def troncal(nodo):
    if nodo in (12007, 12002):
        return "Américas (tramo Calle 13)"
    if nodo < 3000:
        return "Autopista Norte"
    if 5000 <= nodo < 6000:
        return "Américas"
    return "NQS"


def main():
    with open(os.path.join(CRUDOS, "Estaciones_Troncales_de_TRANSMILENIO.geojson"), encoding="utf-8") as f:
        gj = json.load(f)
    por_nodo = {ft["properties"]["cod_nodo"]: ft for ft in gj["features"]}
    filas, prev = [], None
    for i, (nodo, tm, nombre, direccion) in enumerate(PARADAS, 1):
        ft = por_nodo[nodo]
        p = ft["properties"]
        lon, lat = ft["geometry"]["coordinates"]  # se usa la geometría del punto (más actual)
        assert 4.45 < lat < 4.85 and -74.25 < lon < -73.98, nombre
        notas = [f"Dirección oficial: {direccion}",
                 f"En F3: nom_est '{p['nom_est']}', num_est {p['num_est']}, cod_nodo {nodo}, "
                 f"id_trazado {p['id_trazado']}, {p['num_vag']} vagón(es)"]
        d = haversine_m(lat, lon, p["latitud"], p["longitud"])
        if d > 10:
            notas.append(f"Coordenada tomada de la geometría del punto; los campos latitud/longitud de F3 "
                         f"difieren {d:.0f} m (punto editado {p['last_edited_date'][:10]})")
        if nodo in NOTAS_EXTRA:
            notas.append(NOTAS_EXTRA[nodo])
        if p["tipo_esta"] == 1:
            notas.append("Portal (tipo_esta=1 en F3)")
        if prev:
            notas.append(f"Distancia en línea recta a la estación anterior: {haversine_m(prev[0], prev[1], lat, lon):.0f} m")
        notas.append("Confirmada en F7 (GTFS): el B28 (route_id 12612) y el F28 (12815) se detienen aquí")
        prev = (lat, lon)
        filas.append({"orden": i, "nombre_oficial": nombre, "codigo_oficial": tm, "troncal": troncal(nodo),
                      "latitud": f"{lat:.6f}", "longitud": f"{lon:.6f}", "para_en_B": "si", "para_en_F": "si",
                      "fuente_id": "F1;F2;F3;F7", "revisado_por": REVISOR.get(i, "Nicolás Moreno Parra"),
                      "notas": "; ".join(notas)})
    escribir_csv("estaciones.csv", list(filas[0]), filas)
    print("estaciones.csv:", len(filas), "estaciones")


if __name__ == "__main__":
    main()
