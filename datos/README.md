# datos/

Información de la ruta **Portal Américas ↔ Portal Norte (B28 / F28)** que lee el simulador.

| Archivo | Qué es |
|---|---|
| `ruta_fb28.json` | Ruta lista para el simulador: andenes, tramos, tasas de llegada y flota de cada escenario. **No se edita a mano**: se genera. |
| `investigacion/` | Datos de origen (CSV), fuentes, supuestos y la bitácora de la investigación. |

**Para recalcular todo desde los datos crudos** (GTFS, GeoJSON y Excel de validaciones), desde la
raíz del repositorio. Requiere `openpyxl` para leer el Excel:

```
python datos/investigacion/scripts/regenerar_todo.py
```

**Para regenerar solo el JSON** después de editar un CSV o una decisión en `parametros.csv`:

```
python datos/investigacion/generar_ruta_json.py
```

Las decisiones del equipo (ventanas de los escenarios, hora de inicio, reserva, índice de evasión,
prioritarios) se editan en `investigacion/parametros.csv`. Los scripts solo recalculan lo que sale
de los datos.

El script verifica el resultado (26 andenes, retornos en los portales, tasa 0 en los andenes de
llegada, tope = flota base + reserva). Si algo no cuadra, se detiene y no escribe el archivo.

## Estructura de `ruta_fb28.json`

```
{
  "ruta": "28",
  "num_estaciones": 13,
  "num_andenes": 26,
  "andenes": [ ... 26 andenes ... ],
  "global": { ... },
  "escenarios": { "manana": { ... }, "tarde": { ... } }
}
```

### `andenes` (el anillo de la `ColaCircular`, §3.3.1 del contexto)

| Posición (`id`) | Andenes |
|---|---|
| 0 – 12 | B28: Portal Américas (salida) → … → Portal Norte (llegada) |
| 13 – 25 | F28: Portal Norte (salida) → … → Portal Américas (llegada) |

Cada andén trae:
- `id`, `orden_estacion`, `nombre`, `codigo` (código de paradero de TransMilenio), `lat`, `lon`;
- `sentido`: `"B"` o `"F"`;
- `servicio`: `"B28"` o `"F28"`, que es el sentido más el número de ruta;
- `es_portal`;
- `tipo`: `salida_portal`, `intermedio` o `llegada_portal`.

La letra del bus se deduce del `sentido` del andén donde está (§3.3.1).

### `global` (igual en los dos escenarios)

| Campo | Valor | Fuente |
|---|---|---|
| `capacidad_bus` | 250 | F8, F4 |
| `tipo_vehiculo` | biarticulado | F4 |
| `probabilidad_prioritario` | 0,08 | S10 (F14–F16) |
| `reserva_emergencia` | 6 buses | Decisión del equipo (S4) |
| `indice_evasion`, `factor_correccion_demanda` | 0,1797 y 1,2191 (ya aplicado en las tasas) | S15 (F11) |
| `segundos_retorno_portal` | 60 | Supuesto (§3.3.1) |

### `escenarios.manana` y `escenarios.tarde` (se elige uno al iniciar o reiniciar)

| Campo | Qué es |
|---|---|
| `hora_inicio` | 05:30 o 17:00 |
| `ventana_datos` | Ventana de la que salen los tiempos y las tasas |
| `tramos` | 26 tramos. El de la posición `i` va del andén `i` al `(i+1) % 26`. Trae `segundos`, `distancia_metros` y `tipo` (`recorrido` o `retorno_portal`). **El Simulador convierte los segundos a ticks** con `SEGUNDOS_POR_TICK`. |
| `tasas_llegada` | 26 tasas, una por andén, en `pasajeros_por_hora` (ya corregidas por evasión). También trae `sin_corregir_evasion`, como referencia. Los andenes de llegada valen 0 (S12). |
| `flota_base`, `flota_base_por_sentido` | Buses normales al iniciar: 46 (34 B, 12 F) en la mañana; 52 (11 B, 41 F) en la tarde. Es el máximo de viajes en curso al mismo tiempo, contado minuto a minuto dentro de la ventana (`scripts/paso3_gtfs.py`). Dónde ubicarlos lo decide el Simulador. |
| `tope_flota` | Flota base + reserva: 52 en la mañana y 58 en la tarde |

La justificación completa está en `investigacion/escenarios.md`; las fuentes, en
`investigacion/fuentes.md`; los supuestos, en `investigacion/resumen_datos.md`.

## Licencia

`ruta_fb28.json`, `investigacion/tasas_escenarios.csv` y `investigacion/demanda.csv` derivan del
reporte de validaciones de TransMilenio (F10), publicado bajo **CC BY-SA 4.0** (Atribución-
CompartirIgual). Esa licencia obliga a distribuir lo que se derive de él **bajo la misma licencia**,
citando a TRANSMILENIO S.A. como fuente. Por eso estos archivos se publican bajo CC BY-SA 4.0 (el
JSON lo dice en su campo `licencia`).

Las demás fuentes: el GeoJSON de estaciones (F3) es CC BY 4.0, y el GTFS (F7) no declara licencia.
El código del repositorio puede tener su propia licencia; esta nota aplica a los datos.
