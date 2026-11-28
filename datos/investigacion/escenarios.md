# Decisión de diseño: escenarios de simulación (mañana y tarde)

> Decidido por el equipo (Nicolás Moreno Parra) el 2026-11-28. Afecta a `simulador/`, a la API y
> a la web. Los datos están en esta carpeta; `simulador/simulador.py` lo implementa el equipo.

## 1. La decisión

El simulador puede reproducir **dos escenarios**. **Se elige uno al iniciar o reiniciar la
simulación** y no cambia mientras corre.

| Escenario | Hora de inicio | Ventana de datos | Sentido que se espera cargado |
|---|---|---|---|
| `manana` | 05:30 | 05:30 – 08:30 | B28 (hacia Portal Norte) |
| `tarde` | 17:00 | 17:00 – 20:00 | F28 (hacia Portal Américas) |

**Por qué se elige al iniciar y no a mitad de la simulación:** así se mantiene el invariante de la
etapa 3: cada bus tarda exactamente la duración de su tramo, en ticks (§3.5.1 del contexto). Si la
tabla de tramos cambiara mientras hay buses en tránsito, habría que decidir qué duración usa cada
bus y las pruebas se complicarían. Simular el día completo queda como extra.

## 2. Qué carga cada escenario

Todo sale de los archivos de esta carpeta. Al convertirlos, la IA los junta en el JSON de la ruta,
con una sección por escenario.

| Dato | Escenario `manana` | Escenario `tarde` | Archivo y columna |
|---|---|---|---|
| Hora de inicio | 05:30 | 17:00 | `parametros.csv`: `hora_inicio_escenario_*` |
| Duración de cada tramo (s) | `segundos_pico_am` | `segundos_pico_pm` | `tramos.csv` |
| Tasa de llegada por andén (pasajeros/h) | filas `manana` | filas `tarde` | `tasas_escenarios.csv`: `tasa_pasajeros_h` |
| Flota base (buses normales al iniciar) | 46 (34 B28 y 12 F28) | 52 (11 B28 y 41 F28) | `parametros.csv`: `buses_en_servicio_pico_*` y `buses_pico_*_B` / `_F` |
| Reserva de emergencia | 6 | 6 | `parametros.csv`: `reserva_emergencia` |
| Tope de flota (base + reserva) | 52 | 58 | `parametros.csv`: `tope_flota_*` |

**Una sola ventana por escenario.** Tiempos de tramo, flota base, participación del FB28 y tasas
salen todos de la misma ventana: 05:30–08:30 en la mañana y 17:00–20:00 en la tarde. La ventana
está definida en `parametros.csv` (`ventana_escenario_*`) y la leen todos los scripts. Los cálculos
están en `scripts/paso3_gtfs.py` y `scripts/paso4_demanda.py`; `scripts/regenerar_todo.py` los
corre en orden.

**Cómo se cuenta la flota base:** máximo, minuto a minuto dentro de la ventana, de viajes del FB28
en curso (salida del primer paradero ≤ t < llegada al último), en días hábiles. No cuenta el tiempo
de espera en los portales: los viajes del GTFS no traen un id de bus propio del FB28, y la mediana
de esa espera es de 0 a 1,5 min.

No cambian entre escenarios: las estaciones y coordenadas, la capacidad del bus (250), la
probabilidad de prioritarios y las reglas de alertas (umbral y 20 %).

## 3. Tasas de llegada distintas por andén y por escenario

Cada **andén** (estación + sentido) tiene una tasa propia en cada escenario, en pasajeros por
hora, en `tasas_escenarios.csv`. Se calcula así:

```
tasa(andén, escenario) = entradas por hora a la estación en la ventana del escenario   [F10, oficial]
                         × fracción del FB28 en ese sentido                             [F7, oficial + S14]
                         × factor de evasión = 1 / (1 − 0,1797) = 1,219                 [F11 + S15]

fracción = salidas del B28 (o F28) desde la estación en la ventana
           ─────────────────────────────────────────────────────────
           salidas de todas las rutas troncales y duales desde la estación en la ventana
```

- **Supuesto S15 (corrección por colados):** las validaciones solo cuentan a quien paga. Con un
  índice de evasión `e`, lo que se valida es la fracción (1 − e) de los que entran, así que la
  demanda real es validaciones / (1 − e). Con e = 17,97 % (componente troncal, primer semestre de
  2026, F11) el factor es **1,219**, es decir **+21,9 %** y no +18 %.
  - Se aplica igual en todas las estaciones y en las dos franjas, porque la medición oficial no
    trae datos por estación (F12). La misma medición señala el corredor de la Calle 13 entre los
    de mayor evasión, y la ruta pasa por él (Zona Industrial y CDS Carrera 32). Por eso la
    corrección podría quedarse corta allí; se deja anotado como limitación.
  - **Sensibilidad:** con 13,1 % (2.º semestre de 2024) el factor sería 1,151; con 15,32 %
    (medición oficial de 2023, F12), 1,181; con 15,4 % (estudio de Uniandes, encuesta de 2019,
    F13), 1,182.
  - `tasas_escenarios.csv` guarda las dos versiones: `tasa_validaciones_h` (sin corregir) y
    `tasa_pasajeros_h` (corregida). **El simulador usa `tasa_pasajeros_h`.**

- **Supuesto S14 (nuevo):** la gente que entra a una estación se reparte entre los buses que salen
  de ella en proporción a cuántos salen de cada ruta y sentido. Con un solo supuesto se resuelven
  los dos vacíos del dato oficial: no dice qué ruta toma cada persona ni en qué sentido va. Se
  apoya en que TransMilenio programa más buses donde hay más demanda.
- Los andenes de llegada de cada portal tienen tasa 0 (S12): Portal Norte en B28 y Portal Américas
  en F28.
- Dentro de la ventana la tasa es constante. El perfil por hora de cada estación está en
  `demanda.csv`, por si más adelante se quiere variar dentro de la ventana (extra).
- El Simulador convierte pasajeros/hora a pasajeros por tick con `SEGUNDOS_POR_TICK` (§3.5.1).

**Resultado (suma de las tasas por sentido, pasajeros/h; entre paréntesis, sin corregir la evasión):**

| Escenario | B28 | F28 |
|---|---|---|
| Mañana | 3.819 (3.132) | 1.396 (1.145) |
| Tarde | 799 (656) | 2.032 (1.667) |

Esto **verifica D7 con datos de demanda**. En la mañana entra muchísima más gente en las
estaciones del occidente: Portal Américas, 10.912 entradas/h en la mañana contra 958 en la tarde.
En la tarde pasa lo mismo en las del centro y el norte: Calle 106, 290 en la mañana contra 1.403
en la tarde.

## 4. Buses de emergencia

- Al iniciar, el escenario crea su **flota base**: buses normales repartidos por sentido como en F7.
- El botón **Atender** despacha un bus expreso hacia el andén de la alerta más urgente
  (§3.5.5). Cada despacho suma un bus a la flota.
- Se pueden despachar hasta **6 buses de reserva** por escenario. Al llegar al tope (52 en la
  mañana, 58 en la tarde), Atender responde con un error controlado.
- **Respaldo real:** en F7, TransMilenio ya programa refuerzos que entran a mitad de la ruta en la
  hora pico (25 viajes B28 desde Biblioteca Tintal en la mañana; 17 viajes F28 desde Prado o Calle
  106 en la tarde). El despacho de emergencia del simulador es un supuesto del modelo, no una
  práctica oficial documentada.

## 5. Qué toca en cada capa (guía)

| Capa | Cambio |
|---|---|
| `datos/` | El JSON de la ruta trae una sección por escenario con sus tramos, tasas y flota. |
| `simulador/simulador.py` | El constructor recibe `escenario` (`"manana"` o `"tarde"`), carga esos datos y crea la flota base. El tope pasa a ser un dato del escenario. |
| API | `POST /api/reiniciar` recibe el escenario (por ejemplo `{"escenario": "tarde"}`). `estado()` informa el escenario activo. Sin lógica nueva en la API. |
| Web | Un selector Mañana / Tarde al lado de Reiniciar. Solo manda la orden y dibuja. |
