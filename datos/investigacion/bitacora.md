# Bitácora de la investigación (ruta FB28)

Registro de qué se hizo, con qué fuente y qué se decidió. Sirve para `registro_uso_ia.md` y para
la sustentación.

## 2026-11-28 — Pasos 1 y 2 (estaciones y coordenadas)

**Quién:** la IA consultó las fuentes y llenó los archivos; el equipo revisa (columna `revisado_por`).

### D1 — El servicio existe: CONFIRMADO
- B28 Portal Norte: zona B Autonorte, L-S de 4:00 a 20:00, 13 paraderos (F1).
- F28 Portal Américas: zona F Américas, L-S de 5:00 a 20:00, 13 paraderos (F2).
- **No opera domingos ni festivos** según F1/F2. Importa para la hora de inicio de la simulación (S2).

### D2 / D3 — Paradas y coordenadas
- Los dos sentidos paran en **las mismas 13 estaciones**, en orden inverso. Por eso
  `para_en_B = para_en_F = si` en todas.
- La diferencia entre sentidos está en el **vagón** (Pepe Sierra: vagón 1 para B28 y vagón 2 para
  F28, según F4). Como el modelo trabaja por estación, el vagón no cambia nada; queda en `notas`.
- Las paradas se cruzaron con el GeoJSON por número de nodo (F1/F2 ↔ `cod_nodo` de F3):
  13 de 13 encontradas, sin ambigüedad.
- **Coordenadas:** se toma la **geometría del punto** de F3. En Biblioteca Tintal los campos
  `latitud`/`longitud` del archivo difieren 59 m de la geometría (el punto se editó el
  2026-06-25), así que se considera más actual la geometría.
- Todas las coordenadas quedan dentro de Bogotá. Las distancias en línea recta entre estaciones
  consecutivas van de 580 m a 7.378 m. Este último es CDS Carrera 32 → La Castellana: el servicio
  recorre la NQS sin paradas intermedias, como muestran F1/F2.

### Decisiones de formato
- `nombre_oficial`: el nombre del buscador (F1/F2), porque es la fuente específica de la ruta. El
  nombre de F3, cuando difiere, va en `notas` (p. ej. "Pepe Sierra Universidad UTEL").
- `codigo_oficial`: el código de paradero `TMxxxx` del buscador. El `num_est` y el `cod_nodo` de F3
  van en `notas`.
- `troncal`: se deduce del `id_trazado` de F3 y de la dirección oficial. Valores: Américas,
  Américas (tramo Calle 13), NQS, Autopista Norte.

### Archivos descartados
- `MANZ.geojson` (44.529 manzanas de Bogotá, 129 MB): no aporta a estaciones ni a coordenadas y
  es demasiado pesado para la web. No se copia a la carpeta.

### Revisión
- `revisado_por` repartido por el equipo: Nicolás Moreno Parra (filas 1–4, 7–9, 12–13),
  Pablo José Cárdenas (5–6), Santiago Rodríguez Ortega (10–11).
- Licencia de F3 confirmada en la ficha del portal: CC BY 4.0.

## 2026-11-28 — Paso 3 (tramos) con el GTFS (F7)

**Quién:** Nicolás descargó el GTFS; la IA lo procesó y llenó `tramos.csv` y parte de `parametros.csv`.

### Qué confirma el GTFS
- El B28 (route_id 12612) y el F28 (12815) se detienen en las mismas 13 estaciones de
  `estaciones.csv`, en el mismo orden. D1 y D2 quedan confirmados por una segunda fuente oficial.
- 380 viajes B28 y 364 F28 recorren la ruta completa. Hay unos pocos parciales (empiezan en
  Biblioteca Tintal, Banderas, Prado o Calle 106, o terminan antes del portal). El modelo usa la
  ruta completa.

### `tramos.csv` (D4, S1)
- `segundos` = **mediana de lunes a viernes** de cada tramo. Las medianas por franja (06-09 h,
  valle, 17-20 h) y la del sábado quedan en `notas`, por si el equipo prefiere la de la franja
  que va a simular.
- `distancia_metros` sale de `shape_dist_traveled` (distancia por la vía, no en línea recta). Ida:
  29,3 km; vuelta: 29,1 km. El tramo más largo es CDS Carrera 32 ↔ La Castellana (9,0 km / 8,7 km).
- **Limitación:** `timepoint=0` y una velocidad casi constante dentro de cada viaje indican que el
  tiempo total del viaje se reparte según la distancia. Sirve para el modelo, pero no muestra
  cuellos de botella propios de un tramo. Para contrastarlo, se puede cronometrar un viaje real
  (método `medido`).
- El GTFS pone la llegada igual a la salida en cada estación, así que la permanencia ya va dentro
  del tiempo del tramo. Encaja con "permanencia en estación = 0" del modelo (§3.5.2).
- Retorno en los portales: la mediana de espera de un bus entre llegar y volver a salir es de
  0 a 1,5 minutos. El "minuto extra en el portal" del modelo (§3.3.1) queda como supuesto,
  coherente con ese orden de magnitud.

### Hallazgos útiles para la etapa 3
- **Frecuencia por sentido y hora (L-V, buses que pasan por CDS Carrera 32):**
  - B28: 25-26 por hora entre 06:00 y 08:00; unos 9 por hora en valle.
  - F28: 27 por hora entre 18:00 y 19:00; unos 9 por hora en valle.
- **Indicio indirecto para D7:** TransMilenio programa más buses hacia el norte en la mañana y
  más hacia el sur en la tarde. Además, los tiempos de viaje son mayores en esos mismos sentidos y
  franjas. Eso sugiere la hipótesis de D7, pero es **oferta, no demanda**: D7 sigue sin confirmarse
  hasta tener validaciones (paso 4).
- **Rareza para revisar:** el sábado (service_id 2) tiene más viajes en total que un día hábil
  (238 contra 194 en B28), aunque menos en la hora pico. Queda anotado, sin explicación oficial.

### `parametros.csv`
- Llenos con fuente: `capacidad_bus` = 250 (F8, F4), `tipo_vehiculo` = biarticulado (F4).
- Calculados de F7: `velocidad_comercial`, `buses_en_servicio` (54 simultáneos en el pico L-V) e
  `intervalo_de_paso` (6,7 min en valle; unos 2,3 min en pico).
- Quedan vacíos, porque son decisiones del equipo o del paso 5: `hora_inicio_simulacion`,
  `tope_flota` y `probabilidad_prioritario`.

## 2026-11-28 — Decisiones del equipo sobre escenarios y flota (Nicolás)

- **S2: se simulan los dos picos**, mañana desde las 06:00 y tarde desde las 17:00. Hipótesis del
  equipo: en la mañana se satura el sentido B y en la tarde el F. Sigue siendo **D7, por
  verificar** con demanda (paso 4) y con el PDF que el equipo va a compartir.
- `tramos.csv` gana dos columnas: `segundos_pico_am` (mediana L-V de 06 a 09 h) y
  `segundos_pico_pm` (de 17 a 20 h). Duración total del viaje según F7:
  - B28: 76,6 min en la mañana y 69,1 min en la tarde.
  - F28: 77,5 min en la mañana y 92,3 min en la tarde.
  En cada pico, el sentido cargado tarda más.
- **S4:** la flota base por escenario sale de F7: 49 buses en la mañana (36 B28 y 13 F28) y 54 en
  la tarde (12 B28 y 42 F28). El tope de flota es la base más una **reserva de emergencia** que
  se despacha con "Atender". Falta fijar la reserva: no se encontró una cifra oficial para el
  componente troncal.
- **Evidencia de refuerzos reales en F7 (L-V):**
  - Entre las 05:00 y las 08:00, 25 viajes del B28 **arrancan en Biblioteca Tintal**, no en el portal.
  - Entre las 17:00 y las 19:00, 17 viajes del F28 **arrancan en Prado o en Calle 106**.
  - El sábado, 23 viajes del B28 arrancan en Banderas.
  Es decir, TransMilenio programa buses que entran a la ruta en mitad del recorrido, en el sentido
  y la hora de mayor carga. Es oferta programada, no despacho de emergencia, pero respalda la idea
  del simulador.

## 2026-11-28 — Revisión del PDF "Avance Proyecto 2" (justificación de D7)

- **Ref. [1] del avance (F9, estudio UNAL reportado por El Tiempo):**
  - Dice que los viajes diarios van del occidente hacia el centro y el norte, con origen en
    Kennedy, Bosa, Suba y Engativá. Respalda que **en la mañana se carga el B28**.
  - No describe de forma explícita el regreso en la tarde. Que **en la tarde se cargue el F28** es
    una inferencia (el viaje de vuelta), apoyada por la oferta del GTFS (F7).
  - **Perfil horario, para todo el sistema y no por estación:** pico a las 05:30–06:30 con hasta
    35.000 usuarios/hora; valle de unos 15.000/hora entre las 10:00 y las 16:00; segundo pico a
    las 17:00, unos 35.000/hora. Es útil para D6 (franjas) y para el factor por franja del paso 4.
  - Por esto, el escenario de la mañana se movió de **06:00 a 05:30**.
- **Estado de D7:** respaldada por dos indicios independientes (los flujos de F9 y la oferta
  programada de F7). Falta la demanda por estación y sentido (paso 4). Si no aparece, se declara
  como supuesto justificado con F7 y F9.
- **Cita a "Luis A. Guzmán" en la respuesta de Gemini (pág. 4 del avance):** el investigador
  existe (Uniandes) y publica sobre accesibilidad y equidad en el transporte de Bogotá. Pero la
  frase de Gemini no trae un artículo concreto. **No se usa como fuente** mientras no se cite y se
  lea un artículo suyo (por ejemplo Guzman, Oviedo y Rivera, 2017, *Journal of Transport
  Geography*).
- **Inconsistencias del avance frente a las decisiones del 28-nov (corregir en el documento de
  entrega):**
  - El avance dice que el montículo es una "cola de eventos por tiempo" y un "ranking de
    estaciones saturadas", y que el AVL es un "índice ordenado de estaciones". Lo decidido es:
    AVL = índice de esperas de los pasajeros; montículo de máximos = cola de alertas de
    saturación; árbol de segmentos = panorama por sector; el montículo de mínimos queda sin uso
    (§3.4 del contexto).
  - La ref. [4] cita la copia de TUMI (2023, sin licencia). Hay que reemplazarla por el portal
    oficial de TransMilenio (F3: CC BY 4.0, editado en 2026).

## 2026-11-28 — Decisiones finales de escenarios y flota (Nicolás)

- Escenario **elegido al iniciar o reiniciar la simulación**: mañana (05:30) o tarde (17:00).
  Cada uno carga sus tramos, sus tasas por andén y su flota base. Detalle completo en
  **`escenarios.md`**.
- Reserva de emergencia: **6 buses**. Tope: 55 en la mañana y 60 en la tarde.

## 2026-11-28 — Paso 4 (demanda) con las validaciones de agosto de 2026 (F10)

**Quién:** la IA buscó, descargó y procesó los datos; el equipo revisa.

### Cómo se consiguió el dato
- El conjunto oficial "Validaciones mensuales del SITP por franja horaria" (Datos Abiertos Bogotá,
  CC BY-SA 4.0) apunta a una página de TransMilenio que hoy da "Access Denied".
- Se usó la copia del Excel de agosto de 2026 publicada en un repositorio universitario de GitHub.
  Se registró su huella SHA-256 en `fuentes.md`.

### `demanda.csv` (D5, D6)
- 13 estaciones × 19 horas (04:00 a 23:00): promedio de **entradas por hora** en los 19 días
  hábiles de agosto, más dos filas por estación con el promedio de cada ventana de escenario.
- Es el dato tal como viene: todas las rutas y ambos sentidos.

### `tasas_escenarios.csv` (lo que usa el simulador)
- Tasa por andén y escenario = entradas por hora × fracción de salidas del FB28 en ese sentido
  (F7, solo rutas troncales y duales; los alimentadores se excluyen). Es el **supuesto S14**,
  explicado en `escenarios.md`.
- Suma por sentido, en pasajeros por hora: mañana, B28 3.132 y F28 1.145; tarde, B28 656 y
  F28 1.667.

### D7 — VERIFICADA con datos de demanda
- Estaciones del occidente, entradas en la mañana frente a la tarde:
  - Portal Américas: 10.912/h frente a 958/h (11 veces más).
  - Biblioteca Tintal: 14 veces más.
  - Banderas: 6 veces más.
- Estaciones del centro y el norte, al revés:
  - La Castellana: 127/h en la mañana frente a 958/h en la tarde.
  - Calle 106: 290/h frente a 1.403/h.
  - Pepe Sierra: 479/h frente a 1.626/h.
- Portal Norte tiene mucha entrada en la mañana (8.284/h): gente del norte que va hacia el sur.
  El modelo la carga en el andén de salida del F28, con la fracción que le corresponde al FB28.

### Limitaciones (para la sustentación)
- Las validaciones no separan ruta ni sentido. Se resuelve con el supuesto S14.
- No cuentan la evasión (17,97 % en el primer semestre de 2026, según F11, fuente secundaria).
  Al principio quedó como opcional; en la entrada siguiente se decidió aplicarla (S15).
- Es un solo mes, agosto de 2026, con dos festivos excluidos.

## 2026-11-28 — Corrección de la demanda por colados (propuesta de Nicolás)

- **Propuesta del equipo:** subir las tasas porque las validaciones no cuentan a los colados.
  Nicolás aportó el estudio de Uniandes (F13).
- **Qué dice F13:** evasión diaria promedio de 15,4 % y de 25,2 % los domingos. Pero el estudio es
  de comportamiento (encuesta a 324 evasores a mediados de 2019, con tarifa de $2.500), no una
  medición actual. Queda como **respaldo académico y valor de sensibilidad**.
- **Serie del índice de evasión troncal:**
  - 2019: 16,7 %; primer semestre de 2022: 29,6 %.
  - 2.º semestre de 2023: 15,32 % (medición oficial en 63 estaciones y 9 portales, F12).
  - 1.er semestre de 2024: 14,33 %; 2.º semestre de 2024: 13,1 %.
  - **1.er semestre de 2026: 17,97 % (F11).** Se elige este por ser el más cercano a agosto de 2026.
- **Cálculo (S15):** factor = 1/(1 − 0,1797) = **1,219**, es decir +21,9 %. Se aplica igual en
  todos los andenes y franjas.
- **Resultado (pasajeros/h, con evasión):** mañana, B28 3.819 y F28 1.396; tarde, B28 799 y
  F28 2.032.
- **Limitaciones:**
  - No hay datos de evasión por estación ni por hora.
  - F12 dice que el corredor de la Calle 13, por el que pasa la ruta, está entre los de mayor
    evasión.
  - Una nota de prensa de 2025 (Publimetro, 2025-10-19,
    https://www.publimetro.co/noticias/2025/10/19/revelan-cuales-son-las-troncales-de-transmilenio-donde-se-concentran-mas-los-colados/)
    dice que el 44 % de los evasores entra en hora pico. Ambos indicios
    sugieren que la corrección podría quedarse corta, no larga.

## 2026-11-28 — Paso 5 (pasajeros con prioridad, S10)

- **Quiénes tienen prioridad en TransMilenio:** personas mayores, personas con discapacidad,
  embarazadas y personas con niños en brazos (sillas azules y Código de Policía).
- **No hay** un dato oficial del porcentaje de viajes que hacen. Los conteos de tarjetas con
  beneficio no sirven: dicen cuántas personas tienen el beneficio, no cuántos viajes hacen.
- **Valor elegido: 0,08** (antes 0,5 en la Fase 1). Dos fuentes independientes coinciden:
  1. F14 (Alcaldía, 2020): el 8 % de los usuarios son personas con discapacidad o mayores.
  2. Encuesta de Movilidad 2023 (F15, F16): 419.504 viajes diarios de mayores de 65 años en
     transporte público, sobre unos 4,92 millones, es decir alrededor del 8,5 %.
- **Sesgos declarados:**
  - Faltan las embarazadas y las personas con niños en brazos: el valor real sería mayor.
  - El pico de viajes de las personas mayores es a las 10:00, fuera de las ventanas: en las horas
    pico el valor real sería menor.
  - F15 y F16 mezclan el área de Bogotá-Región con el transporte público completo (no solo el
    troncal).
- Se mantiene global e igual en los dos escenarios, como dice §3.5.3 del contexto.

## Estado de la investigación al cierre del 28-nov

**Los cinco pasos del plan están completos.** Todos los archivos de esta carpeta tienen datos con
fuente o supuestos justificados. El resumen de cada dato y supuesto está en `resumen_datos.md`.

## 2026-11-28 — JSON de la ruta generado

- La IA escribió `generar_ruta_json.py` (solo biblioteca estándar) y generó `datos/ruta_fb28.json`.
- Contenido:
  - 26 andenes (B28 en las posiciones 0–12, F28 en las 13–25; cada portal aparece dos veces);
  - 26 tramos y 26 tasas por escenario;
  - flota base y tope de cada escenario;
  - parámetros globales.
- **Supuesto nuevo:** el retorno dentro de cada portal (de llegada a salida) dura 60 s, el "minuto
  extra" del §3.3.1. En F7 la mediana de espera en los portales es de 0 a 1,5 min.
- La estructura del JSON está documentada en `datos/README.md`.

### Pendiente
- Pasar S10, S14, S15, el retorno de 60 s y la verificación de D7 a
  `docs/contexto.md` §6.
- Implementar en `simulador/` la lectura del JSON y el parámetro `escenario` (etapa 3, Nicolás).
- Corregir en el documento de avance la descripción de las estructuras y la ref. [4].

## 2026-11-28 — Correcciones tras la revisión de Claude Code

Claude Code revisó los archivos y encontró problemas reales. Se corrigieron así:

1. **La flota base no se podía reproducir y estaba sobrestimada.**
   - El cálculo original contaba un viaje como activo en todo bloque de 5 minutos que tocara,
     aunque hubiera empezado o terminado dentro del bloque. Eso infla el máximo.
   - Con el conteo minuto a minuto (viajes con salida ≤ t < llegada):
     - Mañana: **46 (34 B + 12 F)** a las 07:05, antes 49. Claude Code lo midió a las 07:18; es
       el mismo valor máximo, que se repite en varios minutos.
     - Tarde: **52 (11 B + 41 F)** a las 18:11, antes 54.
   - Topes: **52 y 58**, antes 55 y 60.
   - **Los cálculos no estaban guardados.** Ahora todo está en `scripts/`: `paso1_2_estaciones.py`,
     `paso3_gtfs.py`, `paso4_demanda.py` y `regenerar_todo.py`. Toda cifra se puede volver a
     calcular desde los datos crudos.
2. **Ventana de la mañana inconsistente.**
   - `segundos_pico_am` se había calculado de 06:00 a 09:00, mientras que las tasas usaban de
     05:30 a 08:30. Ahora todo usa la misma ventana, leída de `parametros.csv`.
   - Cambiaron 19 de los 24 tiempos de la mañana. Total del B28 en la mañana: 77,8 min (antes
     76,6). F28 en la mañana: 75,3 min (antes 77,5).
3. **`factor_evasion` desactualizado en la entrada del paso 4:** corregido.
4. **Reparto de la flota por sentido escrito a mano en el generador del JSON:** ahora está en
   `parametros.csv` (`buses_pico_*_B` / `_F`) y el generador lo lee de ahí.
5. **Distancias por la vía menores que la línea recta en 5 tramos:** no es un error. El GTFS mide
   entre los vagones donde para el bus, no entre los centros de las estaciones (por ejemplo, Pepe
   Sierra usa vagones distintos en cada sentido). Queda explicado en `notas` de esos tramos y en
   `fuentes.md`.
6. **Licencia CC BY-SA de F10:** los derivados (`tasas_escenarios.csv`, `demanda.csv`,
   `ruta_fb28.json`) se distribuyen bajo CC BY-SA 4.0. Anotado en `datos/README.md` y en el
   campo `licencia` del JSON.

**Cifras de entradas anteriores que quedan reemplazadas:**
- flota de 49 / 54 y su reparto 36/13 y 12/42;
- topes de 55 / 60;
- duraciones de la mañana de 76,6 y 77,5 min;
- "B28: 25-26 por hora entre 06:00 y 08:00": ese conteo es de buses por hora en CDS y sigue
  siendo válido como dato de contexto.

Las tasas no cambian, salvo en el redondeo (máximo 0,1 pasajeros por hora).

## 2026-12-08 — Paso 6 (Fase 3): la red troncal completa

**Quién:** la IA escribió los scripts y la tabla de equivalencias. El equipo revisa
`red/equivalencias_estaciones.csv` y `red/diagnostico_red.md`.

**Decisiones del equipo de este día:** todos los servicios troncales reales, sin los 110–117; solo
días hábiles en las franjas pico; las variantes cortas, como servicios aparte; zona = troncal de la
estación; escala de demanda 1,0; un Dijkstra por estación de origen (en el simulador).

### Qué se hizo
- `scripts/paso6_red.py` lee el GTFS completo (F7), el GeoJSON (F3) y las validaciones (F10) y genera
  `red/estaciones_red.csv`, `red/servicios_red.csv`, `red/tramos_red.csv`, `red/ciclos_red.csv` y
  `red/diagnostico_red.md`. `generar_red_json.py` arma `datos/red_troncal.json`.
- Se usan **los mismos métodos de la Fase 2** (tiempo de tramo, franja por hora de salida, flota
  minuto a minuto, entradas por hora en días hábiles). Por eso el B28 y el F28 de la red dan
  **exactamente** lo mismo que `ruta_fb28.json`. El generador lo comprueba cada vez.
- El proceso es reproducible: dos corridas seguidas dan archivos idénticos byte a byte (salvo la
  fecha `generado` del JSON). Regenerar todo no cambia ningún dato de la Fase 2.

### Lo que se encontró en los datos
- **113 servicios** (95 códigos) y **143 estaciones**. 31 servicios tienen viajes parciales además del
  recorrido principal. El S46 y el S43 tienen un registro para la mañana y otro para la tarde, con el
  mismo recorrido.
- **Portal Usme T3A** es una parada del GTFS sin estación padre, a 17 m de Portal Usme: se unió a
  Portal Usme. Con eso el B72 y el H72 quedan como pareja exacta.
- **Temporales de la Caracas:** Calle 22, Calle 57, Flores, Av. 39, Marly y Av. Jiménez tienen en F10
  un código "Temporal …" aparte; se sumaron. El GeoJSON (editado en noviembre de 2026) ya ubica las
  temporales: en Av. Jiménez, Calle 22, Calle 57 y Flores, a entre 198 y 355 m de la coordenada del
  GTFS. Se usa la del GeoJSON, como en la Fase 2.
- **Corral Portal Dorado** suma el 44 % de las entradas de Portal El Dorado en la mañana. Se sumó al
  portal; conviene que el equipo lo confirme.
- **Sin servicio troncal en día hábil**, aunque tienen entradas en F10: Calle 76 (unas 2.560/h en la
  tarde) y Ricaurte de la Calle 13. No se suman a ninguna estación: no hay dato de a dónde van.
- **Patio Bonito** no aparece en F10: demanda 0.
- **Zona Z** (Tibanica, Los Laureles, Islandia): solo el A61 en la mañana y el Z61 en la tarde. En
  cada escenario, esas estaciones tienen solo salida o solo llegada.
- **Franjas pico de la red:** la de la mañana (05:30–08:30) es la de más entradas. En la tarde, la de
  más entradas es 15:45–18:45; la ventana usada (17:00–20:00) recoge el 80 % de ese máximo.
- **Flota base:** 1.634 buses en la mañana y 1.641 en la tarde (suma de los ciclos).

## 2026-12-08/09 — Paso 6: ajustes tras la revisión del equipo (decisiones R1–R12)

**Quién:** el equipo decidió (R1–R12 en `docs/plan_fase3.md`, hoy en el historial de Git: commit 2f3b53a); la IA buscó los datos que faltaban,
cambió los scripts y verificó.

### Qué se hizo
- **Insumos nuevos que se editan a mano:** `red/parametros_red.csv` (franjas, días de la demanda y
  zonas fuera) y `red/paleta_colores.csv` (colores). `red/equivalencias_estaciones.csv` cambió:
  - Ricaurte de la Calle 13 se suma a Ricaurte;
  - Patio Bonito toma sus entradas de octubre (tipo nuevo `validaciones_otro_periodo`);
  - las estaciones de la zona Z salen;
  - la justificación de Calle 76 y del corral de Portal El Dorado quedó con lo que se encontró.
- **Fuente nueva F17:** las validaciones de octubre de 2026, bajadas del portal oficial de
  TransMilenio (CC BY 4.0). Del mismo portal se bajó el archivo de agosto, y su huella SHA-256 es
  idéntica a la de F10: la copia de GitHub que se usaba es el archivo oficial.
- `paso6_red.py`:
  - usa las franjas de la red (tarde 15:45–18:45) y los días del 24 al 31 de agosto;
  - quita los servicios sin pareja de vuelta en ningún escenario y comprueba que en cada escenario
    todo servicio activo corre con su pareja;
  - comprueba que no quede ninguna estación de la zona Z;
  - asigna el color de la paleta.

  El diagnóstico tiene una sección nueva de oferta y demanda (R11).
- `generar_red_json.py`:
  - S19 queda aprobado, y hay supuestos nuevos S22–S25;
  - las zonas traen su color;
  - el FB28 se compara con la Fase 2 solo en la mañana, que es la que tiene la misma franja.
- `tests/test_red_troncal.py`: 31 pruebas. La suite completa da 780 pruebas, todas bien.
- `regenerar_todo.py` da archivos idénticos byte a byte; de la Fase 2 solo cambia la fecha
  `generado` de `ruta_fb28.json`, y se dejó la versión entregada.

### Lo que se encontró en los datos
- **La red cambió el 22 de agosto:** Calle 76 cerró (unas 31.000 entradas diarias hasta el 21 y 0
  desde el 22), Calle 72 abrió (0 antes y unas 31.500 después), Héroes subió un 36 % y Flores bajó un
  22 %. Con el promedio de todo agosto, Calle 72 tenía un tercio de su demanda. Por eso solo se usan
  los 6 días hábiles desde el cambio.
- **Ricaurte (Calle 13):** en el GTFS su código no tiene ningún andén (todos los andenes son de Ricaurte
  NQS) y sus validaciones son estables todo agosto (unas 5.000 diarias): es un acceso del mismo
  complejo.
- **Patio Bonito:** en octubre tiene entradas todos los días, con un regreso gradual (unas 6.800
  diarias del 1 al 16 y unas 8.300 del 19 al 30). Biblioteca Tintal tiene unas 3.250 entradas diarias
  menos que en agosto: parte de los usuarios volvió a Patio Bonito.
- **Servicios sin pareja (23):** A52, A61, B26, B50, B55, C50, C73, D55, E48, F26, G52, G53, H75 (una
  variante), H76, J70, J73, J76, K53, K54 (una variante), L18 (una variante), S43 (una variante), S48 y
  Z61. Al quitarlos salen Tibanica, Los Laureles e Islandia. Quedan **90 servicios (76 códigos) y 140
  estaciones**, y la red de cada escenario es fuertemente conexa.
- **Franjas:** con los días del 24 al 31 de agosto, 05:30–08:30 y 15:45–18:45 siguen siendo las de
  más entradas (178.261 y 156.878 entradas por hora, con Patio Bonito).
- **Flota y demanda (R11):** en la mañana salen 1.175 buses por hora (293.833 plazas) para unos
  217.000 pasajeros por hora con evasión (1,35 plazas por pasajero); en la tarde, 1,48. La presión
  está en los portales en la mañana: en Portal El Dorado hay 0,67 pasajeros por cada plaza que sale de
  la estación. En la tarde, en Las Aguas hay 0,37.
- **Colores:** ni el GTFS de octubre (todo `#FF0000`) ni el del Banco Mundial (sin servicios troncales)
  traen los colores por letra; vienen de la paleta del equipo (F19).
