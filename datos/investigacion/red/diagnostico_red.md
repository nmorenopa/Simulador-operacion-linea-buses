# Diagnóstico de la red troncal (lo genera `scripts/paso6_red.py`; no se edita a mano)

Feed GTFS: versión 1, vigencia 20260101 a 20261231. Validaciones: los 6 días hábiles del 24 al 31 de agosto de 2026 (F10); Patio Bonito: los 10 días hábiles del 19 al 30 de octubre de 2026 (F17). Franjas de la red: manana 05:30–08:30, tarde 15:45–18:45.

## 1. Resumen

| Dato | Valor |
|---|---|
| Servicios (registros troncales del GTFS con pareja de vuelta, sin los 110–117) | 90 (76 códigos) |
| Registros excluidos por decisión del equipo (110–117) | 8: 110, 111, 112, 113, 114, 115, 116, 117 |
| Registros quitados por no tener pareja de vuelta en ningún escenario (R4) | 23: A52 (12931), A61 (13172), B26 (12621), B50 (11272), B55 (13036), C50 (11932), C73 (11914), D55 (13035), E48 (13266), F26 (11875), G52 (13314), G53 (13819), H75 (13552), H76 (13553), J70 (11453), J73 (11913), J76 (13505), K53 (13820), K54 (12877), L18 (13792), S43 (13279), S48 (13267), Z61 (13173) |
| Estaciones que salen de la red al quitarlos | Tibanica - Primavera, Laureles, Islandia |
| Estaciones de la red | 140 (9 portales según F3) |
| Conexiones dirigidas entre estaciones (grafo físico, recorridos principales) | 687 |
| Vértices (estación, servicio) del grafo de servicios | 1332 |
| Escenario manana: servicios activos / flota base total / entradas por hora | 88 / 1443 / 178,261 |
| Escenario tarde: servicios activos / flota base total / entradas por hora | 84 / 1477 / 156,878 |

## 2. Conectividad (¿se puede ir de cualquier estación a cualquier otra?)

- **día hábil, todos los servicios:** fuertemente conexa (140 estaciones).
- **escenario manana, solo servicios activos:** fuertemente conexa (140 estaciones).
- **escenario tarde, solo servicios activos:** fuertemente conexa (140 estaciones).

## 3. Cruce de estaciones (GTFS ↔ GeoJSON ↔ validaciones)

Los casos especiales están en `equivalencias_estaciones.csv`, con su justificación. Resumen:

- **Paradas del GTFS unidas a una estación** (1): 74372 Portal Usme T3A → 90004 Portal Usme.
- **Estaciones con otro código en el GeoJSON** (4): 4004 Granja - cra 77 → 4100 Granja - Kr 77; 90004 Portal Usme → 9000 Portal Usme; 90007 Suba Calle 100 → 3011 Suba - Calle 100; 90008 Danubio → 9005 Danubio.
- **Códigos de validación sumados a una estación** (13): 09128 Temporal AV Jimenez - Inter Electricas → 9110 Avenida Jiménez; 09129 Temporal Calle 22 → 9113 Calle 22; 09125 Temporal Calle 57 → 9119 Calle 57; 09127 Temporal Flores → 9121 Flores; 09130 Temporal Avenida 39 → 9116 Av. 39; 09126 Temporal Marly → 9118 Marly; 04004 La Granja → 4100 Granja - Kr 77; 57503 Ampliacion San Mateo → 7503 San Mateo - CC Unisur; 50008 Corral Portal Dorado → 6000 Portal El Dorado; 50003 Corral Molinos → 9001 Molinos; 50006 Corral Carrera 77 → 4100 Granja - Kr 77; 02305 Bicicletero Portal Norte → 2000 Portal Norte - Unicervantes; 12003 Ricaurte (Calle 13) → 7111 Ricaurte.
- **Códigos de validación excluidos** (10): 15001 Tibanica - Primavera; 15002 Los Laureles; 15003 Islandia; 09123 Calle 76; 08100 Portal Tunal Cable; 40000 Cable Portal Tunal; 40001 Juan Pablo II; 40002 Manitas; 40003 Mirador del Paraiso; 40004 Bicicletero Mirador del Paraíso.
- **Estaciones con validaciones de otro mes (F17)** (1): 05001 Patio Bonito → 5001 Patio Bonito.
- **Estaciones que solo tocan viajes parciales** (0): ninguna. No entran a la red porque ningún recorrido principal para en ellas.
- **Paradas de rutas duales en F10** (36 códigos, líneas "(10xxx)"): no son estaciones troncales; no se usan.

Entradas de los códigos excluidos (promedio por hora en los días de la demanda):

| Código | Nombre en F10 | Línea | Mañana | Tarde |
|---|---|---|---|---|
| 08100 | Portal Tunal Cable | (34) Zona H Caracas Sur | 0 | 0 |
| 09123 | Calle 76 | (36) Zona A Caracas | 0 | 0 |
| 15001 | Tibanica - Primavera | (42) Zona Z Av. Cali Sur | 286 | 27 |
| 15002 | Los Laureles | (42) Zona Z Av. Cali Sur | 605 | 62 |
| 15003 | Islandia | (42) Zona Z Av. Cali Sur | 296 | 38 |
| 40000 | Cable Portal Tunal | (40) Zona T Ciudad Bolívar | 463 | 2076 |
| 40001 | Juan Pablo II | (40) Zona T Ciudad Bolívar | 514 | 64 |
| 40002 | Manitas | (40) Zona T Ciudad Bolívar | 448 | 75 |
| 40003 | Mirador del Paraiso | (40) Zona T Ciudad Bolívar | 1003 | 185 |
| 40004 | Bicicletero Mirador del Paraíso | (40) Zona T Ciudad Bolívar | 0 | 0 |

Estaciones donde la coordenada del GeoJSON (la que se usa) y la del GTFS difieren más de 150 m. En las temporales de la Caracas el GeoJSON (editado en noviembre de 2026) ya ubica la estación temporal:

| Código | Nombre GTFS | Nombre GeoJSON | Diferencia |
|---|---|---|---|
| 8000 | Portal Tunal | Portal Tunal | 154 m |
| 9110 | Avenida Jiménez | Temporal AV. Jiménez - Inter Eléctricas | 355 m |
| 9113 | Calle 22 | Temporal Calle 22 | 289 m |
| 9119 | Calle 57 | Temporal Calle 57 | 198 m |
| 9121 | Flores | Temporal Flores – Areandina | 250 m |

## 4. Servicios

- **manana:** 2 servicios sin salidas en la franja: S43 (13277), S46 (13269). Todos los activos corren con su pareja de vuelta (R4).
- **tarde:** 6 servicios sin salidas en la franja: B12 (11876), F23 (10082), G12 (11463), J23 (12070), S43 (13278), S46 (13270). Todos los activos corren con su pareja de vuelta (R4).
- 29 servicios tienen viajes parciales además del recorrido principal (ver `notas` de `servicios_red.csv`). Cuentan en la frecuencia y en la flota.
- `route_color` del GTFS: {'#FF0000': 90}. No distingue servicios, así que el color sale de la paleta del equipo por letra de destino (`paleta_colores.csv`, R12). Servicios por color: {'#000000': 16, '#1F3990': 1, '#80BA27': 14, '#FCBB1F': 5, '#8264AA': 5, '#AE6901': 2, '#DD0615': 7, '#009EDF': 14, '#F18401': 10, '#E1A2AD': 4, '#D5B07B': 5, '#019A9F': 7}.
- Tramos de servicios activos sin viajes propios en la franja (se usó la mediana L-V): 0.

## 5. Oferta y demanda (coherencia de la flota, R11)

Las salidas y la flota son las programadas en el GTFS: no se escalan. La demanda sí se corrige por evasión (× 1.2191). Plazas por hora = salidas por hora × 250 (capacidad del bus).

| Escenario | Salidas/h | Plazas/h | Entradas/h | Pasajeros/h (con evasión) | Plazas por pasajero |
|---|---|---|---|---|---|
| manana | 1,175 | 293,833 | 178,261 | 217,318 | 1.35 |
| tarde | 1,134 | 283,417 | 156,878 | 191,250 | 1.48 |

Cada pasajero ocupa su puesto solo en una parte del recorrido, así que en el total alcanzan las plazas. La presión está donde se suben muchos y salen pocos buses. Estaciones con más pasajeros por plaza que sale de ellas (cota optimista: cuenta todas las plazas de los buses que paran ahí, aunque lleguen llenos):

| Escenario | Estación | Pasajeros/h | Plazas/h que salen | Pasajeros por plaza |
|---|---|---|---|---|
| manana | Portal El Dorado – C.C Nuestro Bogotá | 11,909 | 17,833 | 0.67 |
| manana | Portal Suba | 11,731 | 21,583 | 0.54 |
| manana | Portal 20 de Julio | 8,517 | 15,833 | 0.54 |
| manana | Portal Sur - JFK Coop. Financiera | 10,650 | 22,917 | 0.46 |
| manana | San Mateo | 11,039 | 23,917 | 0.46 |
| tarde | Las Aguas - Centro Colombo Americano | 2,313 | 6,333 | 0.37 |
| tarde | Portal El Dorado – C.C Nuestro Bogotá | 7,059 | 22,417 | 0.31 |
| tarde | Museo Nacional | 4,554 | 15,333 | 0.30 |
| tarde | Museo Del Oro | 1,956 | 9,417 | 0.21 |
| tarde | Universidades CityU | 2,033 | 10,500 | 0.19 |

## 6. Franjas pico de toda la red (para revisar `parametros_red.csv`)

- **manana:** franja usada 05:30–08:30 = 176,815 entradas/h. Las 3 horas con más entradas de la red son 05:30–08:30 = 176,815 entradas/h (100.0% del máximo).
- **tarde:** franja usada 15:45–18:45 = 156,692 entradas/h. Las 3 horas con más entradas de la red son 15:45–18:45 = 156,692 entradas/h (100.0% del máximo).

Entradas por hora de toda la red (promedio de los 6 días hábiles del 24 al 31 de agosto de 2026, sin corregir por evasión):

| Hora | Entradas | Hora | Entradas |
|---|---|---|---|
| 04:00 | 41,093 | 14:00 | 78,805 |
| 05:00 | 129,365 | 15:00 | 96,523 |
| 06:00 | 210,187 | 16:00 | 158,832 |
| 07:00 | 178,786 | 17:00 | 186,617 |
| 08:00 | 118,129 | 18:00 | 120,160 |
| 09:00 | 88,048 | 19:00 | 65,833 |
| 10:00 | 77,506 | 20:00 | 30,010 |
| 11:00 | 77,820 | 21:00 | 18,268 |
| 12:00 | 80,971 | 22:00 | 6,414 |
| 13:00 | 81,324 |  |  |

## 7. Comparación con la Fase 2 (FB28)

La comprueba `generar_red_json.py` contra `datos/ruta_fb28.json` (recorrido, tiempos, flota y coordenadas) en los escenarios con la misma franja que la Fase 2 (manana), y se detiene si no coincide. Diferencias de entradas por hora con `demanda.csv` en esos escenarios (vienen de los días de la demanda, R7: la Fase 2 promedia todos los días hábiles de agosto):

| Estación | Escenario | Fase 2 | Red | Diferencia |
|---|---|---|---|---|
| Portal Norte - Unicervantes | manana | 8284.4 | 8347.4 | +63.0 |
| Calle 161 | manana | 399.1 | 399.3 | +0.2 |
| Calle 146 | manana | 844.8 | 867.9 | +23.1 |
| Prado | manana | 826.6 | 831.0 | +4.4 |
| Pepe Sierra - Utel Universidad | manana | 479.0 | 523.2 | +44.2 |
| Calle 106 | manana | 290.1 | 303.2 | +13.1 |
| Portal Américas | manana | 10912.0 | 10157.0 | -755.0 |
| Biblioteca Tintal | manana | 3443.1 | 3276.3 | -166.8 |
| Banderas | manana | 5628.7 | 5746.8 | +118.1 |
| Marsella | manana | 779.9 | 776.1 | -3.8 |
| La Castellana | manana | 127.3 | 128.1 | +0.8 |
| CDS Carrera 32 | manana | 81.5 | 84.6 | +3.1 |
| Zona Industrial | manana | 202.3 | 205.0 | +2.7 |
