"""
Recalcula toda la investigación desde los datos crudos, en orden:
  1. paso1_2_estaciones.py -> estaciones.csv
  2. paso3_gtfs.py         -> tramos.csv, participacion_gtfs.csv, flota y tope en parametros.csv, extracto GTFS
  3. paso4_demanda.py      -> demanda.csv, tasas_escenarios.csv (requiere openpyxl)
  4. ../generar_ruta_json.py -> datos/ruta_fb28.json
  5. paso6_red.py          -> red/*.csv y red/diagnostico_red.md (red troncal completa, Fase 3; requiere openpyxl)
  6. ../generar_red_json.py -> datos/red_troncal.json (verifica que el FB28 coincida con ruta_fb28.json)

Uso (desde la raíz del repositorio):  python datos/investigacion/scripts/regenerar_todo.py
Las decisiones del equipo (ventanas, hora de inicio, reserva, índice de evasión, prioritarios)
se editan en parametros.csv; los scripts solo recalculan lo que sale de los datos.
"""

import os
import runpy
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
for script in ("paso1_2_estaciones.py", "paso3_gtfs.py", "paso4_demanda.py", os.path.join("..", "generar_ruta_json.py"),
               "paso6_red.py", os.path.join("..", "generar_red_json.py")):
    print(f"--- {script}")
    runpy.run_path(os.path.join(AQUI, script), run_name="__main__")
