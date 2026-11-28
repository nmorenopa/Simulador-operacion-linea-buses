# Resumen de datos y supuestos — ruta FB28 (al 2026-11-28)

Para copiar a `docs/supuestos_y_datos_pendientes.md`. Este resumen solo trae lo que trabajó esta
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
