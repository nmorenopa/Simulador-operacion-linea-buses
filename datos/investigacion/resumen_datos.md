# Resumen de datos y supuestos — ruta FB28 (al 2026-11-28)

Para copiar a `docs/contexto.md` §6. Este resumen solo trae lo que trabajó esta
investigación; la definición completa de cada código está en ese documento. Las fuentes (F1…F16)
están en `fuentes.md`. Todos los cálculos se pueden repetir con `scripts/regenerar_todo.py`.

## Datos reales

| Código | Dato | Valor | Fuente | Estado |
|---|---|---|---|---|
| D1 | El servicio existe | B28 / F28 (route_id 12612 / 12815), L-S. B28 de 04:00 a 20:00; F28 de 05:00 a 20:00 | F1, F2, F7 | Confirmado |
| D2 | Estaciones y orden | 13 estaciones, las mismas en los dos sentidos | F1, F2, F7 | Confirmado |
| D3 | Coordenadas | Geometría del GeoJSON oficial | F3 (CC BY 4.0) | Confirmado y revisado por el equipo |
| D4 | Tiempos y distancias de los tramos | 24 tramos; ida 29,3 km, vuelta 29,1 km; mediana L-V y medianas de cada pico | F7 (horario programado, `timepoint=0`) | Oficial aproximado |
| D5 | Demanda por estación | Entradas por hora, días hábiles de agosto de 2026 | F10 (CC BY-SA 4.0; copia verificada con SHA-256) | Oficial |
| D6 | Franjas | Pico de la mañana 05:30–08:30; pico de la tarde 17:00–20:00. La misma ventana para tiempos, flota, participación y tasas | F9, F10, F7 | Definido |
| D7 | Mañana carga el B28, tarde el F28 | **Verificada**: Portal Américas recibe 11 veces más entradas en la mañana que en la tarde; Calle 106, 5 veces más en la tarde | F10 (y F7, F9) | Verificada |
| D8 | Capacidad del bus | 250 pasajeros, biarticulado desde el 6-dic-2025 | F8, F4 | Confirmado |

## Supuestos del modelo

| Código | Supuesto | Valor | Respaldo |
|---|---|---|---|
| S1 | Velocidad comercial | No se necesita: `tramos.csv` trae segundos. Dato de contexto: 25,6 km/h (B28) y 21,9 km/h (F28) | F7 |
| S2 | Hora de inicio | Dos escenarios, elegidos al iniciar: mañana 05:30 y tarde 17:00 | Decisión del equipo; F9, F10, F7 |
| S4 | Tope de flota | Flota base de F7 (46 / 52, conteo minuto a minuto) + reserva de 6 = 52 / 58 | Decisión del equipo; F7 |
| (nuevo) | Retorno dentro del portal | 60 s ("minuto extra" del §3.3.1); en F7 la espera es de 0 a 1,5 min | Contexto §3.3.1; F7 |
| S10 | Probabilidad de prioritarios | 0,08, global | F14, F15, F16 |
| S12 | Tasa 0 en los andenes de llegada de los portales | Portal Norte en B28 y Portal Américas en F28 | Contexto §3.6 |
| S14 (nuevo) | Reparto de las entradas de una estación entre rutas y sentidos | En proporción a las salidas de buses troncales y duales de cada ruta y sentido (F7) | F7, F10 |
| S15 (nuevo) | Corrección por colados | × 1/(1 − 0,1797) = × 1,219, igual en todos los andenes | F11; sensibilidad con F12 y F13 |

## Limitaciones para la sustentación

1. Dentro de cada viaje, los tiempos por tramo del GTFS reparten el total según la distancia.
2. Las validaciones no separan ruta ni sentido (por eso existe S14), no cuentan a los colados (por
   eso existe S15) y son de un solo mes.
3. No hay evasión por estación. La Calle 13 está entre los corredores de mayor evasión (F12).
4. En S10 faltan las embarazadas y las personas con niños en brazos, y el pico de viajes de las
   personas mayores cae fuera de las ventanas de los escenarios.

---

# Red troncal completa (Fase 3, etapa 0, al 2026-12-09)

Lo genera `scripts/paso6_red.py`; el detalle de cada cruce está en `red/diagnostico_red.md` y los
casos especiales, justificados uno por uno, en `red/equivalencias_estaciones.csv`. Las franjas, los
días de la demanda y las zonas que quedan fuera están en `red/parametros_red.csv`; los colores, en
`red/paleta_colores.csv`. Las "R" son las decisiones del equipo del 8-dic-2026 (`docs/plan_fase3.md`, hoy en el historial de Git: commit 2f3b53a).

## Datos reales

| Código | Dato | Valor | Fuente | Estado |
|---|---|---|---|---|
| D9 | Servicios troncales | 90 registros de ruta (76 códigos): los que tienen pareja de vuelta, sin los 110–117 (decisiones del equipo) | F7 | Oficial |
| D10 | Estaciones de la red | 140 estaciones con servicio troncal en día hábil (9 portales). Coordenadas de F3 | F7, F3 | Oficial; 5 estaciones cruzadas por equivalencia |
| D11 | Tiempos de tramo, frecuencia y flota por servicio | 1.242 tramos; salidas por franja; flota base por pareja: 1.443 buses en la mañana y 1.477 en la tarde | F7 (horario programado) | Oficial aproximado |
| D12 | Demanda por estación | Entradas por hora en las dos franjas, días hábiles del 24 al 31 de agosto de 2026: 178.261/h en la mañana y 156.878/h en la tarde (toda la red). Patio Bonito, del 19 al 30 de octubre | F10, F17 | Oficial |
| D13 | Zona de cada estación | Columna "Línea" de las validaciones ("Zona B AutoNorte" → B): 11 zonas | F10, F17 | Oficial |

## Supuestos nuevos

| Código | Supuesto | Valor | Respaldo |
|---|---|---|---|
| S16 | Recorrido de cada servicio | El patrón de paradas con más viajes en día hábil; los viajes parciales (29 servicios los tienen) cuentan en la frecuencia y en la flota | F7 |
| S17 | Intervalo entre buses | Duración de la franja / salidas en la franja. La espera para abordar la calcula el simulador como medio intervalo | F7 |
| S18 | Pareja de ida y vuelta | Mismo número de servicio, recorrido inverso y activa en el mismo escenario. Solo entran los servicios con pareja (R4): se quitan 23 registros que no la tienen en ningún escenario, y en cada escenario todo servicio activo corre con su pareja | F7; decisión del equipo |
| S19 | Destino del pasajero (D2), **aprobado (R1)** | Peso de cada estación como destino en la mañana = sus entradas de la tarde, y al revés (viajes casa–trabajo) | F10; hipótesis D7 |
| S20 | Validaciones de temporales, corrales, accesos, ampliación y bicicletero | Se suman a su estación (13 códigos), entre ellos el corral de Portal El Dorado (R3) y Ricaurte de la Calle 13 (R9) | F10, F3, F7 |
| S21 | Capacidad del bus en toda la red | 250 (biarticulado), igual en todos los servicios: no hay un dato por servicio | F8 |
| S22 | Franjas de la red (R2) | Mañana 05:30–08:30 y tarde 15:45–18:45: las 3 horas con más entradas de toda la red. La Fase 2 sigue con 17:00–20:00 en la tarde | F10 |
| S23 | Días de la demanda (R7, R10) | Días hábiles del 24 al 31 de agosto de 2026 (desde el 22 de agosto, la red de las validaciones es la del GTFS). Patio Bonito: días hábiles del 19 al 30 de octubre de 2026 | F10, F17, F18 |
| S24 | Flota (R11) | La programada en el GTFS, sin escalar por la evasión; la demanda sí se corrige (× 1,2191). Sin cierres por obras ni incidencias (R6) | F7; decisión del equipo |
| S25 | Colores (R12) | El de la letra de destino en la paleta del equipo; rutas fáciles en negro; Soacha (S) con el de la G. Texto en blanco o negro, el de mayor contraste | F19; decisión del equipo |
| (decisión) | Escala de la demanda | 1,0: el sistema real (D3, 8-dic-2026) | Decisión del equipo |

## Limitaciones nuevas

1. **Menos salidas que las reales:** al quitar los servicios sin pareja (R4) se pierde el 11 % de las
   salidas de la mañana y el 9 % de la tarde; sus usuarios siguen en la red. El simulador tendrá algo
   más de congestión que la real (decisión consciente: simplicidad funcional).
2. **Pocos días de demanda:** 6 días hábiles (24 al 31 de agosto). Son los únicos de agosto con la red
   del GTFS; con el promedio de todo el mes, Calle 72 quedaba con un tercio de su demanda.
3. **Patio Bonito es de otro mes:** sus entradas son de octubre. Algo de esa demanda en agosto entraba
   por estaciones vecinas: Biblioteca Tintal tiene unas 3.250 entradas diarias menos en octubre que en
   agosto. Se cuenta dos veces, como mucho, unas 4.400 entradas diarias (0,2 % de la red); no se
   corrige.
4. Las validaciones (agosto de 2026) y el GTFS (octubre de 2026) son de meses distintos.
5. **Colores:** el GTFS trae el mismo color (`#FF0000`) para todos los servicios troncales; los colores
   salen de la paleta del equipo (F19), que no se pudo contrastar con un documento oficial (ver
   `fuentes.md`).
6. El simulador no tiene en cuenta los cierres por obras ni los eventos sociales (R6).
