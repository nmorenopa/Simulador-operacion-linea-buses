# Supuestos del modelo y datos pendientes — Fase 2

> Lista viva de cada dato real y de cada supuesto del modelo, con su valor, su fuente y su estado.
> **Regla: no hay cifras inventadas.** Lo que no tiene fuente queda como `pendiente` y se marca
> como **PLACEHOLDER**. Cuando un valor se confirma, se actualiza su fila con la fuente y la fecha.
>
> Las fuentes F1…F16 están en `datos/investigacion/fuentes.md` (con lo necesario para citarlas en
> IEEE). El detalle de cada cálculo está en `datos/investigacion/bitacora.md` y toda cifra se puede
> repetir con `python datos/investigacion/scripts/regenerar_todo.py`.

Última actualización: 28-nov-2026 (etapa 3: investigación de datos del equipo terminada y
verificada; los D1–D8 dejan de ser PLACEHOLDER).

## 1. Datos reales de la ruta (los investigó el equipo)

| # | Dato | Valor | Fuente | Estado | Etapa |
|---|---|---|---|---|---|
| D1 | Existe el servicio directo B28/F28 Portal Américas ↔ Portal Norte | Sí: B28 (`route_id` 12612) y F28 (12815), de lunes a sábado; B28 de 04:00 a 20:00 y F28 de 05:00 a 20:00. No opera domingos ni festivos | F1, F2, F7 | **Confirmado** | 3 |
| D2 | Estaciones del servicio, en orden, por sentido | 13 estaciones, las mismas en los dos sentidos (en orden inverso): Portal Américas, Biblioteca Tintal, Banderas, Marsella, Zona Industrial, CDS Carrera 32, La Castellana, Calle 106, Pepe Sierra - Utel Universidad, Prado, Calle 146, Calle 161 y Portal Norte - Unicervantes. En el modelo son 26 andenes (los portales aparecen dos veces, §3.3.1) | F1, F2, F7 (`datos/investigacion/estaciones.csv`) | **Confirmado** | 3 |
| D3 | Coordenadas (latitud, longitud) de cada estación | Geometría del punto del GeoJSON oficial, cruzada por número de nodo con el buscador (13 de 13) | F3 (CC BY 4.0) | **Confirmado** y revisado por el equipo (columna `revisado_por`) | 3 |
| D4 | Tiempo de cada tramo entre andenes consecutivos (segundos) | 24 tramos, mediana de lunes a viernes y mediana de la ventana de cada escenario. Ida 29,3 km y vuelta 29,1 km. Total por la ventana: mañana B28 77,8 min y F28 75,3 min | F7 (`tramos.csv`) | **Oficial aproximado**: es horario programado (`timepoint=0`) y reparte el tiempo del viaje según la distancia | 3 |
| D5 | Demanda por estación y franja horaria | Entradas por hora (validaciones TuLlave), promedio de los 19 días hábiles de agosto de 2026 | F10 (CC BY-SA 4.0; copia verificada con SHA-256) (`demanda.csv`) | **Oficial**. No separa ruta ni sentido (ver S14) ni cuenta a los colados (ver S15) | 3 |
| D6 | Franjas de hora pico | Mañana 05:30–08:30 y tarde 17:00–20:00. La misma ventana se usa para tiempos, flota, participación y tasas | F9, F10, F7; ventanas en `parametros.csv` | **Definido** | 3 |
| D7 | Hipótesis: en la mañana la demanda fuerte va de Américas hacia el norte y en la tarde se invierte | **Verificada con datos de demanda**: Portal Américas recibe 11 veces más entradas en la mañana que en la tarde, y Calle 106, 5 veces más en la tarde. Suma de tasas (pasajeros/h): mañana B28 3.819 y F28 1.396; tarde B28 799 y F28 2.032 | F10 (y F7, F9) | **Verificada** | 3 |
| D8 | Capacidad del bus | 250 pasajeros: biarticulado, desde el 6-dic-2025 (antes, articulado). Es la capacidad nominal de la tipología, no una cifra propia de la flota del FB28 | F8, F4 | **Confirmado** (reemplaza el 10 de la Fase 1) | 3 |

## 2. Supuestos y parámetros del modelo (decisiones del equipo)

| # | Supuesto o parámetro | Valor | Fuente o respaldo | Estado | Etapa |
|---|---|---|---|---|---|
| S1 | Velocidad comercial | **No se necesita**: `tramos.csv` trae segundos. Dato de contexto: B28 25,6 km/h y F28 21,9 km/h | F7 (calculado) | Cerrado | 3 |
| S2 | Hora de inicio de la simulación | **Dos escenarios, elegidos al iniciar o reiniciar** y fijos mientras corre: `manana` (05:30) y `tarde` (17:00). Cada uno carga sus tramos, sus tasas y su flota. Justificación en `datos/investigacion/escenarios.md` | Decisión del equipo; F9, F10, F7 | Decidido | 3 |
| S3 | `SEGUNDOS_POR_TICK` (duración de un tick) y sorteos de llegada por tick | **10 s por tick** con la ruta real (`SEGUNDOS_POR_TICK_RUTA`): el tramo más corto (70 s) queda en 7 ticks exactos, el error de redondeo de cualquier tramo es de ±5 s y la ventana de 3 h son 1.080 ticks. **20 sorteos por andén y tick** (`INTENTOS_POR_TICK_RUTA`): en el peor caso (Portal Américas, mañana) cada sorteo tiene probabilidad 0,23 y el resultado se parece a un proceso de Poisson. El modo genérico de la Fase 1 conserva 60 s por tick | Decisión del equipo (28-nov) | Decidido e implementado (bloque C) | 3 |
| S4 | Flota base y tope de flota | Flota base = máximo de viajes del FB28 en curso al mismo tiempo, minuto a minuto, L-V, dentro de la ventana: mañana **46** (34 B + 12 F), tarde **52** (11 B + 41 F). Reserva de emergencia: **6** buses. Tope = base + reserva: **52** en la mañana y **58** en la tarde | F7 (calculado); la reserva es decisión del equipo, sin cifra oficial | Decidido | 3 |
| S5 | `UMBRAL_SATURACION`: un andén está saturado si `esperando / capacidad_bus >= umbral` | 1.0 (provisional: hay más gente esperando de la que cabe en un bus vacío; con D8 son 250 personas). **Condiciones de las que depende el árbol de segmentos:** (a) `UMBRAL_SATURACION > 0`; (b) nunca existe una alerta vigente con severidad publicada menor que el umbral (si baja del umbral, el andén sale de saturación y su hoja vuelve a `(0.0, i, 0)`). Se cubre con una prueba: con alertas generadas al azar, ninguna hoja vigente queda por debajo del umbral. **Si el equipo cambia el umbral, revisar S5** | Supuesto del modelo. **Decisión del equipo (28-nov): se mantiene 1.0** porque equivale a "no cabe en un bus vacío" y no se ajusta para forzar alertas. Con las tasas reales, la mañana se satura (Banderas B llega a 1,9 a las 06:58) y la tarde no: ahí la oferta alcanza para la demanda, y eso también es un resultado | Decidido | 3 |
| S6 | `CAMBIO_MINIMO`: cambio relativo de severidad (subiendo o bajando) para publicar una alerta nueva | 0.20 (20 %) | Supuesto del modelo | Decidido | 3 |
| S7 | Fórmula de severidad | `esperando / capacidad_bus` | Supuesto del modelo | Decidido | 3 |
| S8 | El bus despachado viaja **expreso y vacío** desde el portal hasta el andén saturado | Sí. En F7 TransMilenio programa refuerzos que entran a mitad de ruta en hora pico, pero el despacho de emergencia del simulador **no** se presenta como práctica oficial | Supuesto del modelo | Decidido | 3 |
| S9 | Permanencia en estación (tiempo que el bus se queda en el andén) | 0 ticks. Los tiempos de F7 ya incluyen la detención (llegada = salida en el GTFS). La permanencia según la carga es un extra de la fase final | Supuesto del modelo; F7 | Decidido | 3 |
| S10 | Probabilidad de pasajero prioritario (global, igual para todas las paradas) | **0,08**. Dos fuentes coinciden: el 8 % de los usuarios son personas con discapacidad o mayores (F14), y los mayores de 65 hacen cerca del 8,5 % de los viajes en transporte público (F15, F16). Sesgos en sentidos opuestos: faltan embarazadas y personas con niños en brazos (subestima) y el pico de viajes de las personas mayores es a las 10:00, fuera de las ventanas (sobreestima) | F14, F15, F16 | Decidido (reemplaza el 0,5 de la Fase 1) | 3 |
| S11 | Trazado del tramo en el mapa | Línea recta entre estaciones consecutivas (seguir el corredor real es un extra; posible fuente: "Trazados Troncales de TRANSMILENIO" en el mismo portal de F3) | Decisión del modelo | Decidido | 5 |
| S12 | Tasa de llegada en los andenes de **llegada** de cada portal (fin de un sentido, donde solo se baja la gente) | 0 (Portal Norte en B28 y Portal Américas en F28). Por eso esos andenes nunca alertan: es **consecuencia de este supuesto**, no un hecho del dominio. Ya aplicado en `tasas_escenarios.csv` y en el JSON; se cubre con una prueba que lo verifique | Supuesto del modelo | Decidido | 3 |
| S13 | Destino de cada pasajero | Aguas abajo en su mismo sentido, hasta el portal de llegada (nadie "da la vuelta" dentro del bus). Decidido el 28-nov en `contexto_fase2.md` §3.3.1; **implementado en el bloque B** (`Simulador._elegir_destino`, con sus pruebas) | Decisión del modelo | Implementado | 3 |
| S14 | Reparto de las entradas de una estación entre rutas y sentidos | En proporción a las salidas de buses troncales y duales de cada ruta y sentido desde esa estación, dentro de la ventana del escenario. Un solo supuesto resuelve los dos vacíos de D5 (no dice qué ruta ni qué sentido toma cada persona) y se apoya en que TransMilenio programa más buses donde hay más demanda. `tasa = entradas/h × salidas del FB28 en el sentido / salidas troncales y duales` | F10, F7 (`participacion_gtfs.csv`) | Decidido | 3 |
| S15 | Corrección por colados (evasión) | Las validaciones solo cuentan a quien paga: `demanda = validaciones / (1 − e)`. Con e = 17,97 % (componente troncal, primer semestre de 2026, F11) el factor es **1,2191** (+21,9 %), igual en todos los andenes y franjas. Sensibilidad: 1,151 con 13,1 % (2.º sem. 2024), 1,181 con 15,32 % (F12, 2023) y 1,182 con 15,4 % (F13, encuesta de 2019). Puede quedarse corto: no hay evasión por estación y el corredor de la Calle 13, por el que pasa la ruta, está entre los de mayor evasión (F12) | F11 (secundaria); F12, F13 | Decidido | 3 |
| S16 | Retorno del bus dentro del portal (tramo entre el andén de llegada de un sentido y el de salida del otro) | 60 s, el "minuto extra en el portal" de §3.3.1. En F7 la mediana de esa espera es de 0 a 1,5 min | Contexto §3.3.1; F7 | Decidido | 3 |
| S17 | Tasa de llegada constante dentro de la ventana del escenario | Sí: promedio por hora de la ventana. El perfil hora a hora de cada estación está en `demanda.csv` por si después se quiere variar (extra) | Decisión del modelo; F10 | Decidido | 3 |

## 3. Limitaciones de los datos (para la sustentación)

1. **Tiempos por tramo aproximados:** dentro de cada viaje, el GTFS reparte el tiempo total según
   la distancia (la velocidad implícita es casi igual en todos los tramos de un sentido). Las
   distancias sí son de la vía.
2. **Distancias entre vagones:** el GTFS mide entre los vagones donde para el bus, no entre los
   centros de las estaciones. Por eso, en 5 tramos la distancia por la vía es menor que la línea
   recta entre centros (explicado en `tramos.csv`).
3. **Demanda:** no separa ruta ni sentido (S14), no cuenta a los colados (S15) y es de un solo
   mes (agosto de 2026). El archivo oficial se obtuvo de una copia publicada en GitHub porque la
   página oficial respondía "Access Denied"; su huella SHA-256 está en `fuentes.md`.
4. **Flota base:** cuenta viajes en curso, no buses físicos; no incluye la espera en los portales
   porque el GTFS no trae un id de bus propio del FB28.
5. **Licencias:** F10 es CC BY-SA 4.0, así que `demanda.csv`, `tasas_escenarios.csv` y
   `ruta_fb28.json` se distribuyen bajo CC BY-SA 4.0. El GTFS completo (F7, "No License
   Provided", 121 MB) no se sube al repositorio: se descarga de su URL oficial y en el repositorio
   queda solo el extracto del FB28.
