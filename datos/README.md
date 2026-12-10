# datos/

Información que lee el simulador: la ruta **Portal Américas ↔ Portal Norte (B28 / F28)** de la
Fase 2 y la **red troncal completa** de la Fase 3.

| Archivo | Qué es |
|---|---|
| `ruta_fb28.json` | Ruta lista para el simulador: andenes, tramos, tasas de llegada y flota de cada escenario. **No se edita a mano**: se genera. |
| `red_troncal.json` | Red troncal completa (Fase 3): 140 estaciones, 90 servicios (con pareja de vuelta) y los dos escenarios. **No se edita a mano**: se genera. Ver la sección "Red troncal" al final. |
| `rutas/` | Fase 3: 37 rutas más que el simulador puede correr (una por pareja de servicios, mismo formato de `ruta_fb28.json`) y `indice.json`, la lista de las 38 con el FB28. **No se editan a mano**: ver la sección "Rutas" al final. |
| `investigacion/` | Datos de origen (CSV), fuentes, supuestos y la bitácora de la investigación. La red está en `investigacion/red/`. |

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

---

## Red troncal (`red_troncal.json`, Fase 3)

Se genera con dos scripts, igual que la ruta de la Fase 2:

```
python datos/investigacion/scripts/paso6_red.py      # datos crudos -> investigacion/red/*.csv (requiere openpyxl)
python datos/investigacion/generar_red_json.py       # CSV -> red_troncal.json
```

`regenerar_todo.py` ya los incluye. El generador comprueba la forma del archivo y que el B28 y el F28
de la red den **exactamente** lo mismo que `ruta_fb28.json` (recorrido y coordenadas; tiempos y flota
en la mañana, que tiene la misma franja); si algo no cuadra, se detiene. Lo que salió del cruce de
datos (qué casó, qué se excluyó y por qué) está en `investigacion/red/diagnostico_red.md`.

Las decisiones del equipo del 8-dic-2026 (R1–R12, en `docs/plan_fase3.md`, que quedó en el historial de Git: commit 2f3b53a) están en dos archivos que
se editan a mano: `investigacion/red/parametros_red.csv` (franjas, días de la demanda y zonas fuera)
y `investigacion/red/paleta_colores.csv` (colores). Si se cambian, basta con correr los dos scripts.

El JSON trae los datos, **no el grafo armado**: construirlo con el TDA `Grafo` es trabajo del
simulador (etapa 3). Los ids son posiciones (0, 1, 2…), para usarlos como vértices.

```
{
  "num_estaciones": 140, "num_servicios": 90,
  "zonas":      [ ... 11 zonas ... ],
  "estaciones": [ ... 140 estaciones ... ],      <- vértices del grafo físico
  "servicios":  [ ... 90 servicios ... ],        <- recorridos: de ahí salen las aristas
  "global":     { ... },
  "escenarios": { "manana": { ... }, "tarde": { ... } },
  "supuestos":  { "S16": "...", ... }
}
```

### `estaciones`

`id`, `codigo` (código oficial de F3), `nombre` (el del GTFS), `lat`, `lon` (geometría de F3),
`zona` (letra), `linea` (la columna "Línea" de las validaciones, por ejemplo "Zona B AutoNorte") y
`es_portal` (9 portales según F3).

### `zonas`

Las 11 zonas de las estaciones de la red: A, B, C, D, E, F, G, H, J, K y L (la Z quedó fuera, R5). La
F tiene dos líneas (Av. Américas y Calle 13). Sirven para los mapas de "hacia qué zonas va la gente".
Cada zona trae `codigo`, `lineas`, `num_estaciones`, `color` y `color_texto` (el de su letra en la
paleta, R12): con ellos se pintan las estaciones.

### `servicios`

Un servicio es un **registro de ruta troncal del GTFS** (cada sentido es uno: B28 y F28 son dos).
Solo están los que tienen **pareja de vuelta** en algún escenario (R4): sin vuelta no hay anillo.

| Campo | Qué es |
|---|---|
| `codigo`, `route_id`, `nombre` | Código del servicio (B28), id del GTFS y destino que muestra el bus |
| `tipo` | `troncal` o `facil` (rutas fáciles 1–8, sin letra) |
| `zona_destino` | Letra del código (convención de TransMilenio). Puede no ser una zona de `zonas`: S (Soacha) y M no lo son |
| `variante` | `true` si hay otro registro del mismo código y sentido con más viajes (recorridos cortos como el B12 desde General Santander) |
| `paradas` | Ids de estación en orden: el recorrido principal (S16) |
| `metros_tramos` | Distancia por la vía de cada tramo (una menos que paradas) |
| `color`, `color_texto` | El de su letra de destino en la paleta del equipo (R12); rutas fáciles en negro y Soacha (S) con el azul de la G. El GTFS trae `#FF0000` en todos, así que no se usa |

### `escenarios.manana` y `escenarios.tarde`

| Campo | Qué es |
|---|---|
| `hora_inicio`, `ventana_datos` | Las franjas reales de la red (R2): mañana 05:30–08:30 y tarde 15:45–18:45. La tarde es distinta de la de la Fase 2 (17:00–20:00) |
| `servicios` | Uno por servicio, en el mismo orden: `activo`, `salidas` en la franja, `intervalo_s` (S17), `segundos_tramos` (solo si está activo) y `pareja` (el servicio de vuelta, S18; todo servicio activo la tiene, y es `null` solo si no corre en esa franja) |
| `ciclos` | Cada pareja que comparte buses, con su `flota_base` y su reparto: máximo de viajes en curso minuto a minuto, el mismo método de la Fase 2 |
| `flota_base` | Suma de las flotas de los ciclos (la programada en el GTFS, sin escalar: R11) |
| `demanda` | Una por estación: `entradas_h` (validaciones del 24 al 31 de agosto de 2026; Patio Bonito, de octubre), `pasajeros_h` (× 1,2191 por evasión, S15) y `peso_destino` (S19, aprobado: las entradas del escenario opuesto) |

### `global`

Los mismos valores de la Fase 2 (capacidad 250, prioritarios 0,08, evasión, retorno de 60 s en el
portal) más `escala_demanda` = 1,0 (decisión D3: el sistema real).

### Licencia

`red_troncal.json`, `investigacion/red/estaciones_red.csv` y `investigacion/red/diagnostico_red.md`
derivan de F10 (CC BY-SA 4.0) y de F17 (CC BY 4.0), y se distribuyen bajo CC BY-SA 4.0, como
`ruta_fb28.json`.

## Rutas (`rutas/`, Fase 3)

Para poder simular cualquier ruta de la red, no solo el FB28, se genera un archivo por pareja de
servicios (ida y regreso) con el **mismo formato** de `ruta_fb28.json`. Se arman desde
`red_troncal.json`, después de generarla:

```
python datos/investigacion/generar_rutas_json.py
```

- **Andenes:** las paradas del servicio de ida (sentido `"B"`) y las del regreso (sentido `"F"`).
  Las dos letras son solo los nombres internos de los sentidos; el código real va en `servicio`
  (`C17`, `H17`, `2`...).
- **Tramos y flota:** los de la red en cada franja (segundos de cada tramo; `flota_base` y
  `flota_por_servicio` del ciclo de los dos servicios). Tope = flota base + reserva.
- **Demanda:** la fórmula del FB28 (`tasas_escenarios.csv`): pasajeros/h de la estación × salidas del
  servicio / salidas de todos los servicios activos que paran ahí. La red modela menos servicios que
  el GTFS completo, así que cada uno se lleva una parte mayor; se corrige con un **factor de
  calibración** medido en el propio FB28 (0,80 en la mañana y 0,66 en la tarde). Cada tasa guarda
  también su valor `sin_calibrar`.
- **Comprobación:** armado así, el FB28 da los mismos tramos y la misma flota que su archivo real
  (lo prueba `tests/test_rutas_red.py`).

Se incluyen las parejas que paran en las mismas estaciones a la ida y al regreso y operan en las dos
franjas: **38 rutas** (31 troncales y 7 fáciles). El B28/F28 no se genera: el índice apunta a su
archivo real, de datos más finos. Quedan fuera 6 parejas (anotadas en `indice.json`, campo
`descartadas`): el servicio 1 y la B12/G12 larga paran en estaciones distintas en cada sentido, y
cuatro parejas no operan en los dos sentidos en la tarde.

`indice.json` trae, por ruta: `id` (`"C17-H17"`, `"facil-2"`), `tipo`, `desde`, `hasta`,
`num_estaciones`, `servicios` (código y colores), `zonas` (troncales donde para) y `archivo`. La API lo
entrega en `GET /api/rutas` y lo usa para elegir la ruta en `POST /api/reiniciar {"ruta": id}`.

